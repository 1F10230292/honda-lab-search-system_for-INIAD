"""ハイブリッド検索。キーワードとベクトルの順位を RRF で 1 つにまとめる。"""

from app.config import RRF_K
from app.schemas.thesis import ThesisRecord
from app.services.scored import ScoredThesis, sort_by_score


def reciprocal_rank_fusion(
    rankings: list[list[ScoredThesis]], k: int = RRF_K
) -> list[ScoredThesis]:
    """点数の大きさは検索器ごとに意味が違うので、順位だけを使ってまとめる。"""
    totals: dict[str, float] = {}
    theses: dict[str, ThesisRecord] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            thesis_id = item.thesis.id
            totals[thesis_id] = totals.get(thesis_id, 0.0) + 1.0 / (k + rank)
            theses[thesis_id] = item.thesis
    return sort_by_score([ScoredThesis(theses[i], score) for i, score in totals.items()])
