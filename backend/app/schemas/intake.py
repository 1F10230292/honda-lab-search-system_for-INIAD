"""「卒論を登録」と、論文ファイルのまとめての登録の入出力。

画面側の型（frontend/src/api/intakeTypes.ts）と一致させる。
学籍番号と # が入るのは、UrlIssue（フォルダ URL を先に直す画面）と MatchTargetView
（論文ファイルの登録先を確かめる一覧）だけ（N-02）。
"""

from typing import Literal

from pydantic import BaseModel, Field

MAX_TEXT = 20000


class RowEdit(BaseModel):
    """内容確認の画面で直せる項目（F-A24）。"""

    title: str = Field(max_length=500)
    folder_url: str = Field(max_length=2000)
    restricted: bool
    abstract: str = Field(max_length=MAX_TEXT)
    summary: str = Field(max_length=MAX_TEXT)


class IntakeRow(RowEdit):
    index: int
    action: Literal["new", "update"]
    # 更新のときの、登録済みの卒論の番号
    target_id: str
    has_paper: bool


class UrlIssue(BaseModel):
    index: int
    student_id: str
    csv_no: str


class SimilarChoice(BaseModel):
    mark: str
    title: str
    old_id: str
    old_title: str
    same: bool


class CsvInfo(BaseModel):
    name: str
    count: int
    used: list[str]
    ignored_count: int


class StashedFileView(BaseModel):
    key: int
    name: str
    size: int


class JobView(BaseModel):
    done: bool
    stage: str
    done_files: int
    total_files: int
    text: str
    warn: bool


class IntakeView(BaseModel):
    csv: CsvInfo | None
    rows: list[IntakeRow]
    url_issues: list[UrlIssue]
    similar: list[SimilarChoice]
    files: list[StashedFileView]
    job: JobView | None


class SimilarRequest(BaseModel):
    mark: str = Field(max_length=50)
    same: bool


class EditsRequest(BaseModel):
    edits: list[RowEdit] = Field(max_length=2000)


class MatchedFile(StashedFileView):
    # 自動で選んだ登録先（MatchTargetView.key）。見つからなければ None
    auto: str | None
    note: str


class MatchTargetView(BaseModel):
    key: str
    title: str
    csv_no: str
    student_id: str


class MatchView(BaseModel):
    files: list[MatchedFile]
    targets: list[MatchTargetView]


class PicksRequest(BaseModel):
    """預かっているファイルの key → 登録先の key。「登録しない」ファイルは入れない。"""

    picks: dict[str, str] = Field(default_factory=dict, max_length=300)
    # 公開と同時に、要点の作成と索引の更新まで行う（F-A29）
    build_after: bool = False


class BatchResult(BaseModel):
    text: str
    warn: bool
