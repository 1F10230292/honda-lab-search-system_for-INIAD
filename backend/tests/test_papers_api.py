from concurrent.futures import ThreadPoolExecutor

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.config import DataPaths
from app.main import create_app
from app.schemas.thesis import ThesisStatus
from app.services.pdf_check import PaperError, check_pdf
from tests.factories import FAKE_STUDENT_ID, make_fields
from tests.fake_ai import fake_embedder, scripted_engine
from tests.student_login import sign_in


def make_pdf(pages=3) -> bytes:
    document = pymupdf.open()
    for number in range(pages):
        document.new_page().insert_text((72, 72), f"page {number + 1}")
    return document.tobytes()


@pytest.fixture
def setup(tmp_path):
    engine = scripted_engine({"kind": "cards", "thesis_ids": []})
    app = create_app(DataPaths(tmp_path), engine, fake_embedder, ThreadPoolExecutor(1))
    theses = app.state.ask_context.theses
    open_thesis = theses.insert(make_fields("公開の卒論"), ThesisStatus.APPROVED)
    restricted = theses.insert(
        make_fields("確認が必要な卒論", restricted=True), ThesisStatus.APPROVED
    )
    pending = theses.insert(make_fields("承認待ちの卒論"), ThesisStatus.PENDING)
    for thesis in (open_thesis, restricted, pending):
        app.state.papers.save(thesis, make_pdf())
    return sign_in(TestClient(app)), app, open_thesis, restricted, pending


def test_open_paper_can_be_read_and_downloaded(setup):
    client, _, thesis, _, _ = setup
    assert client.get(f"/api/papers/{thesis.id}").json() == {
        "thesis_id": "T001",
        "title": "公開の卒論",
        "pages": 3,
    }
    page = client.get(f"/api/papers/{thesis.id}/pages/1")
    assert page.status_code == 200 and page.headers["content-type"] == "image/png"
    assert "page 2" in client.get(f"/api/papers/{thesis.id}/text?page=2").json()["text"]
    download = client.get(f"/api/papers/{thesis.id}/download")
    assert download.content.startswith(b"%PDF-")
    assert FAKE_STUDENT_ID not in download.headers["content-disposition"]
    assert client.get(f"/api/papers/{thesis.id}/pages/9").status_code == 404


def test_restricted_and_unpublished_papers_are_never_served(setup):
    client, _, _, restricted, pending = setup
    for thesis in (restricted, pending):
        for path in ("", "/pages/1", "/text?page=1", "/download"):
            assert client.get(f"/api/papers/{thesis.id}{path}").status_code == 404
    assert client.get("/api/papers/T999/download").status_code == 404
    assert client.get("/api/papers/..%2Fx/download").status_code == 404


def test_file_of_another_thesis_is_not_served(setup):
    client, app, thesis, _, _ = setup
    # データベースを別の時点に戻したのと同じ状況：番号は同じだが、別の人の卒論になっている
    app.state.ask_context.theses.update(thesis.id, {"student_id": "s9z000000000"})
    assert client.get(f"/api/papers/{thesis.id}/download").status_code == 404


def test_only_real_pdf_is_accepted():
    assert check_pdf(make_pdf(2)) == 2
    for bad in (b"not a pdf", b"%PDF-broken"):
        with pytest.raises(PaperError):
            check_pdf(bad)


def test_orphans_and_delete(setup):
    _, app, thesis, _, _ = setup
    app.state.ask_context.theses.delete([thesis.id])
    assert app.state.papers.orphan_ids() == [thesis.id]
    assert app.state.papers.delete(thesis.id) and app.state.papers.orphan_ids() == []


def test_responses_carry_headers_that_prevent_leaks(setup):
    client, _, thesis, _, _ = setup
    info = client.get(f"/api/papers/{thesis.id}")
    assert info.headers["cache-control"] == "no-store"
    assert info.headers["x-content-type-options"] == "nosniff"
    assert info.headers["referrer-policy"] == "no-referrer"
    assert info.headers["x-frame-options"] == "DENY"
    # ページの画像は、入口が決めた短い時間だけ、そのブラウザに覚えさせる
    page = client.get(f"/api/papers/{thesis.id}/pages/1")
    assert page.headers["cache-control"] == "private, max-age=300"
    assert client.get("/api/admin/theses").headers["cache-control"] == "no-store"
