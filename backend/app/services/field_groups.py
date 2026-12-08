"""LLM が返した分野分けの確認。合わないときは、分野ボタンを出さない側に倒す。"""

from app.schemas.answer import Grouping

MIN_FIELDS = 2
MAX_FIELDS = 4
MAX_NAME_CHARS = 20


def clean_grouping(grouping: Grouping, expected_ids: list[str]) -> dict[str, list[str]] | None:
    """分野名から卒論の番号への対応を返す。過不足・重なり・知らない番号があれば None。"""
    fields: dict[str, list[str]] = {}
    for group in grouping.fields:
        name = group.name.strip()[:MAX_NAME_CHARS]
        if not name or name in fields or not group.thesis_ids:
            return None
        fields[name] = group.thesis_ids
    if not MIN_FIELDS <= len(fields) <= MAX_FIELDS:
        return None
    assigned = [thesis_id for ids in fields.values() for thesis_id in ids]
    if sorted(assigned) != sorted(expected_ids):
        return None
    return fields
