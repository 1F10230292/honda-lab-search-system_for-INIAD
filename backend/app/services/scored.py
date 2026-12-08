"""検索結果 1 件（卒論と点数）。どの検索器も、この形の並びを返す。"""

from dataclasses import dataclass

from app.schemas.thesis import ThesisRecord


@dataclass(frozen=True)
class ScoredThesis:
    thesis: ThesisRecord
    score: float


def sort_by_score(items: list[ScoredThesis]) -> list[ScoredThesis]:
    """点数の高い順。同点は番号順にして、結果が毎回同じ並びになるようにする。"""
    return sorted(items, key=lambda item: (-item.score, item.thesis.id))
