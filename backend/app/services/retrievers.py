"""検索器の切り替え口。研究で比べられるよう、種類を名前で選べるようにしてある（画面では選ばせない）。"""

from enum import StrEnum

from app.repositories.vector_index import VectorIndex, Vectors
from app.schemas.thesis import ThesisRecord
from app.services.hybrid_search import reciprocal_rank_fusion
from app.services.keyword_search import keyword_search
from app.services.scored import ScoredThesis
from app.services.vector_search import vector_search


class RetrieverKind(StrEnum):
    KEYWORD = "keyword"
    VECTOR = "vector"
    HYBRID = "hybrid"


def usable_kind(wanted: RetrieverKind, index: VectorIndex | None) -> RetrieverKind:
    """索引がまだ無いときは、止めずにキーワード検索で答える。"""
    return wanted if index is not None else RetrieverKind.KEYWORD


def retrieve(
    kind: RetrieverKind,
    query: str,
    theses: list[ThesisRecord],
    index: VectorIndex | None = None,
    query_vector: Vectors | None = None,
) -> list[ScoredThesis]:
    """theses には、公開（承認済み）の卒論だけを渡すこと。"""
    if kind is RetrieverKind.KEYWORD or index is None or query_vector is None:
        return keyword_search(query, theses)
    by_vector = vector_search(query_vector, index, theses)
    if kind is RetrieverKind.VECTOR:
        return by_vector
    return reciprocal_rank_fusion([keyword_search(query, theses), by_vector])
