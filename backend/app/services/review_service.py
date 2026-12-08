"""承認待ちの卒論の一覧と自動チェック、承認・差し戻し（F-A50〜F-A52）。"""

from dataclasses import dataclass

from app.repositories.thesis_repository import ThesisRepository
from app.schemas.review import PendingThesis, RejectedThesis, ReviewList, ReviewRequest
from app.schemas.thesis import ThesisRecord, ThesisStatus
from app.services.intake_plan import SIMILAR, norm_title, similarity
from app.services.intake_views import DRIVE_URL


class ReviewError(Exception):
    """利用者に見せてよい理由。"""


def checks_of(thesis: ThesisRecord, others: list[ThesisRecord]) -> list[str]:
    """確かめてほしいこと：URL の形、重複の疑い、足りない項目。"""
    found = []
    for label, url in (("フォルダ URL", thesis.folder_url), ("論文 URL", thesis.paper_url)):
        if url and not url.startswith(("http://", "https://")):
            found.append(f"{label} が http:// か https:// で始まっていません。")
    if not thesis.folder_url:
        found.append("フォルダ URL がありません。")
    elif not DRIVE_URL.match(thesis.folder_url):
        found.append("フォルダ URL が、Google ドライブ以外です。")
    for other in others:
        if other.id == thesis.id:
            continue
        if norm_title(other.title) == norm_title(thesis.title):
            found.append(f"{other.id} と、タイトルが同じです（重複の疑い）。")
        elif similarity(other.title, thesis.title) >= SIMILAR:
            found.append(f"{other.id} と、タイトルが似ています（重複の疑い）。")
        elif thesis.student_id and other.student_id.upper() == thesis.student_id.upper():
            found.append(f"{other.id} と、学籍番号が同じです（重複の疑い）。")
    if not thesis.abstract.strip():
        found.append("アブストラクトがありません。")
    if not thesis.summary.strip():
        found.append("要点がありません。")
    return found


@dataclass
class ReviewService:
    theses: ThesisRepository

    def listing(self) -> ReviewList:
        everything = self.theses.list_by_status(None)
        pending = [
            PendingThesis(
                **thesis.model_dump(exclude={"status", "review_note", "created_at", "updated_at"}),
                checks=checks_of(thesis, everything),
            )
            for thesis in everything
            if thesis.status is ThesisStatus.PENDING
        ]
        rejected = [
            RejectedThesis(id=t.id, title=t.title, review_note=t.review_note)
            for t in everything
            if t.status is ThesisStatus.REJECTED
        ]
        return ReviewList(pending=pending, rejected=rejected)

    def review(self, thesis_id: str, request: ReviewRequest) -> None:
        thesis = self.theses.get(thesis_id)
        if thesis is None:
            raise ReviewError("その卒論はありません。")
        expected = ThesisStatus.REJECTED if request.action == "restore" else ThesisStatus.PENDING
        if thesis.status is not expected:
            raise ReviewError("この卒論の状態が、変わっています。画面を読み直してください。")
        if request.action == "approve":
            changes = {"status": ThesisStatus.APPROVED.value, "review_note": ""}
        elif request.action == "reject":
            changes = {"status": ThesisStatus.REJECTED.value, "review_note": request.note.strip()}
        else:
            changes = {"status": ThesisStatus.PENDING.value}
        self.theses.update(thesis_id, dict(changes))
