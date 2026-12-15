"""会話の履歴を、画面に出す形にする。卒論と論文は、見るたびに、いま出してよいかを確かめ直す。"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from app.repositories.conversation_repository import ConversationRepository
from app.repositories.paper_chat_repository import PaperChatRepository
from app.repositories.thesis_repository import ThesisRepository
from app.schemas.account import ConversationDetail, HistoryTurn, SavedTurn
from app.schemas.ask import ThesisCard
from app.schemas.paper_history import (
    PaperChatHistory,
    PaperChatSummary,
    PaperHistoryTurn,
    SavedPaperTurn,
)
from app.schemas.thesis import ThesisStatus
from app.services.cards import cards_without_ai
from app.services.paper_registry import PaperRegistry
from app.services.public_view import to_public

# 最後に話してから、この日数を過ぎた会話は消す（F-S74。1 か月を 30 日と数える）
KEEP_DAYS = 30


@dataclass(frozen=True)
class HistoryService:
    conversations: ConversationRepository
    paper_chats: PaperChatRepository
    theses: ThesisRepository
    registry: PaperRegistry

    def expire(self, now: datetime | None = None) -> int:
        """古い会話を、全員の分まとめて消す。研究用の利用記録（logs）は、ここでは消さない。"""
        moment = (now or datetime.now()).astimezone() - timedelta(days=KEEP_DAYS)
        cutoff = moment.isoformat(timespec="seconds")
        searched = self.conversations.delete_idle_since(cutoff)
        return searched + self.paper_chats.delete_idle_since(cutoff)

    def detail(self, user_id: str, conversation_id: str) -> ConversationDetail | None:
        turns = self.conversations.turns(user_id, conversation_id)
        if turns is None:
            return None
        return ConversationDetail(id=conversation_id, turns=[self._shown(turn) for turn in turns])

    def _shown(self, turn: SavedTurn) -> HistoryTurn:
        fields = turn.model_dump(exclude={"thesis_ids"})
        return HistoryTurn(**fields, cards=self._cards(turn.thesis_ids))

    def _cards(self, thesis_ids: list[str]) -> list[ThesisCard]:
        """保存したあとに、検索から外した・消した卒論は出さない。確認が必要になったものは、リンクを落とす。"""
        records = (self.theses.get(thesis_id) for thesis_id in thesis_ids)
        shown = [r for r in records if r is not None and r.status == ThesisStatus.APPROVED]
        public = [to_public(record) for record in shown]
        return cards_without_ai(public, lambda t: self.registry.servable(t.id) is not None)

    def paper_summaries(self, user_id: str) -> list[PaperChatSummary]:
        """いまも読める論文との会話だけを並べる（題名も、読める論文のものだけを返す）。"""
        found: list[PaperChatSummary] = []
        for thesis_id, updated_at, turns in self.paper_chats.summaries(user_id):
            paper = self.registry.servable(thesis_id)
            if paper is not None:
                title = paper[0].title
                found.append(
                    PaperChatSummary(
                        thesis_id=thesis_id, title=title, updated_at=updated_at, turns=turns
                    )
                )
        return found

    def paper_history(self, user_id: str, thesis_id: str) -> PaperChatHistory | None:
        """論文を読めなくなっていたら、その論文についての会話（本文の引用を含む）も返さない。"""
        paper = self.registry.servable(thesis_id)
        if paper is None:
            return None
        stamp = paper[1]
        turns = [
            _still_valid(turn, stamp.size, stamp.modified_ns)
            for turn in self.paper_chats.turns(user_id, thesis_id)
        ]
        return PaperChatHistory(thesis_id=thesis_id, turns=turns)


def _still_valid(turn: SavedPaperTurn, size: int, modified_ns: int) -> PaperHistoryTurn:
    shown = PaperHistoryTurn(**turn.model_dump(include=set(PaperHistoryTurn.model_fields)))
    if (turn.file_size, turn.file_modified_ns) != (size, modified_ns):
        # 論文のファイルが差し替わると、図の番号やマーカーの場所がずれる。文だけを見せる
        shown.marks, shown.highlights = {}, []
    return shown
