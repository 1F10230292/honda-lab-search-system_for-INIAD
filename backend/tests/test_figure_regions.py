"""図・表の場所さがし：線で描いた表、横に並んだ図、見出しのとなりの切り出し（F-S43a）。"""

import pymupdf

from app.services.body_text import TextBlock, is_body
from app.services.figure_labels import caption_label
from app.services.figure_matching import gap
from app.services.figure_regions import (
    body_between,
    edge_row,
    guess_box,
    guess_on_next_page,
    merge_overlapping,
    shared_row,
    too_big,
)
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


def line(top: float, text: str, left: float = 80.0, right: float = 500.0) -> TextBlock:
    return (left, top, right, top + 12.0, text)


def test_body_is_told_apart_from_table_cells():
    full = "本研究では大学駅伝の順位を予測するために過去十年分の記録を集めて分析を行った結果"
    assert is_body(line(100, full), 80.0, 500.0)  # 行いっぱいに文字が詰まっている
    assert is_body(line(100, "4.1.2. 結果の分析", right=200.0), 80.0, 500.0)  # 節の見出し
    assert is_body(line(100, "13", left=290.0, right=300.0), 80.0, 500.0)  # ページ番号
    assert is_body(line(100, "表6 PC5 の寄与している変数", right=300.0), 80.0, 500.0)  # 別の見出し
    assert is_body(
        line(100, "視確認した（図4-1、図4-2）。", right=260.0), 80.0, 500.0
    )  # 段落の最後の行
    assert not is_body(
        line(100, "大学の出場回数   -0.447   多いほどマイナスへ"), 80.0, 500.0
    )  # 表の行
    assert not is_body(line(100, "Claude 4.5 Haiku", right=200.0), 80.0, 500.0)


def test_sentences_about_a_figure_are_not_captions():
    assert caption_label("図8 上位チームのパス長別平均回数") == "図8"
    assert caption_label("表 4-3: Task C における平均エラー発生回数") == "表4-3"
    assert caption_label("図8は2014年と2024年の平均回数を表したグラフである") is None
    assert caption_label("図4-1、図4-2）。") is None


def test_guess_stops_at_headings_page_numbers_and_other_captions():
    caption = (100.0, 200.0, 300.0, 212.0)
    cells = [line(220, "変数  Loading", right=300.0), line(240, "身長  +0.56", right=300.0)]
    for stop in ("4.2 考察", "14", "表2 次の表の見出し"):
        blocks = [*cells, line(270, stop, right=200.0), line(300, "x  y", right=300.0)]
        assert guess_box(True, caption, blocks, (595.0, 842.0)) == (80.0, 212.0, 300.0, 252.0)


def test_pairs_with_body_text_in_between_are_rejected():
    caption, row = (100.0, 400.0, 300.0, 412.0), (90.0, 100.0, 500.0, 250.0)
    prose = line(
        300, "本研究では大学駅伝の順位を予測するために過去十年分の記録を集めて分析を行った結果"
    )
    assert body_between(caption, row, [prose])
    assert not body_between(caption, row, [line(300, "(a) 入力画像", right=200.0)])


def test_table_on_the_next_page_and_page_sized_images():
    rows = [(8, 120.0, 103.0, 559.0, 336.0), (8, 120.0, 500.0, 559.0, 700.0)]
    assert edge_row(True, rows, [line(760, "9", left=290.0, right=300.0)]) == rows[0]
    assert edge_row(False, rows, []) == rows[1]
    assert edge_row(True, rows, [line(60, PROSE)]) is None  # 先に本文があれば、表の続きではない
    cells = [
        line(60, "手法  正解率", right=300.0),
        line(80, "A  97%", right=300.0),
        line(120, PROSE),
    ]
    assert guess_on_next_page(True, cells, (595.0, 842.0)) == (80.0, 0.0, 500.0, 92.0)
    assert too_big((0.0, 0.0, 595.0, 842.0), (595.0, 842.0))
    assert not too_big((85.0, 100.0, 510.0, 700.0), (595.0, 842.0))
