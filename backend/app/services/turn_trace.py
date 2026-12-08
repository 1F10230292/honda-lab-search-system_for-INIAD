"""1 つの質問の経過を集めて、利用記録の 1 行にする。"""

import time
import uuid
from dataclasses import dataclass, field

from app.repositories.thesis_repository import now_text
from app.schemas.ask import SearchDetail
from app.schemas.log import EntryLog, TurnRecord
from app.services.search_session import SearchSession


@dataclass
class TurnTrace:
    conversation_id: str
    question: str = ""
    answer_mode: str = ""
    shown_ids: list[str] = field(default_factory=list)
    answered_with_text: bool = False
    tokens: int = 0
    error: str = ""
    entry: EntryLog | None = None
    session: SearchSession | None = None
    turn_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    started: float = field(default_factory=time.monotonic)
    first_output: float | None = None

    def mark_output(self) -> None:
        if self.first_output is None:
            self.first_output = time.monotonic() - self.started

    def detail(self) -> SearchDetail | None:
        if self.session is None:
            return None
        return SearchDetail(
            queries=[log.query for log in self.session.logs],
            # 分野ボタンを出したときは、まだカードを出していないので、入口で数えた件数を使う
            hit_count=self.entry.hit_count if self.entry else len(self.shown_ids),
            seconds=round(time.monotonic() - self.started, 2),
            answer_mode=self.answer_mode,
            retriever=self.session.kind.value,
        )

    def record(self, label: str, version: str) -> TurnRecord:
        session = self.session
        return TurnRecord(
            time=now_text(),
            turn_id=self.turn_id,
            conversation_id=self.conversation_id,
            question=self.question,
            answer_mode=self.answer_mode,
            retriever=session.kind.value if session else "",
            searches=session.logs if session else [],
            shown_ids=self.shown_ids,
            answered_with_text=self.answered_with_text,
            seconds=round(time.monotonic() - self.started, 2),
            first_output_seconds=None if self.first_output is None else round(self.first_output, 2),
            tokens=self.tokens + (session.tokens if session else 0),
            error=self.error,
            label=label,
            version=version,
            entry=self.entry,
        )
