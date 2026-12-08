"""選んだ論文ファイルが、どの卒論のものかを調べる（F-A27）。保存はしない。

PDF の名前が # と同じ卒論 → 名前の中の学籍番号 → 論文の中のタイトル、の順に探す。
自動の判定は間違えることがあるので、必ず人が確かめてから登録する。
"""

import re
import unicodedata
from dataclasses import dataclass
from pathlib import PurePath

import pymupdf

# これより短い学籍番号・タイトルは、偶然の一致が起きやすいので使わない
MIN_KEY = 8
TITLE_SEPARATOR = re.compile(r"[：:—―\-－～〜]")
# 名前にこれらの語があるファイルは、発表資料のことが多い。「論文」などもあれば、決めつけない
SLIDE_WORDS = ("発表", "スライド", "SLIDE", "ポスター", "POSTER", "中間報告", "予稿")
THESIS_WORDS = ("論文", "卒論", "THESIS")

NOTE_BY = {"#": "# と PDF 名が一致", "sid": "学籍番号で一致", "title": "論文のタイトルで一致"}
NOTE_NONE = "見つかりませんでした。登録先を選んでください。"
NOTE_UNSURE = "当てはまる卒論が複数あります。登録先を確かめてください。"
NOTE_SLIDES_SKIP = "発表資料のようです（登録しません）"
NOTE_SLIDES_CHECK = "発表資料のような名前です。卒論の本文か確かめてください。"
NOTE_SAME_THESIS = (
    "同じ卒論に複数のファイルが当たりました。どちらかを「登録しない」にしてください。"
)


@dataclass(frozen=True)
class MatchTarget:
    key: str
    csv_no: str
    student_id: str
    title: str
    title_en: str


@dataclass
class FileMatch:
    name: str
    target: str | None = None
    note: str = NOTE_NONE


def match_files(files: list[tuple[str, bytes]], targets: list[MatchTarget]) -> list[FileMatch]:
    matches = [_match_one(name, data, targets) for name, data in files]
    _settle_same_target(matches)
    return matches


def _name(text: str) -> str:
    return unicodedata.normalize("NFKC", text).upper()


def _text(text: str) -> str:
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).lower())


def _match_one(name: str, data: bytes, targets: list[MatchTarget]) -> FileMatch:
    for how, found in (("#", _by_csv_no), ("sid", _by_student_id)):
        keys = found(name, targets)
        if keys:
            return _result(name, how, keys)
    keys = _by_title(data, targets)
    return _result(name, "title", keys) if keys else FileMatch(name)


def _result(name: str, how: str, keys: list[str]) -> FileMatch:
    note = NOTE_BY[how] + (f"　※ {NOTE_UNSURE}" if len(keys) > 1 else "")
    return FileMatch(name, keys[0], note)


def _by_csv_no(name: str, targets: list[MatchTarget]) -> list[str]:
    stem = _name(PurePath(name).stem).strip()
    return [t.key for t in targets if stem and _name(t.csv_no).strip() == stem]


def _student_key(target: MatchTarget) -> str:
    """学籍番号（比べる用）。メールアドレス風に先頭に付いた S は取る。"""
    student_id = _name(target.student_id).strip()
    return student_id[1:] if student_id.startswith("S") else student_id


def _by_student_id(name: str, targets: list[MatchTarget]) -> list[str]:
    """名前に学籍番号が入っている卒論。いちばん長く一致したものだけを返す。"""
    text = _name(name)
    hits = [(t.key, _student_key(t)) for t in targets]
    hits = [(key, sid) for key, sid in hits if len(sid) >= MIN_KEY and sid in text]
    longest = max((len(sid) for _, sid in hits), default=0)
    return [key for key, sid in hits if len(sid) == longest]


def _title_keys(target: MatchTarget) -> list[str]:
    """論文の中から探す文字。タイトル全体、副題より前、英語のタイトル。"""
    main = TITLE_SEPARATOR.split(target.title, maxsplit=1)[0]
    keys = {_text(target.title), _text(main), _text(target.title_en)}
    return [key for key in keys if len(key) >= MIN_KEY]


def _by_title(data: bytes, targets: list[MatchTarget]) -> list[str]:
    text = _text(_head_text(data))
    best_length, best = 0, []
    for target in targets:
        length = max((len(key) for key in _title_keys(target) if key in text), default=0)
        if length > best_length:
            best_length, best = length, [target.key]
        elif length and length == best_length:
            best.append(target.key)
    return best


def _head_text(data: bytes) -> str:
    """最初の 2 ページの文字。開けないファイルは、空（登録のときに、あらためて理由を伝える）。"""
    try:
        with pymupdf.open(stream=data, filetype="pdf") as document:
            pages = [document[i].get_text() for i in range(min(2, document.page_count))]
            return "\n".join(str(page) for page in pages)
    except Exception:
        return ""


def _looks_like_slides(name: str) -> bool:
    text = _name(name)
    return any(w in text for w in SLIDE_WORDS) and not any(w in text for w in THESIS_WORDS)


def _settle_same_target(matches: list[FileMatch]) -> None:
    """同じ卒論に複数のファイルが当たったときの扱い。発表資料らしいほうを外す。"""
    groups: dict[str, list[FileMatch]] = {}
    for match in matches:
        if match.target is not None:
            groups.setdefault(match.target, []).append(match)
    for group in groups.values():
        slides = [match for match in group if _looks_like_slides(match.name)]
        rest = [match for match in group if match not in slides]
        if slides and rest:
            for match in slides:
                match.target, match.note = None, NOTE_SLIDES_SKIP
        elif len(slides) == 1:
            slides[0].note = NOTE_SLIDES_CHECK
        remaining = rest or slides
        if len(remaining) > 1:
            for match in remaining:
                match.note = NOTE_SAME_THESIS
