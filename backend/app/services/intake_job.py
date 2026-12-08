"""「公開する」の中身（F-A21・F-A30）。卒論を書き込み、論文ファイルを保存し、選んでいれば要点と索引を作る。

別のスレッドで動くので、画面を閉じても最後まで進む。進み具合と結果は Job に書き込む。
結果の文には、ファイルの名前ではなく卒論の番号を書く（名前には氏名が入っていることが多いため）。
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field

from app.repositories.thesis_repository import ThesisRepository
from app.schemas.intake import JobView, RowEdit
from app.schemas.thesis import ThesisFields, ThesisStatus
from app.services.intake_plan import PlanItem
from app.services.paper_registry import PaperRegistry
from app.services.pdf_check import PaperError

# 要点と索引を作る処理。知らせる文を返す。できなければ、理由を付けて例外を投げる
Finisher = Callable[[], str]
FINISH_FAILED = "要点・索引の更新に失敗しました（「要点・索引」からやり直せます）。"
logger = logging.getLogger(__name__)


@dataclass
class PaperBatch:
    """論文ファイルをまとめて登録するときの、進み具合と結果。"""

    total: int
    saved: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)

    def save(
        self, papers: PaperRegistry, theses: ThesisRepository, thesis_id: str, data: bytes
    ) -> None:
        thesis = theses.get(thesis_id)
        try:
            if thesis is None:
                raise PaperError("卒論がありません。")
            papers.save(thesis, data)
            self.saved.append(thesis_id)
        except (PaperError, OSError) as error:
            reason = str(error) if isinstance(error, PaperError) else "保存できませんでした。"
            self.failed.append(f"{thesis_id}：{reason}")

    def result(self) -> tuple[str, bool]:
        text = f"論文ファイルを {len(self.saved)} 件登録しました。"
        if self.failed:
            lines = "\n".join(f"・{line}" for line in self.failed)
            text += f"\n登録できなかったファイル（{len(self.failed)} 件）:\n{lines}"
        return text, bool(self.failed)


@dataclass
class Job:
    batch: PaperBatch
    done: bool = False
    stage: str = "卒論と論文ファイルを登録しています"
    text: str = ""
    warn: bool = False

    def view(self) -> JobView:
        finished = len(self.batch.saved) + len(self.batch.failed)
        return JobView(
            done=self.done,
            stage=self.stage,
            done_files=finished,
            total_files=self.batch.total,
            text=self.text,
            warn=self.warn,
        )


def apply_row(theses: ThesisRepository, item: PlanItem, edit: RowEdit) -> tuple[str, bool]:
    """1 行を書き込む。(卒論の番号, 新規だったか) を返す。"""
    row, target = item.row, item.target
    if target is None:
        fields = ThesisFields(
            title=edit.title,
            title_en=row.title_en,
            abstract=edit.abstract,
            abstract_en=row.abstract_en,
            summary=edit.summary,
            project="",
            folder_url=edit.folder_url,
            paper_url="",
            restricted=edit.restricted,
            student_id=row.student_id,
            csv_no=row.csv_no,
        )
        return theses.insert(fields, ThesisStatus.APPROVED).id, True
    changes: dict[str, str | bool] = {
        "title": edit.title,
        "title_en": row.title_en or target.title_en,
        "folder_url": edit.folder_url,
        "restricted": edit.restricted,
        "student_id": row.student_id or target.student_id,
        "csv_no": row.csv_no or target.csv_no,
        "summary": edit.summary,
        "status": ThesisStatus.APPROVED.value,
    }
    if edit.abstract != target.abstract:
        changes["abstract"] = edit.abstract
        changes["abstract_en"] = row.abstract_en
        # アブストラクトが変わり、要点は直していないとき。要点は作り直す
        if edit.summary == target.summary:
            changes["summary"] = ""
    theses.update(target.id, changes)
    return target.id, False


@dataclass
class PublishWork:
    plan: list[PlanItem]
    edits: list[RowEdit]
    # (論文ファイルの中身, 行の番号)
    papers: list[tuple[bytes, int]]
    finisher: Finisher | None


def run_publish(
    theses: ThesisRepository, papers: PaperRegistry, work: PublishWork, job: Job
) -> None:
    """卒論を書き込み、論文ファイルを保存し、選んでいれば要点と索引を作る。結果は job に入れる。"""
    new = updated = 0
    failed, finish, finish_failed = False, None, False
    try:
        ids: dict[int, str] = {}
        for index, (item, edit) in enumerate(zip(work.plan, work.edits, strict=True)):
            ids[index], is_new = apply_row(theses, item, edit)
            new, updated = new + is_new, updated + (not is_new)
        for data, index in work.papers:
            job.batch.save(papers, theses, ids[index], data)
        if work.finisher is not None:
            job.stage = "要点と索引を作っています"
            try:
                finish = work.finisher()
            except Exception:
                logger.exception("要点・索引の更新に失敗")
                finish, finish_failed = FINISH_FAILED, True
    except Exception:  # 思いがけない失敗でも、「公開中」の表示のままにしない
        logger.exception("公開の処理に失敗")
        failed = True
    _set_result(job, new, updated, failed, finish)
    job.warn = job.warn or finish_failed


def _set_result(job: Job, new: int, updated: int, failed: bool, finish: str | None) -> None:
    """公開の結果を、知らせる文にして job に入れる。"""
    text = f"公開しました（追加 {new} 件・更新 {updated} 件）。"
    warn = False
    if job.batch.total:
        papers_text, warn = job.batch.result()
        text += "\n" + papers_text
    if failed:
        text += "\n途中でうまくいかなかったため、一部しか公開できていないかもしれません。"
        text += "「データ」の一覧で確かめてください。"
        warn = True
    elif finish is not None:
        text += "\n" + finish
    else:
        text += "\n要点の作成と索引の更新は、まだ行っていません（「要点・索引」から行えます）。"
    job.text, job.warn = text, warn
