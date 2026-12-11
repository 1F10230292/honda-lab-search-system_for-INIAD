"""論文との会話（「AI と話す」）の履歴の入出力。

画面側の型（frontend/src/api/accountTypes.ts）と一致させる。
"""

from pydantic import BaseModel, Field

from app.schemas.paper_chat import Highlight, Mark


class PaperHistoryTurn(BaseModel):
    question: str
    answer: str = ""
    marks: dict[str, Mark] = Field(default_factory=dict)
    highlights: list[Highlight] = Field(default_factory=list)
    error: str = ""


class SavedPaperTurn(PaperHistoryTurn):
    """保存する 1 往復。印（図・表・マーカー）は、論文のファイルが同じ間だけ使える。"""

    file_size: int = 0
    file_modified_ns: int = 0


class PaperChatSummary(BaseModel):
    thesis_id: str
    title: str
    updated_at: str
    turns: int


class PaperChatHistory(BaseModel):
    thesis_id: str
    turns: list[PaperHistoryTurn]
