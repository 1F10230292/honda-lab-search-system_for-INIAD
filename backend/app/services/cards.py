"""卒論カードを作る。AI が返した番号は、検索で実際に出たものだけを使う。"""

from collections.abc import Callable

from app.schemas.answer import Pick
from app.schemas.ask import ThesisCard
from app.schemas.thesis import PublicThesis

MAX_HEADLINE_CHARS = 60
MAX_TAGS = 3
MAX_TAG_CHARS = 16

PaperLookup = Callable[[PublicThesis], bool]


def no_papers(_: PublicThesis) -> bool:
    return False


def cards_from_picks(
    picks: list[Pick], seen: dict[str, PublicThesis], has_paper: PaperLookup
) -> list[ThesisCard]:
    cards: dict[str, ThesisCard] = {}
    for pick in picks:
        thesis = seen.get(pick.thesis_id)
        # 道具が返していない番号（AI の作り話）と、同じ卒論の 2 回目は捨てる
        if thesis is None or thesis.id in cards:
            continue
        headline = pick.headline.strip()[:MAX_HEADLINE_CHARS] or fallback_headline(thesis)
        tags = [tag.strip()[:MAX_TAG_CHARS] for tag in pick.tags if tag.strip()][:MAX_TAGS]
        cards[thesis.id] = _card(thesis, headline, tags, has_paper)
    return list(cards.values())


def cards_without_ai(theses: list[PublicThesis], has_paper: PaperLookup) -> list[ThesisCard]:
    """キーなしのとき。見出しは要点で代える（F-S56）。"""
    return [_card(thesis, fallback_headline(thesis), [], has_paper) for thesis in theses]


def fallback_headline(thesis: PublicThesis) -> str:
    return thesis.summary or thesis.title


def _card(
    thesis: PublicThesis, headline: str, tags: list[str], has_paper: PaperLookup
) -> ThesisCard:
    # 確認が必要な卒論は、論文があっても「ある」と伝えない（読むボタンを出さないため）
    paper = False if thesis.restricted else has_paper(thesis)
    return ThesisCard(thesis=thesis, headline=headline, tags=tags, has_paper=paper)
