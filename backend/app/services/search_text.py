"""検索に使う文字の取り出し。キーワード検索・索引づくり・索引の鮮度の確認が、同じ項目を見るようにする。"""

import hashlib
import re

from app.schemas.thesis import ThesisRecord


def search_fields(thesis: ThesisRecord) -> list[str]:
    """日本語と英語のタイトル・アブストラクトの両方を対象にする。"""
    return [
        thesis.title,
        thesis.project,
        thesis.abstract,
        thesis.summary,
        thesis.title_en,
        thesis.abstract_en,
    ]


def embedding_text(thesis: ThesisRecord) -> str:
    """卒論 1 件をベクトルにするための文章。空の項目は省く。"""
    return "。".join(part.strip() for part in search_fields(thesis) if part.strip())


def content_hash(theses: list[ThesisRecord]) -> str:
    """索引が古いかの判定用。検索に使う項目だけから計算するので、URL を直しても古くならない。"""
    digest = hashlib.sha256()
    for thesis in theses:
        line = "\x1f".join([thesis.id, *search_fields(thesis)]) + "\n"
        digest.update(line.encode("utf-8"))
    return digest.hexdigest()


def grams(text: str) -> set[str]:
    """英数字は単語、日本語は 2 文字ずつと 1 文字ずつに分ける（単語に分ける辞書を使わないため）。"""
    normalized = re.sub(r"\s+", "", text.lower())
    words = set(re.findall(r"[a-z0-9]{2,}", normalized))
    japanese = re.sub(r"[a-z0-9\W_]", "", normalized)
    pairs = {japanese[i : i + 2] for i in range(len(japanese) - 1)}
    return words | pairs | set(japanese)
