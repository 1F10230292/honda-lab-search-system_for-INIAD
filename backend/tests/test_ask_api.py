import json

import pytest
from fastapi.testclient import TestClient

from app.config import DataPaths
from app.main import create_app
from app.schemas.thesis import ThesisStatus
from tests.factories import FAKE_STUDENT_ID, make_fields
from tests.fake_ai import fake_embedder, scripted_engine

CONVERSATION = "conv-0001"
KEY = {"X-Api-Key": "test-key-not-real"}


def picks(ids):
    return {
        "kind": "cards",
        "picks": [{"thesis_id": i, "headline": f"{i} の見出し", "tags": ["画像"]} for i in ids],
    }


def make_client(tmp_path, engine, count=3, restricted=()):
    app = create_app(DataPaths(tmp_path), engine=engine, embedder=fake_embedder)
    repository = app.state.ask_context.theses
    for number in range(1, count + 1):
        fields = make_fields(f"画像認識の研究 その{number}", restricted=number in restricted)
        repository.insert(fields, ThesisStatus.APPROVED)
    return TestClient(app), app


def ask(client, body, headers=KEY):
    response = client.post(
        "/api/ask", json={"conversation_id": CONVERSATION, **body}, headers=headers
    )
    assert response.status_code == 200
    events = []
    for block in response.text.strip().split("\n\n"):
        kind, data = block.split("\n", 1)
        events.append((kind.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return events, response.text


def submit(query="画像認識", surface=f"form-{CONVERSATION}"):
    action = {
        "name": "submit_search",
        "surfaceId": surface,
        "context": {"query": query},
    }
    return {"kind": "action", "action": action}


def select(field, surface=f"fields-{CONVERSATION}"):
    action = {
        "name": "select_field",
        "surfaceId": surface,
        "context": {"field": field},
    }
    return {"kind": "action", "action": action}


def kinds(events):
    return [kind for kind, _ in events]


def test_start_shows_greeting_and_form(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks([])))
    events, _ = ask(client, {"kind": "start"})
    assert kinds(events) == ["text", "a2ui", "done"]
    component = events[1][1]["messages"][0]["createSurface"]["components"][0]
    assert component["component"] == "SearchForm" and component["value"] == {"@path": "/query"}


def test_five_or_fewer_hits_show_cards_without_buttons(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks(["T001", "T002", "T003"])))
    events, _ = ask(client, submit())
    assert kinds(events) == ["a2ui", "status", "text", "cards", "a2ui", "done"]
    assert "3 件だけ" in events[2][1]["text"]
    assert events[3][1]["question"] == "画像認識" and events[3][1]["source"] == "あなたの質問"
    cards = events[3][1]["cards"]
    assert [card["thesis"]["id"] for card in cards] == ["T001", "T002", "T003"]
    assert cards[0]["headline"] == "T001 の見出し" and cards[0]["tags"] == ["画像"]


def test_six_or_more_hits_show_field_buttons_then_cards(tmp_path):
    ids = [f"T00{n}" for n in range(1, 7)]
    grouping = {
        "fields": [{"name": "農業", "thesis_ids": ids[:2]}, {"name": "医療", "thesis_ids": ids[2:]}]
    }
    client, _ = make_client(tmp_path, scripted_engine(picks(ids), grouping), count=6)
    events, _ = ask(client, submit())
    assert kinds(events) == ["a2ui", "status", "status", "text", "a2ui", "done"]
    options = events[4][1]["messages"][0]["createSurface"]["components"][0]["options"]
    assert [(o["label"], o["count"]) for o in options] == [("農業", 2), ("医療", 4)]

    events, _ = ask(client, select("医療"))
    assert kinds(events) == ["a2ui", "text", "cards", "a2ui", "done"]
    assert len(events[2][1]["cards"]) == 4 and events[2][1]["source"] == "医療"
    # 二度目と、サーバーが出していない分野は受け付けない
    assert kinds(ask(client, select("農業"))[0]) == ["error", "done"]


def test_unknown_field_is_rejected(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks([])))
    assert kinds(ask(client, select("作り話"))[0]) == ["error", "done"]


def test_bad_grouping_falls_back_to_cards(tmp_path):
    ids = [f"T00{n}" for n in range(1, 7)]
    grouping = {
        "fields": [{"name": "農業", "thesis_ids": ids[:2]}, {"name": "医療", "thesis_ids": ids[1:]}]
    }
    client, _ = make_client(tmp_path, scripted_engine(picks(ids), grouping), count=6)
    events, _ = ask(client, submit())
    # 分野ボタンは出さない（出る A2UI は、送信済みの印と、次のフォームだけ）
    assert kinds(events)[-3:] == ["cards", "a2ui", "done"] and kinds(events).count("a2ui") == 2


def created_surface(event):
    return event[1]["messages"][0]["createSurface"]


def test_form_comes_back_after_every_search(tmp_path):
    engine = scripted_engine([picks(["T001"]), picks(["T002", "T003"])])
    client, _ = make_client(tmp_path, engine)
    events, _ = ask(client, submit())
    second = created_surface(events[4])
    assert second["surfaceId"] == f"form-{CONVERSATION}-2"
    assert second["components"][0]["component"] == "SearchForm"
    # 送信済みのフォームは、もう受け付けない。新しいフォームからは、探し直せる
    assert kinds(ask(client, submit())[0]) == ["error", "done"]
    events, _ = ask(client, submit("別のこと", second["surfaceId"]))
    assert kinds(events) == ["a2ui", "status", "text", "cards", "a2ui", "done"]
    assert created_surface(events[4])["surfaceId"] == f"form-{CONVERSATION}-3"


def test_message_from_the_input_box_also_gets_field_buttons(tmp_path):
    ids = [f"T00{n}" for n in range(1, 7)]
    grouping = {
        "fields": [{"name": "農業", "thesis_ids": ids[:2]}, {"name": "医療", "thesis_ids": ids[2:]}]
    }
    engine = scripted_engine([picks(["T001"]), picks(ids)], grouping)
    client, _ = make_client(tmp_path, engine, count=6)
    ask(client, submit())
    events, _ = ask(client, {"kind": "message", "message": "画像の研究をもっと"})
    assert kinds(events) == ["status", "status", "text", "a2ui", "done"]
    assert created_surface(events[3])["components"][0]["component"] == "FieldButtons"
    events, _ = ask(client, select("農業"))
    assert kinds(events) == ["a2ui", "text", "cards", "a2ui", "done"]
    # 使われなかった前のフォームを消して、いちばん下に出し直す
    old, new = events[3][1]["messages"]
    assert old["deleteSurface"]["surfaceId"].startswith("form-")
    assert new["createSurface"]["surfaceId"] != old["deleteSurface"]["surfaceId"]


def test_message_with_few_hits_shows_cards_without_buttons(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks(["T001", "T002"])))
    events, _ = ask(client, {"kind": "message", "message": "ほかには？"})
    assert kinds(events) == ["status", "text", "cards", "a2ui", "done"]


def test_invented_thesis_ids_are_dropped(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks(["T001", "T999"])))
    events, _ = ask(client, submit())
    assert [card["thesis"]["id"] for card in events[3][1]["cards"]] == ["T001"]


def test_without_key_uses_keyword_search_and_summary_as_headline(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks([])), count=7)
    events, _ = ask(client, submit(), headers={})
    assert kinds(events) == ["a2ui", "status", "text", "cards", "a2ui", "done"]
    card = events[3][1]["cards"][0]
    assert card["headline"] == card["thesis"]["summary"] and card["tags"] == []
    assert events[5][1]["detail"]["retriever"] == "keyword"


def test_student_id_and_key_never_leave_the_server(tmp_path):
    engine = scripted_engine(picks(["T001", "T002"]))
    client, app = make_client(tmp_path, engine, restricted={2})
    events, raw = ask(client, submit())
    logged = "\n".join(app.state.ask_context.turn_log.read_lines("turns.jsonl"))
    for text in (raw, logged, "\n".join(engine.seen_prompts)):
        assert FAKE_STUDENT_ID not in text and KEY["X-Api-Key"] not in text
    restricted = events[3][1]["cards"][1]["thesis"]
    assert restricted["folder_url"] is None and restricted["paper_url"] is None
    assert json.loads(logged.splitlines()[-1])["entry"]["form_input"] == "画像認識"


def test_other_origin_is_refused(tmp_path):
    client, _ = make_client(tmp_path, scripted_engine(picks([])))
    body = {"conversation_id": CONVERSATION, "kind": "start"}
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
