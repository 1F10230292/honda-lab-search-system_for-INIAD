import json
from concurrent.futures import ThreadPoolExecutor

import pymupdf
import pytest
from fastapi.testclient import TestClient
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import FunctionModel

from app.agents.engine import PydanticAiEngine
from app.config import DataPaths
from app.main import create_app
from app.schemas.thesis import ThesisStatus
from app.services.figure_image import render_figure
from app.services.figure_matching import match
from app.services.paper_chat_text import tidy
from app.services.paper_content import extract_content
from app.services.quote_locator import locate_quotes
from tests.factories import FAKE_STUDENT_ID, make_fields
from tests.fake_ai import fake_embedder
from tests.student_login import sign_in

KEY = {"X-Api-Key": "test-key-not-real"}


def picture() -> pymupdf.Pixmap:
    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 120))
    pixmap.clear_with(180)
    return pixmap


def make_paper() -> bytes:
    """1 ページ目：図1（画像の下に見出し）。1 ページ目の下に図2 の見出し、その画像は 2 ページ目の上。"""
    document = pymupdf.open()
    document.new_page()
    document.new_page()
    first, second = document[0], document[1]
    first.insert_text((72, 60), "Body text mentions Fig. 1, Fig. 2 and Table 9.")
    first.insert_image(pymupdf.Rect(72, 100, 272, 220), pixmap=picture())
    first.insert_text((72, 240), "Fig. 1 Overview of the system")
    first.insert_text((72, 800), "Fig. 2 Accuracy by epoch")
    second.insert_image(pymupdf.Rect(72, 40, 272, 160), pixmap=picture())
    second.insert_text((72, 400), "Conclusion text.")
    return document.tobytes()


def test_figures_are_found_and_matched_across_pages(tmp_path):
    path = tmp_path / "paper.pdf"
    path.write_bytes(make_paper())
    content = extract_content(str(path))
    assert [figure.labels for figure in content.figures] == [("図1",), ("図2",)]
    first, second = content.figures
    assert (first.cap_page, first.page) == (0, 0) and first.box is not None
    assert (second.cap_page, second.page) == (0, 1) and second.box is not None
    assert content.missing == {"表9": [0]}
    for figure in content.figures:
        image, kind = render_figure(str(path), figure)
        assert kind == "image/png" and image.startswith(b"\x89PNG")
    # 見出しと図が別のページのときは、つなげた 1 枚になる（見出しの分だけ、図より縦に長い）
    joined = pymupdf.Pixmap(render_figure(str(path), second)[0])
    assert joined.height > 120 * 2


def test_matching_is_one_to_one_over_the_whole_paper():
    # 見出しが上・画像が下の並びが続くとき、近い順に取ると 1 つずれる。全体で割り当てれば、ずれない
    heights = [842.0]
    captions = [(0, 72.0, 100.0, 300.0, 112.0), (0, 72.0, 300.0, 300.0, 312.0)]
    rows = [(0, 72.0, 120.0, 300.0, 290.0), (0, 72.0, 320.0, 300.0, 500.0)]
    assert match(captions, rows, heights) == {0: 0, 1: 1}


def test_quote_is_found_on_the_page_where_it_fully_matches(tmp_path):
    path = tmp_path / "paper.pdf"
    path.write_bytes(make_paper())
    # 先頭が同じ文が 1 ページ目にもあるが、全部が合うのは 2 ページ目。AI の言うページが違っても見つける
    found = locate_quotes(str(path), [(0, "Conclusion  TEXT."), (1, "nowhere in this paper")])
    assert found[0] is not None and found[0][0] == 1 and found[1] is None


def test_tidy_removes_markdown_and_math_marks():
    assert tidy("## 結論\n**精度**は $x$ で \\(y\\) です。") == "結論\n精度は x で y です。"


ANSWER = (
    "**全体の構成**は図のとおりです [[p.2:mentions Fig. 1, Fig. 2]]。\n[[図1]]\n[[図77]]"
    "\n[[p.1:this sentence is not in the paper]]"
)


def chat_engine(seen: list[str]) -> PydanticAiEngine:
    def respond(messages, info):
        seen.append(json.dumps([str(message) for message in messages], ensure_ascii=False))
        if not any(isinstance(part, ToolReturnPart) for m in messages for part in m.parts):
            call = ToolCallPart("view_figures", {"labels": ["図1", "図77"], "pages": [2]})
            return ModelResponse(parts=[call])
        return ModelResponse(parts=[TextPart(ANSWER)])

    return PydanticAiEngine(lambda api_key, model_name: FunctionModel(respond))


@pytest.fixture
def setup(tmp_path):
    seen: list[str] = []
    app = create_app(DataPaths(tmp_path), chat_engine(seen), fake_embedder, ThreadPoolExecutor(1))
    theses = app.state.ask_context.theses
    thesis = theses.insert(make_fields("公開の卒論"), ThesisStatus.APPROVED)
    restricted = theses.insert(make_fields("確認が必要", restricted=True), ThesisStatus.APPROVED)
    for record in (thesis, restricted):
        app.state.papers.save(record, make_paper())
    return sign_in(TestClient(app)), tmp_path, seen, thesis, restricted


def chat(client, thesis_id, headers=KEY):
    body = {"conversation_id": "conv-0001", "thesis_id": thesis_id, "question": "構成は？"}
    return client.post("/api/paper_chat", json=body, headers=headers)


def events_of(response):
    blocks = response.text.strip().split("\n\n")
    return [json.loads(block.split("\n", 1)[1].removeprefix("data: ")) for block in blocks]


def test_ai_sees_figures_and_answer_carries_marks(setup):
    client, data_dir, seen, thesis, _ = setup
    events = events_of(chat(client, thesis.id))
    told = [event["text"] for event in events if event["type"] == "status"]
    assert told[0] == "論文を開いています" and "ページ" in told[1]
    assert "図1、p.2 の画像を見ています" in told
    assert told[-1] == "答えの根拠の場所を、論文の中で確かめています"
    assert [event["type"] for event in events[-2:]] == ["answer", "done"]
    answer = events[-2]
    assert "**" not in answer["text"]
    # 一覧に無い図（図77）の印は、画像に結び付けない
    assert answer["marks"] == {"[[図1]]": {"kind": "figure", "number": 0}}
    # 根拠の文の印は (p.N) に直り、写した文は画面に出ない。場所は、ページに対する割合で届く
    assert "(p.1)。" in answer["text"] and "mentions" not in answer["text"]
    quote, figure = answer["highlights"]
    # AI がページを間違えても、本当にあるページ（1 ページ目）で見つける。無い文は捨てる
    assert (quote["kind"], quote["label"], quote["page"]) == ("quote", "p.1", 1)
    assert (figure["kind"], figure["label"], figure["page"]) == ("figure", "図1", 1)
    assert len(figure["boxes"]) == 2  # 画像と、その見出し
    for box in quote["boxes"] + figure["boxes"]:
        assert 0 <= box[0] < box[2] <= 1 and 0 <= box[1] < box[3] <= 1
    assert client.get(f"/api/papers/{thesis.id}/figures/0").headers["content-type"] == "image/png"
    assert client.get(f"/api/papers/{thesis.id}/figures/9").status_code == 404
    # AI には論文の本文が渡る。学籍番号は渡らず、記録にも残らない。記録に回答の文は残さない
    assert "Overview of the system" in seen[0] and FAKE_STUDENT_ID not in "".join(seen)
    log = (data_dir / "logs" / "paper_chats.jsonl").read_text(encoding="utf-8")
    assert '"viewed":["図1","p.2"]' in log and "全体の構成" not in log
    assert FAKE_STUDENT_ID not in log and "test-key" not in log


def test_paper_chat_needs_key_and_a_servable_paper(setup):
    client, _, _, thesis, restricted = setup
    assert chat(client, thesis.id, headers={}).status_code == 400
    assert chat(client, restricted.id).status_code == 404
    assert chat(client, "T999").status_code == 404
    assert client.get(f"/api/papers/{restricted.id}/figures/0").status_code == 404


class _FakePage:
    """数式用の文字で書かれた行がある、作り物のページ。"""

    def __init__(self, lines):
        self._lines = lines

    def get_text(self, kind, flags=0):
        lines = [
            {"bbox": box, "spans": [{"text": text, "font": font}]}
            for text, font, box in self._lines
        ]
        return {"blocks": [{"type": 0, "lines": lines}]}


def test_formula_lines_are_found_and_joined():
    from app.services.formula_finder import find_formulas

    page = _FakePage(
        [
            ("The loss is defined as", "Times", (72, 100, 300, 112)),
            ("L = a + b", "CambriaMath", (150, 120, 260, 134)),
            ("2 n", "CambriaMath", (190, 136, 220, 148)),  # 分数の下の段
            ("where a is the error.", "Times", (72, 170, 300, 182)),
            ("y = f(x)", "CMMI10", (150, 300, 240, 312)),
            ("x", "CambriaMath", (80, 400, 86, 410)),  # 短すぎるものは数式にしない
        ]
    )
    first, second = find_formulas(page)
    assert first.before == "The loss is defined as" and first.text == "L = a + b 2 n"
    assert first.box[1] < 120 and first.box[3] > 148
    assert second.before == "where a is the error."


def test_formula_can_be_shown_with_a_mark():
    from app.services.paper_chat_text import paper_material, resolve_marks
    from app.services.paper_content import Figure, PaperContent

    box = (100.0, 100.0, 300.0, 140.0)
    formula = Figure(("数式1",), "「損失は」の次にある式: L = a + b", 0, box, 0, box)
    content = PaperContent(("text",), ((595.0, 842.0),), (formula,), {}, False)
    assert "数式の一覧" in paper_material("t", content)
    assert resolve_marks("次の式です。\n[[数式1]]", content)["[[数式1]]"].number == 0


def test_paper_chat_history_is_kept_for_the_owner_only(setup):
    client, _, _, thesis, _ = setup
    answer = events_of(chat(client, thesis.id))[-2]
    assert client.get("/api/history/papers").json()[0] | {"updated_at": ""} == {
        "thesis_id": thesis.id,
        "title": "公開の卒論",
        "updated_at": "",
        "turns": 1,
    }
    turn = client.get(f"/api/history/papers/{thesis.id}").json()["turns"][0]
    assert turn["question"] == "構成は？" and turn["answer"] == answer["text"]
    assert turn["marks"] == answer["marks"] and turn["highlights"] == answer["highlights"]
    other = sign_in(TestClient(client.app), "other")
    assert other.get("/api/history/papers").json() == []
    assert other.get(f"/api/history/papers/{thesis.id}").json()["turns"] == []
    # 論文が差し替わったら、図の番号や場所がずれるので、印は返さない
    client.app.state.papers.save(thesis, make_paper() + b"\n")
    turn = client.get(f"/api/history/papers/{thesis.id}").json()["turns"][0]
    assert turn["answer"] == answer["text"] and turn["marks"] == {} and turn["highlights"] == []
    # 確認が必要になったら、その論文との会話（本文の引用を含む）も返さない
    client.app.state.ask_context.theses.update(thesis.id, {"restricted": True})
    assert client.get(f"/api/history/papers/{thesis.id}").status_code == 404
    assert client.get("/api/history/papers").json() == []
    client.app.state.ask_context.theses.update(thesis.id, {"restricted": False})
    assert client.delete(f"/api/history/papers/{thesis.id}").status_code == 200
    assert client.get(f"/api/history/papers/{thesis.id}").json()["turns"] == []


def test_paper_chat_history_is_deleted_30_days_after_the_last_turn(setup):
    from datetime import datetime, timedelta

    client, _, _, thesis, _ = setup
    chat(client, thesis.id)
    history, later = client.app.state.history, datetime.now() + timedelta(days=29)
    assert history.expire(later) == 0
    assert len(client.get("/api/history/papers").json()) == 1
    assert history.expire(later + timedelta(days=2)) == 1
    assert client.get("/api/history/papers").json() == []
    assert client.get(f"/api/history/papers/{thesis.id}").json()["turns"] == []
