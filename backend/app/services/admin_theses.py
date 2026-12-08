"""管理画面の「データ」の処理：件数、一覧、編集、検索から外す、削除、CSV での保存。"""

import csv
import io
from dataclasses import dataclass

from app.repositories.thesis_repository import ThesisRepository
from app.schemas.admin_data import AdminPaper, AdminThesis, DeleteResult, Overview, ThesisEdit
from app.schemas.thesis import ThesisRecord, ThesisStatus
from app.services.paper_registry import PaperRegistry
from app.services.pdf_check import PaperError, check_pdf

# 書き出す CSV の列。学籍番号・氏名・# は入れない（F-A49）
EXPORT_COLUMNS = (
    "id",
    "title",
    "title_en",
    "project",
    "folder_url",
    "paper_url",
    "restricted",
    "abstract",
    "summary",
)


class EditError(Exception):
    """利用者に見せてよい理由だけを入れる。"""


@dataclass
class AdminTheses:
    theses: ThesisRepository
    papers: PaperRegistry

    def overview(self) -> Overview:
        approved = self.theses.list_by_status(ThesisStatus.APPROVED)
        counts = self.theses.count_by_status()
        return Overview(
            searchable=len(approved),
            with_abstract=sum(bool(t.abstract.strip()) for t in approved),
            with_summary=sum(bool(t.summary.strip()) for t in approved),
            with_url=sum(bool(t.folder_url or t.paper_url) for t in approved),
            pending=counts.get(ThesisStatus.PENDING, 0),
            rejected=counts.get(ThesisStatus.REJECTED, 0),
            orphan_papers=self.papers.orphan_ids(),
        )

    def list_all(self) -> list[AdminThesis]:
        return [self._view(thesis) for thesis in self.theses.list_by_status(None)]

    def detail(self, thesis_id: str) -> AdminThesis | None:
        thesis = self.theses.get(thesis_id)
        return self._view(thesis, count_pages=True) if thesis else None

    def edit(self, thesis_id: str, changes: ThesisEdit) -> AdminThesis | None:
        if self.theses.get(thesis_id) is None:
            return None
        values = changes.model_dump(exclude_none=True)
        for name in ("folder_url", "paper_url"):
            url = str(values.get(name, "")).strip()
            if url and not url.startswith(("http://", "https://")):
                raise EditError("URL は http:// か https:// で始めてください。")
        cleaned = {k: v.strip() if isinstance(v, str) else v for k, v in values.items()}
        if cleaned.get("title") == "":
            raise EditError("タイトルを入れてください。")
        self.theses.update(thesis_id, cleaned)
        return self.detail(thesis_id)

    def unpublish(self, thesis_id: str) -> bool:
        """検索から外す（承認待ちに戻す）。"""
        if self.theses.get(thesis_id) is None:
            return False
        self.theses.update(thesis_id, {"status": ThesisStatus.PENDING.value})
        return True

    def delete(self, thesis_ids: list[str]) -> DeleteResult:
        """卒論と、その論文ファイルを消す。"""
        files_left = [thesis_id for thesis_id in thesis_ids if not self.papers.delete(thesis_id)]
        return DeleteResult(deleted=self.theses.delete(thesis_ids), files_left=files_left)

    def export_csv(self) -> str:
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\r\n")
        writer.writerow(EXPORT_COLUMNS)
        for thesis in self.theses.list_by_status(ThesisStatus.APPROVED):
            row = thesis.model_dump()
            writer.writerow([_cell(row[name]) for name in EXPORT_COLUMNS])
        # Excel が文字化けしないよう、先頭に目印（BOM）を付ける
        return "﻿" + output.getvalue()

    def _view(self, thesis: ThesisRecord, count_pages: bool = False) -> AdminThesis:
        values = thesis.model_dump(exclude={"student_id", "csv_no", "review_note", "created_at"})
        return AdminThesis(**values, paper=self._paper(thesis, count_pages))

    def _paper(self, thesis: ThesisRecord, count_pages: bool) -> AdminPaper | None:
        stamp = self.papers.files.stamp(thesis.id)
        if stamp is None:
            return None
        pages = None
        if count_pages:
            try:
                pages = check_pdf(self.papers.files.path(thesis.id).read_bytes())
            except (PaperError, OSError):
                pages = None
        return AdminPaper(
            size=stamp.size,
            updated=stamp.updated_text,
            needs_reupload=not self.papers.is_bound(thesis),
            pages=pages,
        )


def _cell(value: object) -> str:
    """表計算ソフトが式として実行しないよう、式に見える値の先頭に ' を付ける。"""
    text = "はい" if value is True else "" if value is False else str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text
