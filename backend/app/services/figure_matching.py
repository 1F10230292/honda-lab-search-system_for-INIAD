"""図・表の見出しと画像を、論文全体で 1 対 1 に対応づける（F-S43）。

見出しごとに「いちばん近い画像」を選ぶと、見出しが上・画像が次のページ、という並びが続く論文で、
1 つずつずれる。そこで、遠さの合計がいちばん小さくなる組み合わせを、全体で選ぶ。
"""

from math import inf

# (ページ, x0, y0, x1, y1)。ページは 0 から。場所はページの上での位置（pt）
Placed = tuple[int, float, float, float, float]
Box = tuple[float, float, float, float]

MAX_GAP = 320.0  # 見出しと画像が、これより離れていたら対応しない
PAGE_BREAK = 30.0  # ページをまたぐときに、遠さに足す値
NO_IMAGE = 500.0  # 画像の相手がいない見出しの罰点
OVERLAP = 14.0  # 画像の余白が、見出しに少しかぶっていても、対応させる
NO_CAPTION = 250.0  # 見出しの相手がいない画像の罰点
IMPOSSIBLE = 1e6


def group_rows(images: list[Box]) -> list[Box]:
    """横に並んだ画像（上下の位置がほぼ同じもの）を、1 つのまとまりにする。上から順に返す。"""
    rows: list[Box] = []
    for box in sorted(images, key=lambda item: (item[1], item[0])):
        for index, row in enumerate(rows):
            overlap = min(row[3], box[3]) - max(row[1], box[1])
            if overlap > 0.6 * min(row[3] - row[1], box[3] - box[1]):
                rows[index] = (
                    min(row[0], box[0]),
                    min(row[1], box[1]),
                    max(row[2], box[2]),
                    max(row[3], box[3]),
                )
                break
        else:
            rows.append(box)
    return sorted(rows, key=lambda row: row[1])


def gap(caption: Placed, row: Placed, heights: list[float]) -> float | None:
    """見出しと画像の遠さ。対応しえない組み合わせは None。"""
    cap_page, _, cap_top, _, cap_bottom = caption
    row_page, _, row_top, _, row_bottom = row
    distance: float | None = None
    if cap_page == row_page:
        if row_bottom <= cap_top + OVERLAP:
            distance = max(0.0, cap_top - row_bottom)
        elif row_top >= cap_bottom - OVERLAP:
            distance = max(0.0, row_top - cap_bottom)
    elif row_page == cap_page + 1:  # 見出しの次のページに画像がある
        distance = (heights[cap_page] - cap_bottom) + row_top + PAGE_BREAK
    elif row_page == cap_page - 1:  # 見出しの前のページに画像がある
        distance = (heights[row_page] - row_bottom) + cap_top + PAGE_BREAK
    return distance if distance is not None and distance <= MAX_GAP else None


def match(captions: list[Placed], rows: list[Placed], heights: list[float]) -> dict[int, int]:
    """{見出しの番号: 画像のまとまりの番号}。相手のいないものは入らない。"""
    if not captions or not rows:
        return {}
    costs = [[gap(caption, row, heights) for row in rows] for caption in captions]
    count, size = len(captions), len(captions) + len(rows)
    # 相手のいない見出し・画像のぶんの席を足して、正方形にする
    matrix = [[0.0] * size for _ in range(size)]
    for i in range(size):
        for j in range(size):
            if i < count and j < len(rows):
                cost = costs[i][j]
                matrix[i][j] = IMPOSSIBLE if cost is None else cost
            elif i < count:
                matrix[i][j] = NO_IMAGE
            elif j < len(rows):
                matrix[i][j] = NO_CAPTION
    picked = assign(matrix)
    return {
        i: picked[i]
        for i in range(count)
        if picked[i] < len(rows) and costs[i][picked[i]] is not None
    }


def assign(cost: list[list[float]]) -> list[int]:
    """合計がいちばん小さくなる割り当て（ハンガリアン法）。行ごとに、選んだ列の番号を返す。"""
    size = len(cost)
    row_shift, col_shift = [0.0] * (size + 1), [0.0] * (size + 1)
    owner, came_from = [0] * (size + 1), [0] * (size + 1)
    for row in range(1, size + 1):
        owner[0], column = row, 0
        slack, used = [inf] * (size + 1), [False] * (size + 1)
        while owner[column] != 0:
            used[column] = True
            current, delta, following = owner[column], inf, 0
            for j in range(1, size + 1):
                if used[j]:
                    continue
                reduced = cost[current - 1][j - 1] - row_shift[current] - col_shift[j]
                if reduced < slack[j]:
                    slack[j], came_from[j] = reduced, column
                if slack[j] < delta:
                    delta, following = slack[j], j
            for j in range(size + 1):
                if used[j]:
                    row_shift[owner[j]] += delta
                    col_shift[j] -= delta
                else:
                    slack[j] -= delta
            column = following
        while column != 0:
            owner[column] = owner[came_from[column]]
            column = came_from[column]
    result = [0] * size
    for j in range(1, size + 1):
        result[owner[j] - 1] = j - 1
    return result
