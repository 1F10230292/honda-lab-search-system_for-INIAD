"""図・表の場所の候補を、写真のような画像のほかからも集める（F-S43a）。

線で描いた表やグラフは、画像としては PDF に入っていない。線のまとまりを場所の候補に足す。
それでも見つからないもの（線の無い表など）は、見出しのまわりの、本文でない部分を切り出す。
"""

import re

import pymupdf

from app.services.body_text import TextBlock, is_body
from app.services.figure_matching import Box, Placed

MIN_WIDTH, MIN_HEIGHT = 40.0, 20.0
MAX_GUESS_HEIGHT = 340.0  # 見出しから、これより遠くまでは広げない
MIN_GUESS_HEIGHT = 24.0
BIG_WIDTH, BIG_HEIGHT = 0.9, 0.8
_PAGE_EDGE = re.compile(r"^[\-‐–—\s]*\d{1,4}[\-‐–—\s]*$")
SIDE_BY_SIDE = 0.5  # 見出しどうしが、縦にこれだけ重なっていたら、横に並んでいるとみなす


def drawing_boxes(page: pymupdf.Page) -> list[Box]:
    """線で描いたもの（表の罫線、グラフ）のまとまり。細い線 1 本だけのものは入れない。"""
    try:
        clusters = page.cluster_drawings()
    except Exception:  # noqa: BLE001  線を読めないページがあっても、論文全体は読めるようにする
        return []
    return [
        (rect.x0, rect.y0, rect.x1, rect.y1)
        for rect in clusters
        if rect.width > MIN_WIDTH and rect.height > MIN_HEIGHT
    ]


def merge_overlapping(boxes: list[Box]) -> list[Box]:
    """重なっているものを 1 つにする（枠の線と、その中の画像を、別々の候補にしないため）。"""
    merged: list[Box] = []
    for box in sorted(boxes, key=lambda item: (item[1], item[0])):
        for index, other in enumerate(merged):
            if _overlap(box, other):
                merged[index] = _union(box, other)
                break
        else:
            merged.append(box)
    return merged


def _overlap(a: Box, b: Box) -> bool:
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def _union(a: Box, b: Box) -> Box:
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def shared_row(caption: Placed, matched: list[tuple[Placed, Placed]]) -> Placed | None:
    """横に並んだ図は、見出しが別々でも、画像は 1 つのまとまりになっている。同じまとまりを使う。"""
    height = caption[4] - caption[2]
    for other, row in matched:
        overlap = min(caption[4], other[4]) - max(caption[2], other[2])
        if other[0] == caption[0] and overlap > SIDE_BY_SIDE * min(height, other[4] - other[2]):
            return row
    return None


def too_big(box: Box, page: tuple[float, float]) -> bool:
    """ページのほとんどを占めるもの（スキャンした紙面、ページの枠）は、図・表の候補にしない。"""
    return box[2] - box[0] >= BIG_WIDTH * page[0] and box[3] - box[1] >= BIG_HEIGHT * page[1]


def body_between(caption: Box, row: Box, blocks: list[TextBlock]) -> bool:
    """見出しと図・表のあいだに本文が挟まっているか。挟まっていたら、その組み合わせは使わない。"""
    top, bottom = (row[3], caption[1]) if row[3] <= caption[1] else (caption[3], row[1])
    left, right = _text_range(caption, blocks)
    return any(
        block[1] >= top - 1 and block[3] <= bottom + 1 and is_body(block, left, right)
        for block in blocks
    )


def guess_box(
    is_table: bool, caption: Box, blocks: list[TextBlock], page: tuple[float, float]
) -> Box | None:
    """見出しのとなり（表は下、図は上）の、本文でない部分。見つからなければ None。

    見出しから順に見ていき、本文（body_text.is_body）に当たったところで止める。
    """
    left, right = _text_range(caption, blocks)
    if is_table:
        limit = min(page[1], caption[3] + MAX_GUESS_HEIGHT)
        below = sorted((b for b in blocks if b[1] >= caption[3] - 2), key=lambda b: b[1])
        end = next((b[1] for b in below if is_body(b, left, right)), limit)
        bottom = max((b[3] for b in below if b[3] <= min(end, limit) + 1), default=caption[3])
        box = (left, caption[3], right, bottom)
    else:
        limit = max(0.0, caption[1] - MAX_GUESS_HEIGHT)
        above = sorted((b for b in blocks if b[3] <= caption[1] + 2), key=lambda b: -b[3])
        top = next((b[3] for b in above if is_body(b, left, right)), limit)
        box = (left, max(top, limit), right, caption[1])
    return box if box[3] - box[1] >= MIN_GUESS_HEIGHT else None


def guess_on_next_page(
    is_table: bool, blocks: list[TextBlock], page: tuple[float, float]
) -> Box | None:
    """見出しがページの端にあり、中身がとなりのページにあるとき（表は次のページの先頭、図は前のページの末尾）。"""
    edge = 0.0 if is_table else page[1]
    kept = [b for b in blocks if not _PAGE_EDGE.match(b[4].strip())]  # ページ番号は飛ばす
    if not kept:
        return None
    left = min(block[0] for block in kept)
    return guess_box(is_table, (left, edge, left, edge), kept, page)


def edge_row(is_table: bool, rows: list[Placed], blocks: list[TextBlock]) -> Placed | None:
    """となりのページの端にある図・表（表は先頭、図は末尾）。端とのあいだに本文があれば、使わない。"""
    if not rows:
        return None
    row = min(rows, key=lambda r: r[2]) if is_table else max(rows, key=lambda r: r[4])
    left, right = _text_range(row[1:], blocks)
    outside = [b for b in blocks if (b[3] <= row[2] if is_table else b[1] >= row[4])]
    return None if any(is_body(b, left, right) for b in outside) else row


def _text_range(caption: Box, blocks: list[TextBlock]) -> tuple[float, float]:
    left = min([caption[0]] + [block[0] for block in blocks])
    right = max([caption[2]] + [block[2] for block in blocks])
    return left, right
