"""卒論カードを作る。AI が返した番号は、検索で実際に出たものだけを使う。"""

from collections.abc import Callable

from app.schemas.ask import ThesisCard
from app.schemas.thesis import PublicThesis

PaperLookup = Callable[[PublicThesis], bool]


def no_papers(_: PublicThesis) -> bool:
    return False


def cards_from_ids(
    thesis_ids: list[str], seen: dict[str, PublicThesis], has_paper: PaperLookup
) -> list[ThesisCard]:
    cards: dict[str, ThesisCard] = {}
    for thesis_id in thesis_ids:
        thesis = seen.get(thesis_id)
        # 道具が返していない番号（AI の作り話）と、同じ卒論の 2 回目は捨てる
        if thesis is None or thesis.id in cards:
            continue
        cards[thesis.id] = _card(thesis, has_paper)
    return list(cards.values())


def cards_without_ai(theses: list[PublicThesis], has_paper: PaperLookup) -> list[ThesisCard]:
    """キーなしのとき。検索で出たものを、そのままカードにする（F-S56）。"""
    return [_card(thesis, has_paper) for thesis in theses]


def _card(thesis: PublicThesis, has_paper: PaperLookup) -> ThesisCard:
    # 確認が必要な卒論は、論文があっても「ある」と伝えない（読むボタンを出さないため）
    paper = False if thesis.restricted else has_paper(thesis)
    return ThesisCard(thesis=thesis, has_paper=paper)
