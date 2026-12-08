"""「利用状況」の入出力。画面側の型（frontend/src/api/usageTypes.ts）と一致させる。"""

from pydantic import BaseModel, Field


class ConditionRow(BaseModel):
    """条件（条件の名前・システムの版・回答方式・検索器）ごとの集計（F-A61）。"""

    label: str
    version: str
    answer_mode: str
    retriever: str
    turns: int
    errors: int
    no_hit: int
    with_text: int
    good: int
    bad: int
    reads: int
    downloads: int
    chats: int
    median_seconds: float
    tokens: int


class RecentQuestion(BaseModel):
    time: str
    question: str
    answer_mode: str
    shown: int
    error: bool


class UsageView(BaseModel):
    turns: int
    tokens: int
    errors: int
    paper_chats: int
    by_mode: dict[str, int]
    no_hit_questions: list[str]
    recent: list[RecentQuestion]
    conditions: list[ConditionRow]
    # いまの「条件の名前」。以後の記録に付く（F-A62）
    label: str


class LabelRequest(BaseModel):
    label: str = Field(max_length=50)
