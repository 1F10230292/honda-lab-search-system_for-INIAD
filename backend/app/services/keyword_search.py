"""キーワード検索（文字バイグラムの一致）。AI を使わないので、キーなしでも動く。"""

from app.schemas.thesis import ThesisRecord
from app.services.scored import ScoredThesis, sort_by_score
from app.services.search_text import grams, search_fields

PAIR_WEIGHT = 2.0
SINGLE_WEIGHT = 0.2
MINIMUM_SCORE = 2.0
# 先頭の半分に満たない点のものは落とす（「予測」など一部の語だけが合った弱い一致を除くため）
RELATIVE_CUTOFF = 0.5


def keyword_search(query: str, theses: list[ThesisRecord]) -> list[ScoredThesis]:
    query_grams = grams(query)
    if not query_grams:
        return []
    scored = [
        ScoredThesis(thesis, score)
        for thesis in theses
        if (score := _score(query_grams, thesis)) >= MINIMUM_SCORE
    ]
    ranked = sort_by_score(scored)
    if not ranked:
        return []
    floor = ranked[0].score * RELATIVE_CUTOFF
    return [item for item in ranked if item.score >= floor]


def _score(query_grams: set[str], thesis: ThesisRecord) -> float:
    matched = query_grams & grams(" ".join(search_fields(thesis)))
    return sum(PAIR_WEIGHT if len(gram) > 1 else SINGLE_WEIGHT for gram in matched)
