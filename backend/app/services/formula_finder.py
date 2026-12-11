"""論文のページから、数式（1 行以上を使って書かれた式）の場所を見つける。

数式用の文字（Word の Cambria Math、TeX の CM など）が大半を占める行を、数式とみなす。
論文の数式には番号が無いことが多いので、出てきた順に「数式1」「数式2」と名前を付ける。
"""

import re
from dataclasses import dataclass
from typing import Any

import pymupdf

from app.services.figure_matching import Box

_MATH_FONT_RE = re.compile(r"math|cmmi|cmsy|cmex|msbm", re.IGNORECASE)
MIN_MATH_CHARS = 3
MATH_SHARE = 0.6  # 行の文字のうち、これ以上が数式用の文字なら、数式の行
JOIN_GAP = 10.0  # これより近い行は、1 つの数式（分数の上下など）にまとめる（pt）
PADDING = 1.0
SIDE_GAP = 12.0  # 式のすぐ横とみなす、横のすき間（pt）
BREAK_CHARS = 8  # これ以上の長さの文が間にあれば、別の数式
# 式らしい記号が 1 つも無いもの（記号だけが並んだ表の見出しなど）は、数式にしない
_OPERATORS = set("=≈≒≤≥<>+−-×·/∑√∫∏±∈")
CONTEXT_CHARS = 40
FORMULA_CHARS = 60


@dataclass(frozen=True)
class Formula:
    box: Box
    before: str  # 直前の文の終わり（どの数式かを AI が見分けるため）
    text: str


@dataclass
class _Group:
    box: Box
    before: str
    text: str


def find_formulas(page: pymupdf.Page) -> list[Formula]:
    groups: list[_Group] = []
    others: list[Box] = []  # 数式ではない行（式の横にある添え字などを、あとで足すため）
    before, broken = "", False
    for line in _lines(page):
        text = "".join(span["text"] for span in line["spans"]).strip()
        box: Box = tuple(line["bbox"])
        if not text:
            continue
        if not _is_formula(line["spans"]):
            # 式の下に、ふつうの文が来たら、その式はそこで終わり
            below = bool(groups) and box[1] >= groups[-1].box[3] - 1
            before, broken = text, broken or (below and len(text) >= BREAK_CHARS)
            others.append(box)
        elif groups and not broken and _near(groups[-1].box, box):
            groups[-1].box = _union(groups[-1].box, box)
            groups[-1].text += " " + text
        else:
            groups.append(_Group(box, before, text))
            broken = False
    return [
        Formula(
            _padded(_with_neighbors(group.box, others)),
            group.before[-CONTEXT_CHARS:],
            group.text[:FORMULA_CHARS],
        )
        for group in groups
        if _OPERATORS & set(group.text)
    ]


def _lines(page: pymupdf.Page) -> list[dict[str, Any]]:
    # 文字だけを取り出す（何も言わないと、ページの中の画像のデータまで取り出して遅い）
    blocks = page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]
    return [line for block in blocks if block["type"] == 0 for line in block["lines"]]


def _with_neighbors(box: Box, others: list[Box]) -> Box:
    """式と同じ高さで、すぐ横にある行（ふつうの文字で書かれた添え字など）を、式に入れる。"""
    grown, rest = box, list(others)
    changed = True
    while changed:
        changed = False
        for other in list(rest):
            middle = (other[1] + other[3]) / 2
            beside = other[0] - grown[2] < SIDE_GAP and grown[0] - other[2] < SIDE_GAP
            if grown[1] <= middle <= grown[3] and beside:
                grown, changed = _union(grown, other), True
                rest.remove(other)
    return grown


def _is_formula(spans: list[dict[str, Any]]) -> bool:
    total = sum(len(span["text"].strip()) for span in spans)
    math = sum(len(span["text"].strip()) for span in spans if _MATH_FONT_RE.search(span["font"]))
    return math >= MIN_MATH_CHARS and math >= MATH_SHARE * total


def _near(first: Box, second: Box) -> bool:
    return second[1] - first[3] < JOIN_GAP and first[1] - second[3] < JOIN_GAP


def _union(first: Box, second: Box) -> Box:
    return (
        min(first[0], second[0]),
        min(first[1], second[1]),
        max(first[2], second[2]),
        max(first[3], second[3]),
    )


def _padded(box: Box) -> Box:
    return (box[0] - PADDING, box[1] - PADDING, box[2] + PADDING, box[3] + PADDING)
