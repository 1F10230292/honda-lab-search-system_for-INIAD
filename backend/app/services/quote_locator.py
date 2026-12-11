"""AI が根拠として写した文が、論文のどこにあるかを探す（別プロセスで動かす）。

PDF の文字は、行の終わりで切れている。空白と改行を取り除いた文字の並びで探し、
見つかった文字の場所を、行ごとにまとめて返す。
"""

import unicodedata

import pymupdf

from app.services.figure_matching import Box

MIN_QUOTE_CHARS = 6
HEAD_CHARS = 14  # 全体が見つからないときは、先頭のこの文字数だけで探す
Found = tuple[int, list[Box]]  # (ページ（0 から）, ページに対する割合の四角)
_Char = tuple[str, Box, tuple[int, int]]  # (文字, 場所, どの行か)
_PageText = tuple[str, list[_Char]]  # (つなげた文字, 1 文字ずつの場所)。探すたびに作り直さない


def squash(text: str) -> str:
    """空白を取り、全角・半角や大文字・小文字の違いをならす。"""
    return "".join(unicodedata.normalize("NFKC", text).lower().split())


def locate_quotes(path: str, wanted: list[tuple[int, str]]) -> list[Found | None]:
    """wanted は (AI が言ったページ（0 から）, 写した文)。見つからなければ None。"""
    with pymupdf.open(path) as document:
        pages: dict[int, _PageText] = {}

        def chars_of(index: int) -> _PageText:
            if index not in pages:
                chars = _page_chars(document[index])
                pages[index] = ("".join(char[0] for char in chars), chars)
            return pages[index]

        results: list[Found | None] = []
        for said, quote in wanted:
            # AI がページを 1 つ間違えることがあるので、言われたページの次に、ほかのページも探す
            order = [said, *(n for n in range(len(document)) if n != said)]
            order = [n for n in order if 0 <= n < len(document)]
            needle = squash(quote)
            # 先に、全部の文字が合う場所を全ページで探す。無ければ、先頭だけが合う場所で我慢する
            hit = None
            for head_only in (False, True):
                for index in order:
                    boxes = _find(chars_of(index), needle, head_only)
                    if boxes:
                        rect = document[index].rect
                        hit = (index, [_as_fraction(box, rect) for box in boxes])
                        break
                if hit is not None:
                    break
            results.append(hit)
        return results


def _page_chars(page: pymupdf.Page) -> list[_Char]:
    chars: list[_Char] = []
    # 文字だけを取り出す（何も言わないと、ページの中の画像のデータまで取り出して遅い）
    blocks = page.get_text("rawdict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]
    for block_no, block in enumerate(blocks):
        for line_no, line in enumerate(block.get("lines", [])):
            for span in line["spans"]:
                for char in span["chars"]:
                    for piece in squash(char["c"]):
                        chars.append((piece, tuple(char["bbox"]), (block_no, line_no)))
    return chars


def _find(page: _PageText, needle: str, head_only: bool) -> list[Box]:
    if len(needle) < MIN_QUOTE_CHARS or (head_only and len(needle) <= HEAD_CHARS):
        return []
    text, chars = page
    at = text.find(needle[:HEAD_CHARS] if head_only else needle)
    if at < 0:
        return []
    lines: dict[tuple[int, int], Box] = {}
    for _, box, line in chars[at : at + len(needle)]:
        old = lines.get(line, box)
        lines[line] = (
            min(old[0], box[0]),
            min(old[1], box[1]),
            max(old[2], box[2]),
            max(old[3], box[3]),
        )
    return list(lines.values())


def _as_fraction(box: Box, rect: pymupdf.Rect) -> Box:
    width, height = max(rect.width, 1), max(rect.height, 1)
    return (
        (box[0] - rect.x0) / width,
        (box[1] - rect.y0) / height,
        (box[2] - rect.x0) / width,
        (box[3] - rect.y0) / height,
    )
