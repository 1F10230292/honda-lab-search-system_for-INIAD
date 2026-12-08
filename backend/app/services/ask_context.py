"""質問に答えるのに要るものをまとめたもの。起動のときに 1 つ作り、テストでは中身を差し替える。"""

from dataclasses import dataclass, field

from app.config import DEFAULT_CHAT_MODEL
from app.repositories.settings_repository import SettingsRepository
from app.repositories.thesis_repository import ThesisRepository
from app.repositories.turn_log import TurnLog
from app.repositories.vector_index import VectorIndexStore
from app.services.answer_engine import AnswerEngine
from app.services.cards import PaperLookup, no_papers
from app.services.conversation_store import ConversationStore
from app.services.retrievers import RetrieverKind
from app.services.search_session import Embedder, SearchSession

CHAT_MODEL_KEY = "chat_model"
LABEL_KEY = "research_label"
SYSTEM_VERSION = "react-0.1"


@dataclass
class AskContext:
    theses: ThesisRepository
    index_store: VectorIndexStore
    settings: SettingsRepository
    turn_log: TurnLog
    engine: AnswerEngine
    embedder: Embedder
    has_paper: PaperLookup = no_papers
    conversations: ConversationStore = field(default_factory=ConversationStore)
    # 研究で比べるときは、ここを変える（画面では選ばせない）
    retriever: RetrieverKind = RetrieverKind.HYBRID

    def model_name(self) -> str:
        return self.settings.get(CHAT_MODEL_KEY, DEFAULT_CHAT_MODEL)

    def new_session(self, api_key: str) -> SearchSession:
        return SearchSession(
            theses=self.theses.list_by_status(),
            index=self.index_store.load() if api_key else None,
            wanted=self.retriever,
            api_key=api_key,
            embedder=self.embedder,
        )
