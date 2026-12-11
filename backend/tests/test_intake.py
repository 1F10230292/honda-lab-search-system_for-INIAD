import time

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.config import DataPaths
from app.main import create_app
from app.schemas.thesis import ThesisStatus
from app.services.csv_rows import CsvError, read_csv
from tests.factories import FAKE_STUDENT_ID, make_fields
from tests.fake_ai import fake_embedder, scripted_engine
from tests.student_login import sign_in

ACCOUNT = {"admin_id": "teacher", "password": "test-password-1"}
DRIVE = "https://drive.google.com/drive/folders/x"
HEADER = "#,sid,name-j,title-j,title-e,abstract-j,abstract-e,url\n"
CSV = (
    HEADER
    + f'{FAKE_STUDENT_ID},{FAKE_STUDENT_ID},だれか,量子計算の研究,Quantum,"一行目\n二行目",,{DRIVE}\n'
    + "s9z999999998,s9z999999998,だれか,水田の生育診断,Paddy growth diagnosis,概要,,\n"
)


def pdf_with(text: str) -> bytes:
    document = pymupdf.open()
    document.new_page()
    document[0].insert_text((72, 72), text)
    data: bytes = document.tobytes()
    document.close()
    return data


@pytest.fixture
def setup(tmp_path):
    engine = scripted_engine({"kind": "cards", "thesis_ids": []})
    app = create_app(DataPaths(tmp_path), engine, fake_embedder, saved_key=lambda: "", shared=True)
    client = TestClient(app, client=("127.0.0.1", 50000))
    sign_in(client)
    assert client.post("/api/admin/setup", json=ACCOUNT).status_code == 200
    return client, app


def wait_done(client) -> dict[str, object]:
    for _ in range(100):
        job = client.get("/api/admin/intake").json()["job"]
        if job and job["done"]:
            return job
        time.sleep(0.05)
    raise AssertionError("公開が終わらない")


def edits_of(view: dict[str, list[dict[str, object]]]) -> list[dict[str, object]]:
    names = ("title", "folder_url", "restricted", "abstract", "summary")
    return [{name: row[name] for name in names} for row in view["rows"]]


def test_csv_keeps_only_needed_columns():
    content = read_csv(CSV.encode("cp932"))
    assert [row.title for row in content.rows] == ["量子計算の研究", "水田の生育診断"]
    assert content.rows[0].abstract == "一行目二行目" and content.ignored_count == 1
    assert "だれか" not in content.model_dump_json()
    with pytest.raises(CsvError):
        read_csv(b"a,b\n1,2\n")


def test_needs_login(setup):
    client, _ = setup
    client.post("/api/admin/logout")
    assert client.get("/api/admin/intake").status_code == 401
    assert client.post("/api/admin/intake/csv", content=CSV.encode()).status_code == 401


def test_student_ids_only_in_the_url_check_and_the_match_list(setup):
    client, _ = setup
    view = client.post("/api/admin/intake/csv?name=a.csv", content=CSV.encode()).json()
    assert [row["action"] for row in view["rows"]] == ["new", "new"]
    assert FAKE_STUDENT_ID not in str(view["rows"]).lower() and "だれか" not in str(view)
    # フォルダ URL が無い 2 行目だけ、学籍番号と # が付く
    assert [issue["index"] for issue in view["url_issues"]] == [1]
    assert view["url_issues"][0]["csv_no"] == "s9z999999998"


def test_publish_matches_pdfs_and_reimport_only_updates(setup):
    client, app = setup
    theses = app.state.ask_context.theses
    view = client.post("/api/admin/intake/csv?name=a.csv", content=CSV.encode()).json()
    edits = edits_of(view)
    edits[1]["folder_url"] = "ftp://x"
    assert client.post("/api/admin/intake/edits", json={"edits": edits}).status_code == 400
    edits[1].update(folder_url=DRIVE, restricted=True, summary="直した要点")
    saved = client.post("/api/admin/intake/edits", json={"edits": edits}).json()
    assert saved["url_issues"] == [] and saved["rows"][1]["summary"] == "直した要点"
    # 1 つは名前が # と同じ、もう 1 つは論文の中のタイトルで見つかる
    for name, data in (
        (f"{FAKE_STUDENT_ID}.pdf", pdf_with("x")),
        ("b.pdf", pdf_with("Paddy Growth Diagnosis")),
    ):
        assert client.post(f"/api/admin/stash/intake?name={name}", content=data).status_code == 200
    assert client.post("/api/admin/stash/intake?name=a.txt", content=b"x").status_code == 400
    match = client.post("/api/admin/intake/match").json()
    assert [file["auto"] for file in match["files"]] == ["R0", "R1"]
    assert match["targets"][0]["student_id"].lower() == FAKE_STUDENT_ID
    assert theses.list_by_status(None) == []  # 公開するまで、データベースには書かない
    picks = {str(file["key"]): file["auto"] for file in match["files"]}
    same = {key: "R0" for key in picks}
    assert client.post("/api/admin/intake/publish", json={"picks": same}).status_code == 400
    assert client.post("/api/admin/intake/publish", json={"picks": picks}).status_code == 200
    job = wait_done(client)
    assert "追加 2 件・更新 0 件" in job["text"] and "2 件登録" in job["text"] and not job["warn"]
    stored = theses.list_by_status(ThesisStatus.APPROVED)
    assert [t.title for t in stored] == ["量子計算の研究", "水田の生育診断"]
    assert stored[1].restricted and stored[1].summary == "直した要点"
    assert client.get(f"/api/papers/{stored[0].id}").status_code == 200
    assert client.get("/api/admin/intake").json()["csv"] is None
    # 同じ CSV をもう一度：すべて更新になり、増えない。直した内容は残る
    again = client.post("/api/admin/intake/csv?name=a.csv", content=CSV.encode()).json()
    assert [row["action"] for row in again["rows"]] == ["update", "update"]
    assert again["rows"][1]["folder_url"] == DRIVE and again["rows"][0]["has_paper"]
    client.post("/api/admin/intake/publish", json={"picks": {}})
    assert "追加 0 件・更新 2 件" in wait_done(client)["text"]
    assert len(theses.list_by_status(None)) == 2


def test_similar_title_can_be_marked_as_another_thesis(setup):
    client, app = setup
    app.state.ask_context.theses.insert(
        make_fields("量子計算の研究と応用", student_id="", csv_no=""), ThesisStatus.APPROVED
    )
    view = client.post("/api/admin/intake/csv", content=CSV.encode()).json()
    assert view["rows"][0]["action"] == "update" and view["similar"][0]["same"] is True
    body = {"mark": view["similar"][0]["mark"], "same": False}
    changed = client.post("/api/admin/intake/similar", json=body).json()
    assert changed["rows"][0]["action"] == "new" and changed["similar"][0]["same"] is False


def test_bulk_papers_for_the_data_tab(setup):
    client, app = setup
    theses = app.state.ask_context.theses
    first = theses.insert(make_fields("量子計算の研究"), ThesisStatus.APPROVED)
    client.post(f"/api/admin/stash/data?name={FAKE_STUDENT_ID}.pdf", content=pdf_with("x"))
    match = client.post("/api/admin/papers-batch/match").json()
    assert match["files"][0]["auto"] == first.id
    picks = {str(match["files"][0]["key"]): first.id}
    result = client.post("/api/admin/papers-batch/save", json={"picks": picks}).json()
    assert "1 件登録" in result["text"] and result["warn"] is False
    assert app.state.papers.files.stamp(first.id) is not None
    assert client.post("/api/admin/papers-batch/save", json={"picks": picks}).status_code == 400
