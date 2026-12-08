"""発表会サイトの CSV から、必要な列だけを取り出す（F-A22）。氏名などの列は、読んだときに捨てる。"""

import csv
import io
import re

from pydantic import BaseModel

# CSV の列名 → 取り込む項目。ここに無い列は使わない
COLUMNS = {
    "title-j": "title",
    "title-e": "title_en",
    "abstract-j": "abstract",
    "abstract-e": "abstract_en",
    "url": "folder_url",
    "sid": "student_id",
    "#": "csv_no",
}
MAX_ROWS = 2000


class CsvError(Exception):
    """利用者に、そのまま見せてよい文を持つ失敗。"""


class CsvRow(BaseModel, frozen=True):
    title: str
    title_en: str
    abstract: str
    abstract_en: str
    folder_url: str
    student_id: str
    csv_no: str


class CsvContent(BaseModel):
    rows: list[CsvRow]
    used: list[str]
    ignored_count: int


def read_csv(data: bytes) -> CsvContent:
    reader = csv.DictReader(io.StringIO(_decode(data)))
    header = [name for name in (reader.fieldnames or []) if name is not None]
    by_name = {name.strip().lower(): name for name in header}
    used = {source: by_name[source] for source in COLUMNS if source in by_name}
    if "title-j" not in used and "title-e" not in used:
        raise CsvError("タイトルの列（title-j または title-e）が見つかりません。")
    rows = []
    for raw in reader:
        row = _row({COLUMNS[source]: raw.get(name) or "" for source, name in used.items()})
        if row.title:
            rows.append(row)
    if not rows:
        raise CsvError("卒論の行が 1 件もありません。CSV の中身を確かめてください。")
    if len(rows) > MAX_ROWS:
        raise CsvError(f"行が多すぎます（{MAX_ROWS} 行まで）。")
    return CsvContent(rows=rows, used=list(used.values()), ignored_count=len(header) - len(used))


def _decode(data: bytes) -> str:
    """UTF-8（BOM 付きも）か Shift_JIS として読む。"""
    for encoding in ("utf-8-sig", "cp932"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _row(values: dict[str, str]) -> CsvRow:
    title_en = _line(values.get("title_en", ""))
    abstract = _paragraph(values.get("abstract", ""))
    abstract_en = _paragraph(values.get("abstract_en", ""))
    return CsvRow(
        title=_line(values.get("title", "")) or title_en,
        title_en=title_en,
        abstract=abstract or abstract_en,
        abstract_en=abstract_en if abstract else "",
        folder_url=_line(values.get("folder_url", "")),
        student_id=_line(values.get("student_id", "")).upper(),
        csv_no=_line(values.get("csv_no", "")),
    )


def _line(text: str) -> str:
    """前後の空白（全角も）を取り、続いた空白を 1 つにする。"""
    return re.sub(r"[\s　]+", " ", text).strip()


def _paragraph(text: str) -> str:
    """文の途中の改行をつなぐ（PDF から貼った文）。英単語の間は空白にし、日本語の間は詰める。"""
    text = re.sub(r"[ \t　]*\n[ \t　]*", "\n", text.replace("\r", "")).strip()
    joined = re.sub(r"(?<=[\x00-\x7f])\n(?=[\x00-\x7f])", " ", text).replace("\n", "")
    return re.sub(r" {2,}", " ", joined).strip()
