"""図・表の画像を作る（別プロセスで動かす）。見出しと図・表を、必ず 1 枚に入れる（F-S42）。"""

import pymupdf

from app.services.figure_matching import Box
from app.services.paper_content import Figure

FIGURE_ZOOM = 2.0
MARGIN = 6.0  # 切り出すときに、まわりに付ける余白（pt）
MIN_SIDE_PX = 20


def render_figure(path: str, figure: Figure) -> tuple[bytes, str]:
    """見出しと画像が同じページなら、両方が入る範囲を切り出す。別のページなら、縦につなぐ。

    画像の場所が分からないとき・切り出せなかったときは、見出しのあるページ全体を返す。
    """
    with pymupdf.open(path) as document:
        try:
            pixmap = _cut(document, figure)
        except Exception:  # noqa: BLE001  切り出しに失敗しても、ページ全体なら出せる
            pixmap = None
        if pixmap is None or pixmap.width < MIN_SIDE_PX or pixmap.height < MIN_SIDE_PX:
            pixmap = document[figure.cap_page].get_pixmap(matrix=_matrix(), alpha=False)
        image: bytes = pixmap.tobytes("png")
        return image, "image/png"


def _matrix() -> pymupdf.Matrix:
    return pymupdf.Matrix(FIGURE_ZOOM, FIGURE_ZOOM)


def _clip(page: pymupdf.Page, box: Box) -> pymupdf.Rect:
    rect = pymupdf.Rect(box[0] - MARGIN, box[1] - MARGIN, box[2] + MARGIN, box[3] + MARGIN)
    clipped: pymupdf.Rect = rect & page.rect
    return clipped


def _cut(document: pymupdf.Document, figure: Figure) -> pymupdf.Pixmap | None:
    if figure.box is None:
        return None
    caption, box = figure.cap_box, figure.box
    left, right = min(caption[0], box[0]), max(caption[2], box[2])
    if figure.cap_page == figure.page:
        both = (left, min(caption[1], box[1]), right, max(caption[3], box[3]))
        page = document[figure.page]
        return page.get_pixmap(matrix=_matrix(), clip=_clip(page, both), alpha=False)
    # 別のページにあるとき：横の範囲をそろえて切り出し、論文と同じ順（上か下か）に縦につなぐ
    parts = [
        (figure.cap_page, (left, caption[1], right, caption[3])),
        (figure.page, (left, box[1], right, box[3])),
    ]
    parts.sort(key=lambda part: part[0])
    clips = [(number, _clip(document[number], part)) for number, part in parts]
    width = max(clip.width for _, clip in clips)
    joined = pymupdf.open()
    sheet = joined.new_page(width=width, height=sum(clip.height for _, clip in clips))
    top = 0.0
    for number, clip in clips:
        offset = (width - clip.width) / 2
        target = pymupdf.Rect(offset, top, offset + clip.width, top + clip.height)
        sheet.show_pdf_page(target, document, number, clip=clip)
        top += clip.height
    return sheet.get_pixmap(matrix=_matrix(), alpha=False)
