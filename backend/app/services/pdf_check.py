"""PDF として本当に開けるかの確認。名前の末尾ではなく、中身で判断する。"""

import pymupdf

from app.config import MAX_PDF_BYTES


class PaperError(Exception):
    """利用者に、そのまま見せてよい文を持つ失敗。"""


def check_pdf(data: bytes) -> int:
    """問題が無ければページ数を返す。だめなら、理由を付けて断る。"""
    if len(data) > MAX_PDF_BYTES:
        raise PaperError("ファイルが大きすぎます（100 MB まで）。")
    if not data.startswith(b"%PDF-"):
        raise PaperError("PDF ではないようです。PDF のファイルを選んでください。")
    try:
        with pymupdf.open(stream=data, filetype="pdf") as document:
            locked = bool(document.needs_pass)
            pages = 0 if locked else document.page_count
    except Exception as error:
        raise PaperError(
            "PDF として開けませんでした。ファイルが壊れていないか確かめてください。"
        ) from error
    if locked:
        raise PaperError("パスワードのかかった PDF は登録できません。パスワードを外してください。")
    if pages < 1:
        raise PaperError("ページが 1 つも無い PDF です。")
    return pages
