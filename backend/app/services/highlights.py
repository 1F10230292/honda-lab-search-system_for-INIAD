"""回答の中の印から、論文の上に引くマーカー（どのページの、どこか）を作る。"""

import re

from app.schemas.paper_chat import Highlight, Mark
from app.services.figure_labels import normalize
from app.services.figure_matching import Box
from app.services.paper_content import Figure, PaperContent
from app.services.quote_locator import Found

# 根拠の文を示す印（[[p.5:本文から写した文]]）
QUOTE_RE = re.compile(r"\[\[\s*[pｐ]\.?\s*([0-9０-９]+)\s*[:：]\s*(.+?)\s*\]\]", re.DOTALL)
ANY_MARK_RE = re.compile(r"\[\[.*?\]\]", re.DOTALL)
MAX_QUOTES = 8
MAX_QUOTE_CHARS = 120


def quotes_in(text: str) -> list[tuple[int, str]]:
    """(ページ（0 から）, 写した文) の並び。多すぎるぶんは捨てる。"""
    found = QUOTE_RE.findall(text)[:MAX_QUOTES]
    return [(int(normalize(page)) - 1, quote[:MAX_QUOTE_CHARS]) for page, quote in found]


def strip_quotes(text: str, located: list[Found | None]) -> str:
    """根拠の文の印を、(p.5) の形に置きかえる（写した文は、画面には出さない）。

    ページは、実際に見つかったページにする。見つからなかったものは、AI が言ったページのまま。
    """
    places = iter(located)

    def page_note(found: re.Match[str]) -> str:
        hit = next(places, None)
        page = hit[0] + 1 if hit is not None else int(normalize(found.group(1)))
        return f"(p.{page})"

    return QUOTE_RE.sub(page_note, text)


def build_highlights(
    text: str, marks: dict[str, Mark], located: list[Found | None], content: PaperContent
) -> list[Highlight]:
    """回答に出てくる順に並べる。located は、quotes_in の並びに対応する。"""
    highlights: list[Highlight] = []
    quotes = iter(located[:MAX_QUOTES])
    for found in ANY_MARK_RE.finditer(text):
        made: Highlight | None = None
        if QUOTE_RE.fullmatch(found.group(0)):
            hit = next(quotes, None)
            if hit is not None:
                made = Highlight(
                    kind="quote", label=f"p.{hit[0] + 1}", page=hit[0] + 1, boxes=hit[1]
                )
        elif (mark := marks.get(found.group(0))) is not None:
            made = _from_mark(found.group(0), mark, content)
        if made is not None and made not in highlights:
            highlights.append(made)
    return highlights


def _from_mark(raw: str, mark: Mark, content: PaperContent) -> Highlight:
    label = normalize(raw.strip("[] \n")).replace(" ", "")
    if mark.kind == "page":
        return Highlight(kind="page", label=label, page=mark.number, boxes=[])
    figure = content.figures[mark.number]
    page, boxes = _figure_boxes(figure)
    size = content.sizes[page]
    return Highlight(
        kind="figure", label=label, page=page + 1, boxes=[_as_fraction(box, size) for box in boxes]
    )


def _figure_boxes(figure: Figure) -> tuple[int, list[Box]]:
    """図・表のあるページと、囲む場所。画像の場所が分からないときは、見出しを囲む。"""
    if figure.box is None or figure.box == figure.cap_box:  # 数式は、場所が 1 つだけ
        return figure.cap_page, [figure.cap_box]
    if figure.cap_page == figure.page:
        return figure.page, [figure.box, figure.cap_box]
    return figure.page, [figure.box]


def _as_fraction(box: Box, size: tuple[float, float]) -> Box:
    width, height = max(size[0], 1), max(size[1], 1)
    return (box[0] / width, box[1] / height, box[2] / width, box[3] / height)
