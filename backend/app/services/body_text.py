"""段落が「本文」かどうかの見分け。図・表のまわりを切り出すとき、どこで止めるかに使う（F-S43a）。

論文ごとの書式に頼らない目印だけを使う：別の図・表の見出し、ページ番号、章や節の見出し、
句点のある長い段落、行の幅いっぱいに文字が詰まった行。表のますや図の中の文字は、どれにも当たらない。
"""

import re
import unicodedata

from app.services.figure_labels import caption_label, normalize

TextBlock = tuple[float, float, float, float, str]

SENTENCE_CHARS = 40  # これより長く、句点のある段落は、本文
LAST_LINE_CHARS = 12  # これより長く、句点で終わる行は、段落の最後の行
WIDE = 0.8  # 行の幅が、本文の幅のこの割合より広く、
DENSE = 0.75  # 文字がこの割合より詰まっていれば、本文の 1 行
LINE_HEIGHT = 1.2  # 行の高さ ÷ 文字の大きさ の見当
_PAGE_NUMBER = re.compile(r"^[\-‐–—\s]*\d{1,4}[\-‐–—\s]*$")
_HEADING = re.compile(r"^(第\s*\d+\s*[章節項]|\d+(\.\d+)+\.?\s|\d+\.\s+\S|付録|参考文献|謝辞)")


def is_body(block: TextBlock, left: float, right: float) -> bool:
    """left と right は、そのページの文字が置かれている範囲（本文の幅）。"""
    text = normalize(block[4]).strip()
    if not text:
        return False
    if caption_label(text) is not None or _PAGE_NUMBER.match(text) or _HEADING.match(text):
        return True
    if len(text) >= SENTENCE_CHARS and "。" in text:
        return True
    if len(text) >= LAST_LINE_CHARS and text.endswith("。"):
        return True
    return _fills_the_line(block, text, right - left)


def _fills_the_line(block: TextBlock, text: str, body_width: float) -> bool:
    width = block[2] - block[0]
    if body_width <= 0 or width < WIDE * body_width:
        return False
    lines = text.count("\n") + 1
    size = (block[3] - block[1]) / lines / LINE_HEIGHT
    # 全角は 1 文字ぶん、半角は半分の幅とみなす。表の行は、ますの間があくので、詰まり方が小さい
    units = sum(1.0 if unicodedata.east_asian_width(c) in "WF" else 0.5 for c in text if c.strip())
    return units * size / lines >= DENSE * width
