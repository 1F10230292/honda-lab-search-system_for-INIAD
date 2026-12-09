"""論文の PDF から、ページごとの文字と、図・表の場所を取り出す（別プロセスで動かす）。"""

from dataclasses import dataclass, field

import pymupdf

from app.services.figure_labels import caption_label, labels_in, normalize
from app.services.figure_matching import Box, Placed, group_rows, match
from app.services.formula_finder import find_formulas

MAX_PAGES = 200
MAX_CHARS = 120_000  # AI に渡す本文の上限。超えた分は、うしろを切る
MAX_FIGURES = 80
MAX_FORMULAS = 40
MIN_IMAGE_WIDTH, MIN_IMAGE_HEIGHT = 40, 30


@dataclass(frozen=True)
class Figure:
    """図・表・数式 1 つ。box が None のものは、画像の場所が分からなかったもの。

    数式は、名前が「数式1」で、見出しの場所（cap_box）と画像の場所（box）が同じ。
    """

    labels: tuple[str, ...]  # 横に並んだ図は、1 つの見出しに「図2 … 図3 …」と入っている
    caption: str
    cap_page: int
    cap_box: Box
    page: int
    box: Box | None


@dataclass(frozen=True)
class PaperContent:
    pages: tuple[str, ...]
    # ページの大きさ（幅, 高さ）。マーカーの場所を、ページに対する割合にするために使う
    sizes: tuple[tuple[float, float], ...]
    figures: tuple[Figure, ...]
    # 本文に出てくるのに、見出しを見つけられなかった図・表 {名前: 出てくるページ（0 から）}
    missing: dict[str, list[int]]
    truncated: bool


@dataclass(frozen=True)
class _Caption:
    label: str
    labels: tuple[str, ...]
    text: str
    placed: Placed


@dataclass
class _Scan:
    pages: list[str] = field(default_factory=list)
    heights: list[float] = field(default_factory=list)
    sizes: list[tuple[float, float]] = field(default_factory=list)
    captions: list[_Caption] = field(default_factory=list)
    rows: list[Placed] = field(default_factory=list)
    formulas: list[Figure] = field(default_factory=list)
    mentioned: dict[str, list[int]] = field(default_factory=dict)
    chars: int = 0
    truncated: bool = False


def extract_content(path: str) -> PaperContent:
    scan = _Scan()
    with pymupdf.open(path) as document:
        for index, page in enumerate(document):
            if index >= MAX_PAGES or scan.truncated:
                scan.truncated = True
                break
            _scan_page(scan, index, page)
    pairs = match([caption.placed for caption in scan.captions], scan.rows, scan.heights)
    figures: list[Figure] = []
    seen: set[str] = set()
    for number, caption in enumerate(scan.captions):
        if caption.label in seen:
            continue  # 同じ名前の見出しが 2 回出てきたら、最初のものを使う
        seen.update(caption.labels)
        row = scan.rows[pairs[number]] if number in pairs else None
        figures.append(
            Figure(
                labels=caption.labels,
                caption=caption.text,
                cap_page=caption.placed[0],
                cap_box=caption.placed[1:],
                page=row[0] if row else caption.placed[0],
                box=row[1:] if row else None,
            )
        )
    missing = {name: sorted(set(at)) for name, at in scan.mentioned.items() if name not in seen}
    figures += scan.formulas
    return PaperContent(
        tuple(scan.pages), tuple(scan.sizes), tuple(figures), missing, scan.truncated
    )


def _scan_page(scan: _Scan, index: int, page: pymupdf.Page) -> None:
    blocks = [block for block in page.get_text("blocks") if block[6] == 0]  # 文字の段落だけ
    text = "\n".join(block[4].strip() for block in blocks if block[4].strip())
    if scan.chars + len(text) > MAX_CHARS:
        text, scan.truncated = text[: max(0, MAX_CHARS - scan.chars)], True
    scan.chars += len(text)
    scan.pages.append(text)
    scan.heights.append(page.rect.height)
    scan.sizes.append((page.rect.width, page.rect.height))
    for name in labels_in(text):
        scan.mentioned.setdefault(name, []).append(index)
    images: list[Box] = [
        tuple(info["bbox"])
        for info in page.get_image_info()
        if info["bbox"][2] - info["bbox"][0] > MIN_IMAGE_WIDTH
        and info["bbox"][3] - info["bbox"][1] > MIN_IMAGE_HEIGHT
    ]
    scan.rows += [(index, *row) for row in group_rows(images)]
    _scan_formulas(scan, index, page)
    for block in blocks:
        label = caption_label(block[4])
        if label is None or len(scan.captions) >= MAX_FIGURES:
            continue
        names = labels_in(block[4])
        labels = tuple(names) if label in names else (label,)
        caption = " ".join(normalize(block[4]).split())[:200]
        placed: Placed = (index, block[0], block[1], block[2], block[3])
        scan.captions.append(_Caption(label, labels, caption, placed))


def _scan_formulas(scan: _Scan, index: int, page: pymupdf.Page) -> None:
    for formula in find_formulas(page)[: MAX_FORMULAS - len(scan.formulas)]:
        name = f"数式{len(scan.formulas) + 1}"
        note = f"「{formula.before}」の次にある式: {formula.text}"
        scan.formulas.append(Figure((name,), note, index, formula.box, index, formula.box))
