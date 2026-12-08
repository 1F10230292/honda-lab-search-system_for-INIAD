import io
import zipfile

import pytest
from fastapi.testclient import TestClient

from app.config import DataPaths
from app.main import create_app
from app.schemas.log import ActionRecord, EntryLog, RankedResult, SearchLog, TurnRecord
from tests.fake_ai import fake_embedder, scripted_engine

ACCOUNT = {"admin_id": "teacher", "password": "test-password-1"}


def turn(turn_id: str, **changes) -> TurnRecord:
    values = {
        "time": f"2026-12-08T10:00:0{turn_id[-1]}+09:00",
        "turn_id": turn_id,
        "conversation_id": "c1",
        "question": f"質問 {turn_id}",
        "answer_mode": "agent",
        "retriever": "hybrid",
        "seconds": 2.0,
        "tokens": 100,
        "label": "改善前",
        "version": "v1",
    }
    return TurnRecord(**{**values, **changes})


@pytest.fixture
def setup(tmp_path):
    engine = scripted_engine({"kind": "cards", "thesis_ids": []})
    app = create_app(DataPaths(tmp_path), engine, fake_embedder, saved_key=lambda: "", shared=True)
    log = app.state.ask_context.turn_log
    search = SearchLog(query="量子", results=[RankedResult(thesis_id="T001", rank=1, score=0.5)])
    log.append_turn(turn("t1", searches=[search], shown_ids=["T001"]))
    log.append_turn(
        turn("t2", question="=見つからない", searches=[SearchLog(query="x", results=[])])
    )
    log.append_turn(turn("t3", error="Timeout", label="改善後", seconds=6.0))
    log.append_turn(turn("t4", question="", entry=EntryLog(form_input="入口の文", hit_count=0)))
    base = {"time": "2026-12-08T10:01:00+09:00", "conversation_id": "c1", "turn_id": "t1"}
    log.append_action(ActionRecord(**base, kind="good"))
    log.append_action(ActionRecord(**base, kind="read", thesis_id="T001", card_position=0))
    client = TestClient(app, client=("127.0.0.1", 50000))
    assert client.post("/api/admin/setup", json=ACCOUNT).status_code == 200
    return client, app


def test_usage_counts_and_conditions(setup):
    client, _ = setup
    view = client.get("/api/admin/usage").json()
    assert (view["turns"], view["tokens"], view["errors"]) == (4, 400, 1)
    assert view["by_mode"] == {"agent": 4}
    assert view["no_hit_questions"] == ["=見つからない"]
    assert view["recent"][0]["question"] == "入口の文" and view["recent"][1]["error"] is True
    before = next(row for row in view["conditions"] if row["label"] == "改善前")
    assert (before["turns"], before["no_hit"], before["good"], before["reads"]) == (3, 2, 1, 1)
    assert before["median_seconds"] == 2.0


def test_label_is_saved_for_later_turns(setup):
    client, app = setup
    assert client.post("/api/admin/usage/label", json={"label": " 改善後 "}).status_code == 200
    assert client.get("/api/admin/usage").json()["label"] == "改善後"
    assert app.state.ask_context.settings.get("research_label") == "改善後"


def test_research_zip_has_four_tables_and_a_readme(setup):
    client, _ = setup
    response = client.get("/api/admin/research.zip")
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    names = ["README.txt", "actions.csv", "results.csv", "summary.csv", "turns.csv"]
    assert sorted(archive.namelist()) == names
    turns = archive.read("turns.csv").decode("utf-8-sig")
    assert turns.count("\r\n") == 5 and "'=見つからない" in turns
    results = archive.read("results.csv").decode("utf-8-sig").splitlines()
    assert results[1].endswith("1,T001,0.5,1,1,0,0")
    assert "学籍番号は、どの表にも入っていません" in archive.read("README.txt").decode()


def test_needs_login(setup):
    client, _ = setup
    client.post("/api/admin/logout")
    for path in ("usage", "research.zip"):
        assert client.get(f"/api/admin/{path}").status_code == 401
    assert client.post("/api/admin/usage/label", json={"label": "x"}).status_code == 401
