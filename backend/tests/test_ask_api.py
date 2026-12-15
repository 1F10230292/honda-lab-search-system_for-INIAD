import json

import pytest
from fastapi.testclient import TestClient

from app.config import DataPaths
from app.main import create_app
from app.schemas.thesis import ThesisStatus
from tests.factories import FAKE_STUDENT_ID, make_fields
from tests.fake_ai import fake_embedder, scripted_engine
from tests.student_login import sign_in

CONVERSATION = "conv-0001"
KEY = {"X-Api-Key": "test-key-not-real"}


def picks(ids):
    return {
        "kind": "cards",
        "thesis_ids": list(ids),
    }


def make_client(tmp_path, engine, count=3, restricted=()):
    app = create_app(DataPaths(tmp_path), engine=engine, embedder=fake_embedder)
    repository = app.state.ask_context.theses
    for number in range(1, count + 1):
        fields = make_fields(f"画像認識の研究 その{number}", restricted=number in restricted)
        repository.insert(fields, ThesisStatus.APPROVED)
    return sign_in(TestClient(app)), app


def ask(client, body, headers=KEY):
    response = client.post(
        "/api/ask", json={"conversation_id": CONVERSATION, **body}, headers=headers
    )
    assert response.status_code == 200
    events = []
    for block in response.text.strip().split("\n\n"):
        kind, data = block.split("\n", 1)
        events.append((kind.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    # 進み具合（status）は数が変わるので、ふつうのテストでは外して数える
    return [event for event in events if event[0] != "status"], response.text


def statuses(client, body, headers=KEY):
    response = client.post(
        "/api/ask", json={"conversation_id": CONVERSATION, **body}, headers=headers
    )
    blocks = [block.split("\n", 1) for block in response.text.strip().split("\n\n")]
    return [
        json.loads(data.removeprefix("data: "))["text"] for kind, data in blocks if "status" in kind
    ]


def message(text="画像認識"):
    return {"message": text, "history": []}


def kinds(events):
    return [kind for kind, _ in events]


def test_question_shows_cards(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks(["T001", "T002", "T003"])))
    events, _ = ask(client, message())
    assert kinds(events) == ["text", "cards", "done"]
    assert events[1][1]["question"] == "画像認識" and events[1][1]["source"] == "あなたの質問"
    cards = events[1][1]["cards"]
    assert [card["thesis"]["id"] for card in cards] == ["T001", "T002", "T003"]
    assert set(cards[0]) == {"thesis", "has_paper"}  # 見出しとタグは作らない


def test_many_hits_are_shown_as_cards_without_field_buttons(tmp_path):
    ids = [f"T00{n}" for n in range(1, 8)]
    client, _ = make_client(tmp_path, scripted_engine(picks(ids)), count=7)
    events, _ = ask(client, message())
    assert kinds(events) == ["text", "cards", "done"]
    assert len(events[1][1]["cards"]) == 7


def test_empty_question_and_old_request_shape_are_refused(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks([])))
    assert kinds(ask(client, message("  "))[0]) == ["error", "done"]
    old = {"conversation_id": CONVERSATION, "kind": "start"}
    assert client.post("/api/ask", json=old, headers=KEY).status_code == 422


def test_invented_thesis_ids_are_dropped(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks(["T001", "T999"])))
    events, _ = ask(client, message())
    assert [card["thesis"]["id"] for card in events[1][1]["cards"]] == ["T001"]


def test_without_key_uses_keyword_search(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks([])), count=7)
    events, _ = ask(client, message(), headers={})
    assert kinds(events) == ["text", "cards", "done"]
    assert set(events[1][1]["cards"][0]) == {"thesis", "has_paper"}
    assert events[2][1]["detail"]["retriever"] == "keyword"


def test_student_id_and_key_never_leave_the_server(tmp_path):
    engine = scripted_engine(picks(["T001", "T002"]))
    client, app = make_client(tmp_path, engine, restricted={2})
    events, raw = ask(client, message())
    logged = "\n".join(app.state.ask_context.turn_log.read_lines("turns.jsonl"))
    for text in (raw, logged, "\n".join(engine.seen_prompts)):
        assert FAKE_STUDENT_ID not in text and KEY["X-Api-Key"] not in text
    restricted = events[1][1]["cards"][1]["thesis"]
    assert restricted["folder_url"] is None and restricted["paper_url"] is None
    assert json.loads(logged.splitlines()[-1])["question"] == "画像認識"


def test_other_origin_is_refused(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks([])))
    body = {"conversation_id": CONVERSATION, **message()}
    assert (
        client.post("/api/ask", json=body, headers={"Origin": "http://evil.example"}).status_code
        == 403
    )


@pytest.mark.parametrize("kind", ["good", "read"])
def test_event_is_recorded(tmp_path, kind):
    client, app = make_client(tmp_path, scripted_engine(picks([])))
    body = {"turn_id": "t1", "conversation_id": CONVERSATION, "kind": kind, "thesis_id": "T001"}
    assert client.post("/api/event", json=body).json() == {"ok": True}
    assert kind in app.state.ask_context.turn_log.read_lines("actions.jsonl")[0]


def test_progress_says_what_the_ai_is_doing(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks(["T001"])), count=3)
    told = statuses(client, message())
    assert told[0] == "質問を読んでいます"
    assert told[1] == "「画像認識」で卒論を探しています"
    assert told[2].startswith("候補が 3 件見つかりました")
    assert told[-1] == "結果をまとめています"
    assert all(not text.endswith("…") for text in told)  # 「…」は、画面が付ける
    without_key = statuses(client, message(), headers={})
    assert without_key == ["質問を読んでいます", "「画像認識」を、キーワードで探しています"]


def test_abstract_question_is_searched_from_several_angles_in_one_turn(tmp_path):
    """広い質問では、AI が 1 回の返事でいくつもの検索語を出す。その結果を合わせて答えられる。"""
    from pydantic_ai.messages import ModelResponse, ToolCallPart, ToolReturnPart
    from pydantic_ai.models.function import FunctionModel

    from app.agents.engine import PydanticAiEngine
    from app.agents.prompts import SEARCH_INSTRUCTIONS

    # 質問の言葉（エンタメ）では 1 件も出ない。言い換えた検索語で、はじめて見つかる
    angles, requests = ["画像認識", "研究 その1", "その2 その3"], []

    def respond(messages, info):
        requests.append(len(messages))
        if not any(isinstance(p, ToolReturnPart) for m in messages for p in m.parts):
            calls = [ToolCallPart("search_theses", {"query": angle}) for angle in angles]
            return ModelResponse(parts=calls)
        return ModelResponse(
            parts=[ToolCallPart(info.output_tools[0].name, picks(["T002", "T001"]))]
        )

    client, _ = make_client(tmp_path, PydanticAiEngine(lambda key, model: FunctionModel(respond)))
    told = statuses(client, message("エンタメ"))
    assert all(any(angle in text for text in told) for angle in angles)
    events, _ = ask(client, message("エンタメ"))
    assert [card["thesis"]["id"] for card in events[1][1]["cards"]] == ["T002", "T001"]
    assert len(requests) == 4  # 1 つの質問で AI を呼ぶのは 2 回（検索語をまとめて出す → 答える）
    assert "抽象的な質問のルール" in SEARCH_INSTRUCTIONS
