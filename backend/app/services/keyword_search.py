"""キーワード検索（文字バイグラムの一致）。AI を使わないので、キーなしでも動く。"""

from app.schemas.thesis import ThesisRecord
from app.services.scored import ScoredThesis, sort_by_score
from app.services.search_text import grams, search_fields

PAIR_WEIGHT = 2.0
SINGLE_WEIGHT = 0.2
MINIMUM_SCORE = 2.0
# 先頭の半分に満たない点のものは落とす（「予測」など一部の語だけが合った弱い一致を除くため）
RELATIVE_CUTOFF = 0.5
# 卒論ごとの文字の組 {番号: (文章の目印, 文字の組)}。質問のたびに作り直さない
_GRAMS: dict[str, tuple[int, frozenset[str]]] = {}
MAX_REMEMBERED = 5000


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
    matched = query_grams & _thesis_grams(thesis)
    return sum(PAIR_WEIGHT if len(gram) > 1 else SINGLE_WEIGHT for gram in matched)


def _thesis_grams(thesis: ThesisRecord) -> frozenset[str]:
    """卒論の文字の組。文章が変わっていなければ、前に作ったものを使う。"""
    text = " ".join(search_fields(thesis))
    mark = hash(text)
    remembered = _GRAMS.get(thesis.id)
    if remembered is not None and remembered[0] == mark:
        return remembered[1]
    if len(_GRAMS) >= MAX_REMEMBERED:
        _GRAMS.clear()
    made = frozenset(grams(text))
    _GRAMS[thesis.id] = (mark, made)
    return made
