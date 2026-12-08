"""利用記録の形（JSON Lines の 1 行）。API キー・氏名・学籍番号を入れる項目は、作らない。"""

from pydantic import BaseModel, Field


class RankedResult(BaseModel):
    thesis_id: str
    rank: int
    score: float


class SearchLog(BaseModel):
    query: str
    results: list[RankedResult]


class EntryLog(BaseModel):
    """検索の入口（フォームと分野ボタン）についての記録。"""

    form_input: str = ""
    hit_count: int = 0
    buttons_shown: bool = False
    fields: dict[str, int] = Field(default_factory=dict)
    selected_field: str = ""


class TurnRecord(BaseModel):
    time: str
    turn_id: str
    conversation_id: str
    question: str = ""
    answer_mode: str = ""
    retriever: str = ""
    searches: list[SearchLog] = Field(default_factory=list)
    shown_ids: list[str] = Field(default_factory=list)
    answered_with_text: bool = False
    seconds: float = 0.0
    first_output_seconds: float | None = None
    tokens: int = 0
    error: str = ""
    label: str = ""
    version: str = ""
    entry: EntryLog | None = None


class PaperChatRecord(BaseModel):
    """「AI と話す」の記録。回答の文は残さない（論文の本文に書かれた氏名が入りうるため）。"""

    time: str
    turn_id: str
    conversation_id: str
    thesis_id: str
    question: str
    answer_chars: int = 0
    history_count: int = 0
    viewed: list[str] = Field(default_factory=list)
    tokens: int = 0
    seconds: float = 0.0
    error: str = ""
    version: str = ""


class ActionRecord(BaseModel):
    """評価や、カードのボタンを押したことの記録。"""

    time: str
    turn_id: str
    conversation_id: str
    kind: str
    thesis_id: str = ""
    card_position: int | None = None
