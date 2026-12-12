"""図・表の場所の候補を、写真のような画像のほかからも集める（F-S43a）。

線で描いた表やグラフは、画像としては PDF に入っていない。線のまとまりを場所の候補に足す。
それでも見つからないもの（線の無い表など）は、見出しのまわりの、本文でない部分を切り出す。
"""

import pymupdf

from app.services.figure_matching import Box, Placed

MIN_WIDTH, MIN_HEIGHT = 40.0, 20.0
MAX_GUESS_HEIGHT = 340.0  # 見出しから、これより遠くまでは広げない
MIN_GUESS_HEIGHT = 24.0
PROSE_CHARS = 40  # これより長く、句点のある段落は、本文とみなす
SIDE_BY_SIDE = 0.5  # 見出しどうしが、縦にこれだけ重なっていたら、横に並んでいるとみなす
TextBlock = tuple[float, float, float, float, str]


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


def guess_box(
    is_table: bool, caption: Box, blocks: list[TextBlock], page: tuple[float, float]
) -> Box | None:
    """見出しのとなり（表は下、図は上）の、本文でない部分。見つからなければ None。"""
    left = min([caption[0]] + [block[0] for block in blocks])
    right = max([caption[2]] + [block[2] for block in blocks])
    if is_table:
        limit = min(page[1], caption[3] + MAX_GUESS_HEIGHT)
        below = sorted((b for b in blocks if b[1] >= caption[3] - 2), key=lambda b: b[1])
        end = next((b[1] for b in below if _is_prose(b)), limit)
        bottom = max((b[3] for b in below if b[3] <= min(end, limit)), default=caption[3])
        box = (left, caption[3], right, bottom)
    else:
        limit = max(0.0, caption[1] - MAX_GUESS_HEIGHT)
        above = sorted((b for b in blocks if b[3] <= caption[1] + 2), key=lambda b: -b[3])
        top = next((b[3] for b in above if _is_prose(b)), limit)
        box = (left, max(top, limit), right, caption[1])
    return box if box[3] - box[1] >= MIN_GUESS_HEIGHT else None


def _is_prose(block: TextBlock) -> bool:
    text = block[4].strip()
    return len(text) >= PROSE_CHARS and "。" in text
