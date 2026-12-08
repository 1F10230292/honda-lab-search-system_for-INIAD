"""管理画面の「データ」の入出力。画面側の型（frontend/src/api/adminDataTypes.ts）と一致させる。

ここの形には、学籍番号と # を入れない（出してよいのは、決まった 3 か所だけ。N-02）。
"""

from pydantic import BaseModel, Field

from app.schemas.thesis import ThesisStatus

MAX_TEXT = 20000
MAX_URL = 2000


class AdminPaper(BaseModel):
    size: int
    updated: str
    # 登録したときと別の卒論になっている（学生には出していない）。登録し直しが要る
    needs_reupload: bool
    # 一覧では数えない（PDF を開く必要があるため）。1 件の詳細でだけ入る
    pages: int | None = None


class AdminThesis(BaseModel):
    id: str
    title: str
    title_en: str
    abstract: str
    summary: str
    project: str
    folder_url: str
    paper_url: str
    restricted: bool
    status: ThesisStatus
    updated_at: str
    paper: AdminPaper | None


class Overview(BaseModel):
    searchable: int
    with_abstract: int
    with_summary: int
    with_url: int
    pending: int
    rejected: int
    # 卒論が登録されていない番号の論文ファイル
    orphan_papers: list[str]


class ThesisEdit(BaseModel):
    """送られた項目だけを書き換える。"""

    title: str | None = Field(default=None, min_length=1, max_length=500)
    project: str | None = Field(default=None, max_length=200)
    folder_url: str | None = Field(default=None, max_length=MAX_URL)
    paper_url: str | None = Field(default=None, max_length=MAX_URL)
    restricted: bool | None = None
    abstract: str | None = Field(default=None, max_length=MAX_TEXT)
    summary: str | None = Field(default=None, max_length=MAX_TEXT)


class IdsRequest(BaseModel):
    ids: list[str] = Field(min_length=1, max_length=1000)


class DeleteResult(BaseModel):
    deleted: int
    # ほかのプログラムが開いていて、消せなかった論文ファイル
    files_left: list[str]


class PaperSaved(BaseModel):
    pages: int
