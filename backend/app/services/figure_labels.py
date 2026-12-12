"""図・表の名前（「図1」「表2」）の読み取り。全角・半角や英語の書き方をそろえる。"""

import re
import unicodedata

_NUMBER = r"([0-9]+(?:[.\-][0-9]+)?)"
_WORD = r"(図|表|fig\.?|figure|table)"
_CAPTION_RE = re.compile(rf"^\s*{_WORD}\s*{_NUMBER}", re.IGNORECASE)
# 名前のすぐあとが助詞や読点なら、見出しではなく本文（「図8は…」「図4-1、図4-2）」）
_SENTENCE_RE = re.compile(r"^\s*(は|を|に|が|で|と|も|や|の|から|より|および|及び|[、,）)])")
_LABELS_RE = re.compile(rf"{_WORD}\s*{_NUMBER}", re.IGNORECASE)
_KIND = {"図": "図", "fig": "図", "fig.": "図", "figure": "図", "表": "表", "table": "表"}
MAX_CAPTION_CHARS = 120  # これより長い段落は、見出しではなく本文（「図1は…」）とみなす


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text or "")


def caption_label(text: str) -> str | None:
    """段落の先頭が図・表の見出しなら、その名前。違えば None。"""
    normalized = normalize(text)
    if len(normalized) >= MAX_CAPTION_CHARS:
        return None
    found = _CAPTION_RE.match(normalized)
    if found is None or _SENTENCE_RE.match(normalized[found.end() :]):
        return None
    return _KIND[found.group(1).lower()] + found.group(2)


def labels_in(text: str) -> list[str]:
    """文に出てくる図・表の名前すべて（出てきた順、重複なし）。"""
    names: list[str] = []
    for found in _LABELS_RE.finditer(normalize(text)):
        name = _KIND[found.group(1).lower()] + found.group(2)
        if name not in names:
            names.append(name)
    return names


def label_order(name: str) -> tuple[str, list[int]]:
    """「図1, 図2, …, 表1, …」の順に並べるための値。"""
    return name[0], [int(value) for value in re.findall(r"[0-9]+", name)]
