"""卒論の形。ThesisRecord は内部用、PublicThesis は学生画面と LLM に渡してよい形。"""

from enum import StrEnum

from pydantic import BaseModel


class ThesisStatus(StrEnum):
    APPROVED = "approved"
    PENDING = "pending"
    REJECTED = "rejected"


class ThesisFields(BaseModel):
    """管理者が書き換えられる項目。"""

    title: str
    title_en: str = ""
    abstract: str = ""
    abstract_en: str = ""
    summary: str = ""
    project: str = ""
    folder_url: str = ""
    paper_url: str = ""
    restricted: bool = False
    # 学籍番号と #（#には学籍番号が入っている）。管理画面の決まった 3 か所にしか出さない
    student_id: str = ""
    csv_no: str = ""


class ThesisRecord(ThesisFields):
    """データベースの 1 行。学生画面や LLM には、必ず PublicThesis に変えてから渡す。"""

    id: str
    status: ThesisStatus = ThesisStatus.APPROVED
    review_note: str = ""
    created_at: str = ""
    updated_at: str = ""


class PublicThesis(BaseModel):
    """学籍番号・# を持たない。確認が必要な卒論はリンクも持たない。"""

    id: str
    title: str
    summary: str | None
    project: str | None
    restricted: bool
    paper_url: str | None
    folder_url: str | None
    url_note: str
