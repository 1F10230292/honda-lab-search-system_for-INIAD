"""「AI と話す」で AI に渡す資料の文と、返ってきた文の後始末。"""

import re

from app.schemas.paper_chat import Mark
from app.services.figure_labels import label_order, normalize
from app.services.paper_content import PaperContent

# 回答の中の、図・表・数式・ページを出す印（[[図1]] / [[表2]] / [[数式1]] / [[p.5]]）
MARK_RE = re.compile(
    r"\[\[\s*(?:(図|表|数式)\s*([0-9０-９]+(?:[.\-．][0-9０-９]+)?)|[pｐ]\.?\s*([0-9０-９]+))\s*\]\]"
)
_MARKDOWN_RE = re.compile(r"\*\*|__|`+|^#{1,6}\s+", re.MULTILINE)
_MATH_RE = re.compile(r"\\[()\[\]]|\$\$?")


def figure_index(content: PaperContent, label: str) -> int | None:
    name = normalize(label).replace(" ", "").replace("．", ".")
    return next((n for n, figure in enumerate(content.figures) if name in figure.labels), None)


def _listed(content: PaperContent, formulas: bool) -> str:
    return "\n".join(
        f"- {'・'.join(figure.labels)}（p.{figure.page + 1}）: {figure.caption}"
        for figure in content.figures
        if figure.labels[0].startswith("数式") == formulas
    )


def paper_material(title: str, content: PaperContent) -> str:
    """図・表の一覧と、論文の本文。指示とは別の入力として AI に渡す。"""
    names = [name for figure in content.figures for name in figure.labels]
    counts = f"図 {sum(n[0] == '図' for n in names)} 個、表 {sum(n[0] == '表' for n in names)} 個"
    listed = _listed(content, formulas=False)
    formulas = _listed(content, formulas=True)
    if formulas:
        formulas = (
            "\n\n数式の一覧（名前は、この一覧のために付けたもの。論文の式の番号ではない）:\n"
            + formulas
        )
    lost = ""
    if content.missing:
        rows = sorted(content.missing.items(), key=lambda item: label_order(item[0]))
        lost = "\n見出しの場所が分からなかった図・表（見せるときは [[p.5]] の形でページを指す）:\n"
        lost += "\n".join(
            f"- {name}（p.{'、p.'.join(str(page + 1) for page in pages)} に出てくる）"
            for name, pages in rows
        )
    body = "\n\n".join(f"[p.{n}]\n{text}" for n, text in enumerate(content.pages, 1) if text)
    note = "（長い論文のため、うしろの部分は省いてあります）" if content.truncated else ""
    return (
        f"論文のタイトル: {title}\n全 {len(content.pages)} ページ{note}\n\n"
        f"図・表の一覧（{counts}。かっこの中は、画像があるページ）:\n"
        f"{listed or '（見つかりませんでした）'}{lost}{formulas}\n\n論文の本文:\n{body}"
    )


def resolve_marks(text: str, content: PaperContent) -> dict[str, Mark]:
    """回答の中の印が指す画像。一覧に無い図・表と、無いページの印は入れない（画面で消す）。"""
    marks: dict[str, Mark] = {}
    for found in MARK_RE.finditer(text):
        if found.group(1):
            index = figure_index(content, found.group(1) + found.group(2))
            if index is not None:
                marks[found.group(0)] = Mark(kind="figure", number=index)
        else:
            page = int(normalize(found.group(3)))
            if 1 <= page <= len(content.pages):
                marks[found.group(0)] = Mark(kind="page", number=page)
    return marks


def tidy(text: str) -> str:
    """Markdown や数式の記号を取り除いて、ふつうの文章にする（F-S45）。"""
    return _MATH_RE.sub("", _MARKDOWN_RE.sub("", text)).strip()
