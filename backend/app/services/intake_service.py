"""「卒論を登録」の進行：CSV → 内容確認 → 論文 → 最終確認 → 公開（F-A20〜F-A30）。

覚えておくのは、選んだ CSV の必要な列、直した内容、預かった論文ファイル、公開の進み具合。
プログラムが動いている間だけ覚え、公開が終わったら捨てる。データベースに書くのは、公開のときだけ。
"""

import logging
import re
import threading
from dataclasses import dataclass

from app.repositories.thesis_repository import ThesisRepository
from app.schemas.intake import CsvInfo, IntakeRow, IntakeView, JobView, RowEdit
from app.services.csv_rows import CsvContent, read_csv
from app.services.file_stash import FileStash, StashedFile
from app.services.intake_job import Finisher, Job, PaperBatch, apply_row, result_text
from app.services.intake_plan import PlanItem, make_plan
from app.services.intake_views import default_edit, file_views, similar_choices, url_issues
from app.services.paper_registry import PaperRegistry

STALE = "CSV が選ばれていないか、内容が変わりました。最初の画面から、やり直してください。"
RUNNING = "公開の処理が、まだ終わっていません。終わってから、やり直してください。"
FINISH_FAILED = "要点・索引の更新に失敗しました（「要点・索引」からやり直せます）。"
logger = logging.getLogger(__name__)


class IntakeError(Exception):
    """利用者に見せてよい理由と、返す番号。"""

    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


@dataclass
class LoadedCsv:
    name: str
    content: CsvContent


class IntakeService:
    def __init__(self, theses: ThesisRepository, papers: PaperRegistry) -> None:
        self._theses = theses
        self._papers = papers
        self._lock = threading.RLock()
        self._csv: LoadedCsv | None = None
        self._not_same: set[str] = set()
        self._edits: list[RowEdit] | None = None
        self._job: Job | None = None
        self.stash = FileStash()

    def view(self) -> IntakeView:
        with self._lock:
            job = self._job.view() if self._job else None
            files = file_views(self.stash.files())
            if self._csv is None:
                return IntakeView(
                    csv=None, rows=[], url_issues=[], similar=[], files=files, job=job
                )
            plan, edits = self.plan()
            content = self._csv.content
            info = CsvInfo(
                name=self._csv.name,
                count=len(content.rows),
                used=content.used,
                ignored_count=content.ignored_count,
            )
            rows = [
                self._row(n, item, edit)
                for n, (item, edit) in enumerate(zip(plan, edits, strict=True))
            ]
            issues = url_issues(plan, edits)
            similar = similar_choices(plan)
            return IntakeView(
                csv=info, rows=rows, url_issues=issues, similar=similar, files=files, job=job
            )

    def plan(self) -> tuple[list[PlanItem], list[RowEdit]]:
        """いまの計画と、行ごとの内容（直していなければ、CSV と登録済みの内容から作る）。"""
        with self._lock:
            if self._csv is None:
                raise IntakeError(STALE, 409)
            existing = self._theses.list_by_status(None)
            plan = make_plan(self._csv.content.rows, existing, self._not_same)
            edits = self._edits or [default_edit(item) for item in plan]
            return plan, edits

    def load_csv(self, name: str, data: bytes) -> None:
        with self._lock:
            self._ensure_idle()
            self._csv = LoadedCsv(name or "data.csv", read_csv(data))
            self._not_same, self._edits, self._job = set(), None, None

    def set_similar(self, mark: str, same: bool) -> None:
        """タイトルが似ている卒論を、同じ卒論（更新）にするか、別の卒論（新規）にするか。"""
        with self._lock:
            _, edits = self.plan()
            (self._not_same.discard if same else self._not_same.add)(mark)
            plan, _ = self.plan()
            head = mark.split("-")[0]
            if head.isdigit() and int(head) < len(plan):
                # 登録先が変わるので、その行の内容は作り直す
                edits[int(head)] = default_edit(plan[int(head)])
            self._edits = edits

    def save_edits(self, edits: list[RowEdit]) -> None:
        with self._lock:
            plan, _ = self.plan()
            if len(edits) != len(plan):
                raise IntakeError(STALE, 409)
            cleaned = [_clean(edit) for edit in edits]
            for number, edit in enumerate(cleaned, 1):
                if not edit.title:
                    raise IntakeError(f"No.{number}：タイトルが空です。")
                if edit.folder_url and not edit.folder_url.startswith(("http://", "https://")):
                    raise IntakeError(f"No.{number}：URL は http(s):// で始めてください。")
            self._edits = cleaned

    def publish(self, picks: dict[str, str], finisher: Finisher | None) -> JobView:
        with self._lock:
            self._ensure_idle()
            plan, edits = self.plan()
            pairs = self._pairs(picks, len(plan))
            job = Job(PaperBatch(total=len(pairs)))
            self._job = job
        work = threading.Thread(
            target=self._run, args=(plan, edits, pairs, job, finisher), daemon=True
        )
        work.start()
        return job.view()

    def reset(self) -> None:
        with self._lock:
            self._ensure_idle()
            self._forget()
            self._job = None

    def _row(self, index: int, item: PlanItem, edit: RowEdit) -> IntakeRow:
        target = item.target
        target_id = target.id if target else ""
        return IntakeRow(
            **edit.model_dump(),
            index=index,
            action="update" if target else "new",
            target_id=target_id,
            has_paper=bool(target) and self._papers.files.stamp(target_id) is not None,
        )

    def _pairs(self, picks: dict[str, str], rows: int) -> list[tuple[StashedFile, int]]:
        """(預かっているファイル, 行の番号) の組。同じ行に 2 つは不可（F-A28）。"""
        by_key = {str(file.key): file for file in self.stash.files()}
        chosen: dict[int, StashedFile] = {}
        for key, target in picks.items():
            if key not in by_key or not re.fullmatch(r"R[0-9]{1,5}", target):
                continue
            index = int(target[1:])
            if index >= rows:
                continue
            if index in chosen:
                raise IntakeError("同じ卒論に 2 つのファイルが割り当てられています。")
            chosen[index] = by_key[key]
        return [(file, index) for index, file in sorted(chosen.items())]

    def _run(
        self,
        plan: list[PlanItem],
        edits: list[RowEdit],
        pairs: list[tuple[StashedFile, int]],
        job: Job,
        finisher: Finisher | None,
    ) -> None:
        new = updated = 0
        error, finish, finish_failed = "", None, False
        try:
            ids: dict[int, str] = {}
            for index, (item, edit) in enumerate(zip(plan, edits, strict=True)):
                ids[index], is_new = apply_row(self._theses, item, edit)
                new, updated = new + is_new, updated + (not is_new)
            for file, index in pairs:
                job.batch.save(self._papers, self._theses, ids[index], file.data)
            if finisher is not None:
                job.stage = "要点と索引を作っています"
                try:
                    finish = finisher()
                except Exception:
                    logger.exception("要点・索引の更新に失敗")
                    finish, finish_failed = FINISH_FAILED, True
        except Exception as failure:  # 思いがけない失敗でも、「公開中」の表示のままにしない
            logger.exception("公開の処理に失敗")
            error = type(failure).__name__
        finally:
            with self._lock:
                self._forget()
                result_text(job, new, updated, error, finish)
                job.warn = job.warn or finish_failed
                job.done = True

    def _forget(self) -> None:
        self._csv, self._edits, self._not_same = None, None, set()
        self.stash.clear()

    def _ensure_idle(self) -> None:
        if self._job is not None and not self._job.done:
            raise IntakeError(RUNNING, 409)


def _clean(edit: RowEdit) -> RowEdit:
    values = {k: v.strip() if isinstance(v, str) else v for k, v in edit.model_dump().items()}
    return RowEdit(**values)
