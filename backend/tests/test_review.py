import pytest
from fastapi.testclient import TestClient

from app.config import DataPaths
from app.main import create_app
from app.schemas.thesis import ThesisStatus
from tests.factories import FAKE_STUDENT_ID, make_fields
from tests.fake_ai import fake_embedder
from tests.test_build import SummaryEngine

ACCOUNT = {"admin_id": "teacher", "password": "test-password-1"}
KEY = {"X-Api-Key": "dummy-test-key"}


@pytest.fixture
def setup(tmp_path):
    app = create_app(
        DataPaths(tmp_path), SummaryEngine(), fake_embedder, saved_key=lambda: "", shared=True
    )
    theses = app.state.ask_context.theses
    theses.insert(make_fields("量子計算の研究"), ThesisStatus.APPROVED)
    waiting = theses.insert(
        make_fields("量子計算の研究と応用", folder_url="", summary=""), ThesisStatus.PENDING
    )
    client = TestClient(app, client=("127.0.0.1", 50000))
    assert client.post("/api/admin/setup", json=ACCOUNT).status_code == 200
    return client, theses, waiting


def test_pending_list_shows_checks_and_student_id(setup):
    client, _, waiting = setup
    listing = client.get("/api/admin/pending").json()
    assert [item["id"] for item in listing["pending"]] == [waiting.id]
    item = listing["pending"][0]
    assert item["student_id"] == FAKE_STUDENT_ID
    checks = " ".join(item["checks"])
    assert "フォルダ URL がありません" in checks and "タイトルが似ています" in checks
    assert "要点がありません" in checks


def test_approve_reject_and_restore(setup):
    client, theses, waiting = setup
    path = f"/api/admin/theses/{waiting.id}/review"
    assert client.post(path, json={"action": "reject", "note": " 重複 "}).status_code == 200
    rejected = client.get("/api/admin/pending").json()["rejected"]
    assert rejected == [{"id": waiting.id, "title": waiting.title, "review_note": "重複"}]
    # 差し戻した卒論は、そのままでは承認できない
    assert client.post(path, json={"action": "approve"}).status_code == 409
    assert client.post(path, json={"action": "restore"}).status_code == 200
    assert client.post(path, json={"action": "approve"}).status_code == 200
    assert theses.get(waiting.id).status is ThesisStatus.APPROVED
    assert (
        client.post("/api/admin/theses/T999/review", json={"action": "approve"}).status_code == 409
    )


def test_summary_draft_needs_key_and_pending(setup):
    client, theses, waiting = setup
    path = f"/api/admin/theses/{waiting.id}/summarize"
    assert client.post(path).status_code == 400
    assert client.post(path, headers=KEY).status_code == 200
    assert theses.get(waiting.id).summary == "要点（1）"
    assert client.post("/api/admin/theses/T001/summarize", headers=KEY).status_code == 404


def test_needs_login(setup):
    client, _, waiting = setup
    client.post("/api/admin/logout")
    assert client.get("/api/admin/pending").status_code == 401
    path = f"/api/admin/theses/{waiting.id}/review"
    assert client.post(path, json={"action": "approve"}).status_code == 401
