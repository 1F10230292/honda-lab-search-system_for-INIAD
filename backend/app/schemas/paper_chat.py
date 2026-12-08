"""POST /api/paper_chat の入出力。画面側の型（frontend/src/api/paperChatTypes.ts）と一致させる。"""

from typing import Literal

from pydantic import BaseModel, Field

from app.config import MAX_QUESTION_CHARS
from app.schemas.ask import DoneEvent, ErrorEvent, StatusEvent

MAX_CHAT_LINES = 20


class ChatLine(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=4000)


class PaperChatRequest(BaseModel):
    conversation_id: str = Field(pattern=r"^[A-Za-z0-9-]{8,64}$")
    thesis_id: str = Field(pattern=r"^T[0-9]{3,6}$")
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)
    history: list[ChatLine] = Field(default_factory=list, max_length=MAX_CHAT_LINES)


class Mark(BaseModel):
    """回答の中の印が指す画像。number は、figure なら図・表の番号（0 から）、page ならページ（1 から）。"""

    kind: Literal["figure", "page"]
    number: int


class PaperAnswerEvent(BaseModel):
    type: Literal["answer"] = "answer"
    text: str
    marks: dict[str, Mark]


PaperChatEvent = StatusEvent | PaperAnswerEvent | ErrorEvent | DoneEvent
