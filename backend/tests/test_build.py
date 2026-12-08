import time

import pytest
from fastapi.testclient import TestClient

from app.agents.engine import PydanticAiEngine
from app.config import DataPaths
from app.main import create_app
from app.schemas.thesis import ThesisStatus
from tests.factories import make_fields
from tests.fake_ai import fake_embedder

ACCOUNT = {"admin_id": "teacher", "password": "test-password-1"}
KEY = {"X-Api-Key": "dummy-test-key"}


class SummaryEngine(PydanticAiEngine):
    """本物の AI を呼ばずに、決めた要点を返す。"""

    def __init__(self, fail: bool = False) -> None:
        super().__init__()
        self.fail = fail
        self.seen: list[str] = []

    async def summarize(self, api_key, model_name, abstract):
        if self.fail:
            raise RuntimeError("dummy-test-key は使えません")
        self.seen.append(abstract)
        return f"要点（{len(self.seen)}）", 5


def make(tmp_path, engine):
    app = create_app(DataPaths(tmp_path), engine, fake_embedder, saved_key=lambda: "", shared=True)
    app.state.build.pause = 0
    client = TestClient(app, client=("127.0.0.1", 50000))
    assert client.post("/api/admin/setup", json=ACCOUNT).status_code == 200
    return client, app.state.ask_context.theses


def wait_finished(client) -> dict[str, object]:
    for _ in range(100):
        job = client.get("/api/admin/build").json()["job"]
        if job and job["finished"]:
            return job
        time.sleep(0.05)
    raise AssertionError("終わらない")


def test_todo_and_status_follow_the_data(tmp_path):
    client, theses = make(tmp_path, SummaryEngine())
    assert [item["tab"] for item in client.get("/api/admin/todo").json()] == ["intake"]
    theses.insert(make_fields("一つ目", summary=""), ThesisStatus.APPROVED)
    theses.insert(make_fields("二つ目"), ThesisStatus.PENDING)
    assert [item["tab"] for item in client.get("/api/admin/todo").json()] == [
        "pending",
        "build",
        "build",
    ]
    status = client.get("/api/admin/build").json()
    assert status["no_summary"] == 1 and status["index_state"] == "none"


def test_summaries_then_index_and_stale_after_a_change(tmp_path):
    engine = SummaryEngine()
    client, theses = make(tmp_path, engine)
    first = theses.insert(make_fields("一つ目", summary=""), ThesisStatus.APPROVED)
    theses.insert(make_fields("要点あり"), ThesisStatus.APPROVED)
    theses.insert(make_fields("アブストラクトなし", summary="", abstract=""), ThesisStatus.APPROVED)
    assert client.post("/api/admin/build/both").status_code == 400  # キーが無い
    assert client.post("/api/admin/build/both", headers=KEY).status_code == 200
    job = wait_finished(client)
    assert job["text"] == "要点を 1 件作りました。索引を作りました（3 件）。" and not job["warn"]
    assert theses.get(first.id).summary == "要点（1）" and len(engine.seen) == 1
    status = client.get("/api/admin/build").json()
    assert status["index_state"] == "fresh" and status["indexed"] == 3
    assert client.get("/api/admin/todo").json() == []
    # 検索に使う項目が変わると、索引は古くなる
    theses.update(first.id, {"title": "題を変えた"})
    assert client.get("/api/admin/build").json()["index_state"] == "stale"


def test_failure_is_reported_without_the_ai_message(tmp_path, caplog):
    client, theses = make(tmp_path, SummaryEngine(fail=True))
    theses.insert(make_fields("一つ目", summary=""), ThesisStatus.APPROVED)
    client.post("/api/admin/build/summaries", headers=KEY)
    job = wait_finished(client)
    assert job["warn"] and "dummy-test-key" not in str(job["text"])
    assert "dummy-test-key" not in caplog.text


@pytest.mark.parametrize("path", ["build", "todo"])
def test_needs_login(tmp_path, path):
    client, _ = make(tmp_path, SummaryEngine())
    client.post("/api/admin/logout")
    assert client.get(f"/api/admin/{path}").status_code == 401
    assert client.post("/api/admin/build/index", headers=KEY).status_code == 401
