"""ベクトル検索（コサイン類似度の総当たり）。質問のベクトルは、呼ぶ側が作って渡す。"""

from app.repositories.vector_index import VectorIndex, Vectors
from app.schemas.thesis import ThesisRecord
from app.services.scored import ScoredThesis, sort_by_score


def vector_search(
    query_vector: Vectors, index: VectorIndex, theses: list[ThesisRecord]
) -> list[ScoredThesis]:
    # 索引のベクトルも質問のベクトルも長さ 1 にそろえてあるので、内積がそのままコサイン類似度になる
    similarities = index.vectors @ query_vector
    scored = [
        ScoredThesis(thesis, float(similarities[position]))
        for thesis in theses
        if (position := index.position(thesis.id)) is not None
    ]
    return sort_by_score(scored)
