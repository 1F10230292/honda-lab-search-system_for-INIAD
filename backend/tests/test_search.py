import numpy as np

from app.repositories.vector_index import IndexMeta, VectorIndex
from app.services.hybrid_search import reciprocal_rank_fusion
from app.services.keyword_search import keyword_search
from app.services.retrievers import RetrieverKind, retrieve
from app.services.scored import ScoredThesis
from app.services.vector_search import vector_search
from tests.factories import make_record

FARM = make_record("T001")
CHAT = make_record(
    "T002",
    title="対話システムによる学習支援",
    abstract="チャットボットで質問に答える。",
    summary="質問に答えるチャットボット。",
    project="教育",
)
THESES = [FARM, CHAT]


def make_index() -> VectorIndex:
    vectors = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
    meta = IndexMeta(ids=["T001", "T002"], model="m", content_hash="h", created_at="")
    return VectorIndex(vectors, meta)


def test_keyword_search_finds_japanese_without_word_splitting():
    assert [item.thesis.id for item in keyword_search("病害の検出", THESES)] == ["T001"]


def test_keyword_search_returns_nothing_for_unrelated_or_empty_query():
    assert keyword_search("量子暗号", THESES) == []
    assert keyword_search("", THESES) == []


def test_vector_search_orders_by_cosine_similarity():
    query = np.array([0.1, 0.9], dtype=np.float32)
    assert [item.thesis.id for item in vector_search(query, make_index(), THESES)] == [
        "T002",
        "T001",
    ]


def test_rrf_prefers_thesis_ranked_high_in_both():
    first = [ScoredThesis(FARM, 9.0), ScoredThesis(CHAT, 1.0)]
    second = [ScoredThesis(FARM, 0.8), ScoredThesis(CHAT, 0.7)]
    merged = reciprocal_rank_fusion([first, second])
    assert merged[0].thesis.id == "T001"
    assert merged[0].score == 2 / 61


def test_retrieve_falls_back_to_keyword_without_index():
    result = retrieve(RetrieverKind.HYBRID, "チャットボット", THESES)
    assert [item.thesis.id for item in result] == ["T002"]


def test_hybrid_uses_both_rankings():
    query = np.array([0.0, 1.0], dtype=np.float32)
    result = retrieve(RetrieverKind.HYBRID, "病害", THESES, make_index(), query)
    assert {item.thesis.id for item in result} == {"T001", "T002"}
