"""学生のアカウントと、会話の履歴の入出力。画面側の型（frontend/src/api/accountTypes.ts）と一致させる。"""

from pydantic import BaseModel, Field

from app.schemas.ask import ThesisCard


class StudentUser(BaseModel):
    id: str
    login_id: str


class StudentMe(BaseModel):
    logged_in: bool
    login_id: str = ""


class StudentAccountRequest(BaseModel):
    login_id: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=200)


class PasswordChangeRequest(BaseModel):
    current: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=1, max_length=200)


class SavedTurn(BaseModel):
    """保存する 1 往復。卒論は番号だけを持ち、見せるときに、いま出してよい形に作り直す。"""

    turn_id: str = ""
    question: str = Field(default="", max_length=4000)
    texts: list[str] = Field(default_factory=list)
    thesis_ids: list[str] = Field(default_factory=list)
    heading: str = ""
    source: str = ""
    error: str = ""


class ConversationSummary(BaseModel):
    id: str
    title: str
    updated_at: str
    turns: int


class HistoryTurn(BaseModel):
    turn_id: str
    question: str
    texts: list[str]
    cards: list[ThesisCard]
    heading: str
    source: str
    error: str


class ConversationDetail(BaseModel):
    id: str
    turns: list[HistoryTurn]


class AdminUserRow(BaseModel):
    id: str
    login_id: str
    created_at: str
    conversations: int


class TemporaryPassword(BaseModel):
    password: str
