"""「データ」の、論文ファイルのまとめての登録（F-A43）。照合と確認の一覧は、「卒論を登録」と同じ。"""

from dataclasses import dataclass, field

from app.repositories.thesis_repository import ThesisRepository
from app.schemas.intake import BatchResult, MatchView
from app.schemas.thesis import ThesisStatus
from app.services.file_stash import FileStash
from app.services.intake_job import PaperBatch
from app.services.intake_service import IntakeError
from app.services.intake_views import match_view
from app.services.paper_matching import MatchTarget
from app.services.paper_registry import PaperRegistry


@dataclass
class PaperBatchService:
    theses: ThesisRepository
    papers: PaperRegistry
    stash: FileStash = field(default_factory=FileStash)

    def match(self) -> MatchView:
        """預かっているファイルが、検索に出ている卒論のどれのものかを調べる。"""
        targets = [
            MatchTarget(t.id, t.csv_no, t.student_id, t.title, t.title_en)
            for t in self.theses.list_by_status(ThesisStatus.APPROVED)
        ]
        return match_view(self.stash.files(), targets)

    def save(self, picks: dict[str, str]) -> BatchResult:
        by_key = {str(file.key): file for file in self.stash.files()}
        chosen = [(by_key[key], thesis_id) for key, thesis_id in picks.items() if key in by_key]
        if not chosen:
            raise IntakeError("登録するファイルがありません。")
        if len({thesis_id for _, thesis_id in chosen}) < len(chosen):
            raise IntakeError("同じ卒論に 2 つのファイルが割り当てられています。")
        batch = PaperBatch(total=len(chosen))
        for file, thesis_id in chosen:
            batch.save(self.papers, self.theses, thesis_id, file.data)
        self.stash.clear()
        text, warn = batch.result()
        return BatchResult(text=text, warn=warn)
