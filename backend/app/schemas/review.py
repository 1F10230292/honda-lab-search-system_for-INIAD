"""「承認待ち」の入出力。画面側の型（frontend/src/api/reviewTypes.ts）と一致させる。

承認待ちは、学籍番号と # を出してよい、決まった 3 か所の 1 つ（N-02）。
"""

from typing import Literal

from pydantic import BaseModel, Field


class PendingThesis(BaseModel):
    id: str
    title: str
    abstract: str
    summary: str
    project: str
    folder_url: str
    paper_url: str
    restricted: bool
    student_id: str
    csv_no: str
    # 自動チェックで見つかった、確かめてほしいこと（無ければ空）
    checks: list[str]


class RejectedThesis(BaseModel):
    id: str
    title: str
    review_note: str


class ReviewList(BaseModel):
    pending: list[PendingThesis]
    rejected: list[RejectedThesis]


class ReviewRequest(BaseModel):
    """approve：承認する／reject：差し戻す（理由を残す）／restore：差し戻しを、承認待ちに戻す。"""

    action: Literal["approve", "reject", "restore"]
    note: str = Field(default="", max_length=1000)
