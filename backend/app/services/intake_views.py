"""「卒論を登録」の画面に返す形を作る、小さな関数。"""

import re

from app.schemas.intake import (
    MatchedFile,
    MatchTargetView,
    MatchView,
    RowEdit,
    SimilarChoice,
    StashedFileView,
    UrlIssue,
)
from app.services.file_stash import StashedFile
from app.services.intake_plan import PlanItem
from app.services.paper_matching import MatchTarget, match_files


def default_edit(item: PlanItem) -> RowEdit:
    """直す前の内容。CSV に無い項目は、登録済みの卒論のものを使う。"""
    row, target = item.row, item.target
    return RowEdit(
        title=row.title,
        folder_url=row.folder_url or (target.folder_url if target else ""),
        restricted=target.restricted if target else False,
        abstract=row.abstract or (target.abstract if target else ""),
        summary=target.summary if target else "",
    )


DRIVE_URL = re.compile(r"^https?://(drive|docs)\.google\.com/")


def url_issues(plan: list[PlanItem], edits: list[RowEdit]) -> list[UrlIssue]:
    """フォルダ URL が無い、または Google ドライブ以外の行（F-A23）。学籍番号と # は、ここだけ。"""
    return [
        UrlIssue(index=n, student_id=item.row.student_id, csv_no=item.row.csv_no)
        for n, (item, edit) in enumerate(zip(plan, edits, strict=True))
        if not DRIVE_URL.match(edit.folder_url.strip())
    ]


def file_views(files: list[StashedFile]) -> list[StashedFileView]:
    return [StashedFileView(key=f.key, name=f.name, size=len(f.data)) for f in files]


def similar_choices(plan: list[PlanItem]) -> list[SimilarChoice]:
    return [
        SimilarChoice(
            mark=item.mark(index),
            title=item.row.title[:40],
            old_id=item.similar.id,
            old_title=item.similar.title[:40],
            same=item.target is not None,
        )
        for index, item in enumerate(plan)
        if item.similar is not None
    ]


def match_view(files: list[StashedFile], targets: list[MatchTarget]) -> MatchView:
    """登録先を確かめる一覧（F-A28）。ここにだけ、# と学籍番号を並べる。"""
    matches = match_files([(file.name, file.data) for file in files], targets)
    return MatchView(
        files=[
            MatchedFile(
                key=file.key,
                name=file.name,
                size=len(file.data),
                auto=match.target,
                note=match.note,
            )
            for file, match in zip(files, matches, strict=True)
        ],
        targets=[
            MatchTargetView(key=t.key, title=t.title, csv_no=t.csv_no, student_id=t.student_id)
            for t in targets
        ],
    )
