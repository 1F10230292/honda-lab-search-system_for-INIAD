"""CSV を作る小さな関数。書き出す CSV は、すべてここを通す。"""

import csv
import io
from collections.abc import Mapping, Sequence


def safe_cell(value: object) -> str:
    """表計算ソフトが式として実行しないよう、式に見える値の先頭に ' を付ける。"""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "1" if value else "0"
    text = str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@")) and not _is_number(text) else text


def _is_number(text: str) -> bool:
    try:
        float(text)
    except ValueError:
        return False
    return True


def to_csv(fields: Sequence[str], rows: Sequence[Mapping[str, object]]) -> str:
    """先頭に、Excel が文字化けしないための目印（BOM）を付ける。"""
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(fields)
    for row in rows:
        writer.writerow([safe_cell(row.get(name)) for name in fields])
    return "﻿" + output.getvalue()
