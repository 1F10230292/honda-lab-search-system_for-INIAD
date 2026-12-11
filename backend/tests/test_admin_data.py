import pytest
from fastapi.testclient import TestClient

from app.config import DataPaths
from app.main import create_app
from app.schemas.thesis import ThesisStatus
from tests.factories import FAKE_STUDENT_ID, make_fields
from tests.fake_ai import fake_embedder, scripted_engine
from tests.student_login import sign_in
from tests.test_papers_api import make_pdf

ACCOUNT = {"admin_id": "teacher", "password": "test-password-1"}


@pytest.fixture
def setup(tmp_path):
    engine = scripted_engine({"kind": "cards", "thesis_ids": []})
    app = create_app(DataPaths(tmp_path), engine, fake_embedder, saved_key=lambda: "", shared=True)
    theses = app.state.ask_context.theses
    first = theses.insert(make_fields("=公開の卒論"), ThesisStatus.APPROVED)
    second = theses.insert(
        make_fields("もう 1 つ", summary="", folder_url=""), ThesisStatus.APPROVED
    )
    theses.insert(make_fields("承認待ち"), ThesisStatus.PENDING)
    client = TestClient(app, client=("127.0.0.1", 50000))
    sign_in(client)
    return client, app, first, second


def login(client):
    assert client.post("/api/admin/setup", json=ACCOUNT).status_code == 200


def test_nothing_is_returned_or_changed_without_login(setup):
    client, app, first, _ = setup
    for path in ("overview", "theses", f"theses/{first.id}", "export.csv"):
        assert client.get(f"/api/admin/{path}").status_code == 401
    posts = (f"theses/{first.id}", f"theses/{first.id}/unpublish", "theses/delete")
    for path in posts:
        assert client.post(f"/api/admin/{path}", json={"ids": [first.id]}).status_code == 401
    assert client.post(f"/api/admin/papers/{first.id}", content=make_pdf()).status_code == 401
    assert app.state.ask_context.theses.get(first.id).status is ThesisStatus.APPROVED


def test_overview_list_and_export_never_show_student_ids(setup):
    client, _, first, _ = setup
    login(client)
    assert client.get("/api/admin/overview").json() == {
        "searchable": 2,
        "with_abstract": 2,
        "with_summary": 1,
        "with_url": 1,
        "pending": 1,
        "rejected": 0,
        "orphan_papers": [],
    }
    listed = client.get("/api/admin/theses")
    assert len(listed.json()) == 3 and "student_id" not in listed.json()[0]
    exported = client.get("/api/admin/export.csv").text
    detail = client.get(f"/api/admin/theses/{first.id}").text
    for text in (listed.text, exported, detail):
        assert FAKE_STUDENT_ID not in text
    # 承認待ちは書き出さない。式に見えるタイトルは、式として実行されない形にする
    assert exported.count("\r\n") == 3 and "'=公開の卒論" in exported


def test_edit_unpublish_and_delete(setup):
    client, app, first, second = setup
    login(client)
    edited = client.post(
        f"/api/admin/theses/{first.id}", json={"title": " 新しい題 ", "restricted": True}
    )
    assert edited.json()["title"] == "新しい題" and edited.json()["restricted"] is True
    bad = client.post(f"/api/admin/theses/{first.id}", json={"folder_url": "javascript:alert(1)"})
    assert bad.status_code == 400
    assert client.post(f"/api/admin/theses/{first.id}", json={"student_id": "x"}).json()["title"]
    assert app.state.ask_context.theses.get(first.id).student_id == FAKE_STUDENT_ID
    assert client.post(f"/api/admin/theses/{second.id}/unpublish").status_code == 200
    assert app.state.ask_context.theses.get(second.id).status is ThesisStatus.PENDING
    assert client.post("/api/admin/theses/T999/unpublish").status_code == 404


def test_paper_upload_replace_delete_and_orphans(setup):
    client, app, first, second = setup
    login(client)
    assert client.post(f"/api/admin/papers/{first.id}", content=b"not a pdf").status_code == 400
    assert client.post(f"/api/admin/papers/{first.id}", content=make_pdf(4)).json() == {"pages": 4}
    paper = client.get(f"/api/admin/theses/{first.id}").json()["paper"]
    assert paper["pages"] == 4 and paper["needs_reupload"] is False
    assert client.get(f"/api/papers/{first.id}").status_code == 200
    # 卒論を消すと、論文ファイルも消える
    client.post(f"/api/admin/papers/{second.id}", content=make_pdf())
    result = client.post("/api/admin/theses/delete", json={"ids": [second.id]}).json()
    assert result == {"deleted": 1, "files_left": []}
    assert app.state.papers.files.stamp(second.id) is None
    # 卒論の無い番号のファイルは知らせ、消せる。卒論のあるファイルは、この入口では消えない
    app.state.papers.files.save("T777", make_pdf())
    assert client.get("/api/admin/overview").json()["orphan_papers"] == ["T777"]
    body = {"ids": ["T777", first.id]}
    assert client.post("/api/admin/papers/orphans/delete", json=body).json()["deleted"] == 1
    assert app.state.papers.files.stamp(first.id) is not None
    assert client.post(f"/api/admin/papers/{first.id}/delete").status_code == 200
    assert client.get(f"/api/papers/{first.id}").status_code == 404
