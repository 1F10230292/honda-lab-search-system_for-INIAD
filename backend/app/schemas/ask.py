"""POST /api/ask の入出力。画面側の型（frontend/src/api/askTypes.ts）と必ず一致させる。"""

from typing import Literal

from pydantic import BaseModel, Field

from app.config import MAX_QUESTION_CHARS
from app.schemas.thesis import PublicThesis

MAX_HISTORY_TURNS = 20


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(default="", max_length=2000)
    thesis_ids: list[str] = Field(default_factory=list, max_length=30)


class AskRequest(BaseModel):
    conversation_id: str = Field(pattern=r"^[A-Za-z0-9-]{8,64}$")
    message: str = Field(max_length=MAX_QUESTION_CHARS)
    history: list[ChatTurn] = Field(default_factory=list, max_length=MAX_HISTORY_TURNS)


class ThesisCard(BaseModel):
    thesis: PublicThesis
    has_paper: bool


class SearchDetail(BaseModel):
    queries: list[str]
    hit_count: int
    seconds: float
    answer_mode: str
    retriever: str


class StatusEvent(BaseModel):
    type: Literal["status"] = "status"
    text: str


class TextEvent(BaseModel):
    type: Literal["text"] = "text"
    text: str


class CardsEvent(BaseModel):
    type: Literal["cards"] = "cards"
    cards: list[ThesisCard]
    # 右の一覧の見出しに使う。question は探した言葉、source は「あなたの質問」
    question: str
    source: str


class DoneEvent(BaseModel):
    type: Literal["done"] = "done"
    turn_id: str
    detail: SearchDetail | None = None


class ErrorEvent(BaseModel):
    type: Literal["error"] = "error"
    message: str


AskEvent = StatusEvent | TextEvent | CardsEvent | DoneEvent | ErrorEvent
