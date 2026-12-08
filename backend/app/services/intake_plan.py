"""CSV の行を「新規」「更新」に分ける（F-A25・F-A26）。データベースは変更しない。

登録済みの卒論と同じものかは、# → 学籍番号 → タイトル（空白・記号を無視して一致）の順に見る。
どれにも当たらず、タイトルがよく似た卒論があれば「同じ卒論かもしれない」とし、管理者が選べるようにする。
"""

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass

from app.schemas.thesis import ThesisRecord
from app.services.csv_rows import CsvRow

# タイトルの 2 文字ずつの一致率が、これ以上なら「同じ卒論かもしれない」
SIMILAR = 0.6


@dataclass
class PlanItem:
    row: CsvRow
    # 更新する卒論。None なら新規
    target: ThesisRecord | None = None
    # タイトルが似ているだけで選ばれた卒論（管理者が「別の卒論」にできる）
    similar: ThesisRecord | None = None

    def mark(self, index: int) -> str:
        return f"{index}-{self.similar.id}" if self.similar else ""


def norm_title(text: str) -> str:
    """全角と半角、大文字と小文字、空白、記号の違いを無くす。"""
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).lower())


def similarity(first: str, second: str) -> float:
    a, b = _pairs(norm_title(first)), _pairs(norm_title(second))
    return len(a & b) / max(len(a), len(b)) if a and b else 0.0


def _pairs(text: str) -> set[str]:
    return {text[i : i + 2] for i in range(len(text) - 1)}


def make_plan(
    rows: list[CsvRow], existing: list[ThesisRecord], not_same: set[str]
) -> list[PlanItem]:
    taken: set[str] = set()
    plan = []
    for index, row in enumerate(rows):
        item = _plan_row(row, [thesis for thesis in existing if thesis.id not in taken])
        if item.target is not None:
            taken.add(item.target.id)
        if item.similar is not None and item.mark(index) in not_same:
            item.target = None
        plan.append(item)
    return plan


def _plan_row(row: CsvRow, free: list[ThesisRecord]) -> PlanItem:
    names = {norm_title(row.title), norm_title(row.title_en)} - {""}
    checks: list[Callable[[ThesisRecord], bool]] = [
        lambda t: bool(row.csv_no) and t.csv_no.lower() == row.csv_no.lower(),
        lambda t: bool(row.student_id) and t.student_id.upper() == row.student_id.upper(),
        lambda t: bool({norm_title(t.title), norm_title(t.title_en)} & names),
    ]
    for check in checks:
        found = next((thesis for thesis in free if check(thesis)), None)
        if found is not None:
            return PlanItem(row, target=found)

    def score(thesis: ThesisRecord) -> float:
        return max(similarity(thesis.title, row.title), similarity(thesis.title, row.title_en))

    best = max(free, key=score, default=None)
    if best is not None and score(best) >= SIMILAR:
        return PlanItem(row, target=best, similar=best)
    return PlanItem(row)
