"""論文ファイルと卒論の結び付き。番号の指す卒論が入れ替わったとき、前の人の論文を出さないために要る。

ファイルの名前は番号（T012.pdf）だけなので、データベースを別の時点に戻すと、番号の指す卒論が変わりうる。
登録のときに「どの卒論のファイルか」の目印を設定に残し、学生に渡す前に、いまの卒論と合うかを確かめる。
"""

import hashlib
import re
import secrets

from app.repositories.paper_files import FileStamp, PaperFiles
from app.repositories.settings_repository import SettingsRepository
from app.repositories.thesis_repository import ThesisRepository
from app.schemas.thesis import ThesisRecord, ThesisStatus
from app.services.pdf_check import check_pdf

BINDING_PREFIX = "paper:"
SALT_KEY = "paper_salt"
MAX_PAGE_COUNTS = 2000
UNSAFE_NAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class PaperRegistry:
    def __init__(
        self, files: PaperFiles, theses: ThesisRepository, settings: SettingsRepository
    ) -> None:
        self._files = files
        self._theses = theses
        self._settings = settings
        self._salt = ""  # 1 回決めたら変わらないので、読むのは最初だけ
        # ページ数 {(番号, ファイルの目印): ページ数}。
        # ページを 1 枚出すたびに、PDF 全体を読み直さないために覚える
        self._page_counts: dict[tuple[str, FileStamp], int] = {}

    @property
    def files(self) -> PaperFiles:
        return self._files

    def save(self, thesis: ThesisRecord, data: bytes) -> int:
        """PDF かを確かめて保存し、この卒論のものだという目印を残す。ページ数を返す。"""
        pages = check_pdf(data)
        self._files.save(thesis.id, data)
        self._settings.set(BINDING_PREFIX + thesis.id, self._fingerprint(thesis))
        return pages

    def delete(self, thesis_id: str) -> bool:
        deleted = self._files.delete(thesis_id)
        if deleted:
            self._settings.delete(BINDING_PREFIX + thesis_id)
        return deleted

    def is_bound(self, thesis: ThesisRecord) -> bool:
        saved = self._settings.get(BINDING_PREFIX + thesis.id)
        return saved != "" and saved == self._fingerprint(thesis)

    def servable(self, thesis_id: str) -> tuple[ThesisRecord, FileStamp] | None:
        """学生に見せてよい論文なら、卒論とファイルの目印を返す。

        条件は 4 つ：ファイルがある／承認済み／確認が必要ではない／登録したときと同じ卒論。
        覚えている情報は使わず、毎回データベースを読み直す（あとから公開をやめた卒論を渡さないため）。
        """
        stamp = self._files.stamp(thesis_id)
        if stamp is None:
            return None
        thesis = self._theses.get(thesis_id)
        if thesis is None or thesis.status is not ThesisStatus.APPROVED or thesis.restricted:
            return None
        return (thesis, stamp) if self.is_bound(thesis) else None

    def page_count(self, thesis_id: str, stamp: FileStamp) -> int:
        """ページ数。ファイルが差し替えられたら（目印が変わったら）、数え直す。"""
        key = (thesis_id, stamp)
        if key not in self._page_counts:
            if len(self._page_counts) >= MAX_PAGE_COUNTS:
                self._page_counts.clear()
            self._page_counts[key] = check_pdf(self._files.path(thesis_id).read_bytes())
        return self._page_counts[key]

    def orphan_ids(self) -> list[str]:
        """卒論が登録されていない番号の論文ファイル。"""
        known = {thesis.id for thesis in self._theses.list_by_status(None)}
        return [thesis_id for thesis_id in self._files.stored_ids() if thesis_id not in known]

    def _fingerprint(self, thesis: ThesisRecord) -> str:
        if not self._salt:
            self._salt = self._settings.get(SALT_KEY)
        if not self._salt:
            self._salt = secrets.token_hex(16)
            self._settings.set(SALT_KEY, self._salt)
        salt = self._salt
        # 学籍番号そのものは残さず、戻せない符号にする
        code = hashlib.sha256(f"{salt}|{thesis.student_id}".encode()).hexdigest()[:32]
        return f"{thesis.created_at}|{code}"


def download_name(thesis: ThesisRecord) -> str:
    """「T012_タイトル.pdf」の形。学籍番号・氏名・元のファイル名は入れない。"""
    title = UNSAFE_NAME_CHARS.sub("", thesis.title)
    title = re.sub(r"\s+", " ", title).strip()[:40].rstrip(" .")
    return f"{thesis.id}_{title}.pdf" if title else f"{thesis.id}.pdf"
