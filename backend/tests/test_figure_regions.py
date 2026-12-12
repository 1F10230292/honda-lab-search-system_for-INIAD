"""図・表の場所さがし：線で描いた表、横に並んだ図、見出しのとなりの切り出し（F-S43a）。"""

import pymupdf

from app.services.figure_matching import gap
from app.services.figure_regions import guess_box, merge_overlapping, shared_row
from app.services.paper_content import extract_content

PROSE = "この段落は本文です。表の説明を長めに書いて、本文だと分かるようにしています。" * 2


def test_overlapping_candidates_become_one():
    boxes = [(10.0, 10.0, 100.0, 100.0), (90.0, 50.0, 200.0, 120.0), (10.0, 300.0, 50.0, 340.0)]
    assert merge_overlapping(boxes) == [(10.0, 10.0, 200.0, 120.0), (10.0, 300.0, 50.0, 340.0)]


def test_image_slightly_over_the_caption_still_matches():
    caption, row = (0, 100.0, 400.0, 300.0, 412.0), (0, 80.0, 200.0, 320.0, 410.0)
    assert gap(caption, row, [800.0]) == 0.0
    far = (0, 80.0, 200.0, 320.0, 440.0)  # 見出しに大きくかぶるものは、対応させない
    assert gap(caption, far, [800.0]) is None


def test_side_by_side_captions_share_the_row():
    row = (0, 90.0, 300.0, 500.0, 400.0)
    matched = [((0, 100.0, 410.0, 220.0, 424.0), row)]
    assert shared_row((0, 350.0, 411.0, 480.0, 425.0), matched) == row
    assert shared_row((0, 350.0, 600.0, 480.0, 614.0), matched) is None  # 別の行の見出し
    assert shared_row((1, 350.0, 411.0, 480.0, 425.0), matched) is None  # 別のページ


def test_guess_stops_at_prose():
    caption = (100.0, 200.0, 300.0, 212.0)
    cells = [(100.0, 220.0, 400.0, 232.0, "手法 正解率"), (100.0, 240.0, 400.0, 252.0, "A 97%")]
    blocks = [*cells, (80.0, 270.0, 500.0, 330.0, PROSE)]
    assert guess_box(True, caption, blocks, (595.0, 842.0)) == (80.0, 212.0, 500.0, 252.0)
    above = [(80.0, 40.0, 500.0, 90.0, PROSE)]
    assert guess_box(False, caption, above, (595.0, 842.0)) == (80.0, 90.0, 500.0, 200.0)
    # となりがすぐ本文なら、切り出す部分は無い（ページ全体を出す）
    assert guess_box(True, caption, [(80.0, 214.0, 500.0, 260.0, PROSE)], (595.0, 842.0)) is None


def test_ruled_table_is_cut_out_instead_of_the_whole_page(tmp_path):
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((150, 100), "Table 1 Accuracy", fontsize=11)
    for y in (120, 150, 180):
        page.draw_line((120, y), (420, y))
    for x in (120, 270, 420):
        page.draw_line((x, 120), (x, 180))
    page.insert_text((140, 140), "method", fontsize=10)
    page.insert_text((290, 170), "97.4", fontsize=10)
    path = tmp_path / "table.pdf"
    document.save(path)
    figure = extract_content(str(path)).figures[0]
    assert figure.labels == ("表1",) and figure.box is not None
    left, top, right, bottom = figure.box
    assert 110 < left < 125 and 115 < top < 125 and 415 < right < 425 and 175 < bottom < 185
