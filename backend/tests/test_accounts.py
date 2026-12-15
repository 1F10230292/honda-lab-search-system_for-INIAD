"""学生のアカウント、ログイン必須、会話の履歴（F-S70〜F-S73、F-A80）。"""

from fastapi.testclient import TestClient

from app.config import DataPaths
from app.main import create_app
from app.schemas.thesis import ThesisStatus
from tests.factories import FAKE_STUDENT_ID, make_fields
from tests.fake_ai import fake_embedder, scripted_engine
from tests.student_login import PASSWORD, sign_in

KEY = {"X-Api-Key": "test-key-not-real"}
ADMIN = {"admin_id": "teacher", "password": "admin-password-1"}


def make_app(tmp_path, count=2):
    engine = scripted_engine({"kind": "cards", "thesis_ids": ["T001", "T002"]})
    app = create_app(DataPaths(tmp_path), engine, fake_embedder, saved_key=lambda: "", shared=True)
    for number in range(1, count + 1):
        app.state.ask_context.theses.insert(
            make_fields(f"画像認識の研究 その{number}"), ThesisStatus.APPROVED
        )
    return app


def ask(client, conversation="conv-0001", text="画像認識"):
    body = {"conversation_id": conversation, "message": text, "history": []}
    return client.post("/api/ask", json=body, headers=KEY)


def test_nothing_is_served_without_login(tmp_path):
    client = TestClient(make_app(tmp_path))
    assert ask(client).status_code == 401
    assert client.get("/api/papers/T001").status_code == 401
    assert client.get("/api/papers/T001/download").status_code == 401
    assert client.get("/api/history").status_code == 401
    body = {"conversation_id": "conv-0001", "thesis_id": "T001", "question": "手法は？"}
    assert client.post("/api/paper_chat", json=body, headers=KEY).status_code == 401
    assert client.get("/api/account/me").json() == {"logged_in": False, "login_id": ""}


def test_signup_rules_and_password_is_not_stored(tmp_path):
    app = make_app(tmp_path)
    client = TestClient(app)

    def signup(login_id, password=PASSWORD):
        return client.post("/api/account/signup", json={"login_id": login_id, "password": password})

    assert signup("ab").status_code == 400
    assert signup("日本語の名前").status_code == 400
    assert signup("tester", "short").status_code == 400
    # 学籍番号の形の ID は、作らせない（管理画面の一覧に出るため）
    assert signup(FAKE_STUDENT_ID).status_code == 400
    assert signup("tester").status_code == 200
    assert client.get("/api/account/me").json() == {"logged_in": True, "login_id": "tester"}
    assert (
        "httponly"
        in client.post("/api/account/login", json={"login_id": "tester", "password": PASSWORD})
        .headers["set-cookie"]
        .lower()
    )
    assert signup("TESTER").status_code == 400  # 大文字と小文字だけが違う ID は、同じとみなす
    saved = app.state.student_auth.users.find("tester")[1]
    assert PASSWORD not in saved and saved.startswith("scrypt$")
    database = (tmp_path / "theses.db").read_bytes() if (tmp_path / "theses.db").exists() else b""
    assert PASSWORD.encode() not in database


def test_wrong_password_locks_out_and_login_survives_restart(tmp_path):
    app = make_app(tmp_path)
    client = sign_in(TestClient(app))
    token = client.cookies.get("thesis_student")
    other = TestClient(app, client=("192.168.1.30", 50000))
    wrong = {"login_id": "tester", "password": "wrong-password"}
    for _ in range(5):
        assert other.post("/api/account/login", json=wrong).status_code == 401
    right = {"login_id": "tester", "password": PASSWORD}
    assert "5 分" in other.post("/api/account/login", json=right).json()["detail"]
    # サーバーを起動し直しても、ログインは切れない（合言葉は、元に戻せない形で保存してある）
    restarted = TestClient(make_app(tmp_path, count=0))
    restarted.cookies.set("thesis_student", token)
    assert restarted.get("/api/account/me").json()["logged_in"] is True
    assert token.encode() not in app.state.data_paths.database.read_bytes()
    assert client.post("/api/account/logout").status_code == 200
    assert restarted.get("/api/account/me").json()["logged_in"] is False


def test_history_is_saved_and_only_the_owner_sees_it(tmp_path):
    app = make_app(tmp_path)
    alice, bob = sign_in(TestClient(app), "alice"), sign_in(TestClient(app), "bob")
    assert ask(alice).status_code == 200
    assert ask(alice, text="続きの質問").status_code == 200
    assert ask(alice, "conv-0002", "別の相談").status_code == 200
    listed = alice.get("/api/history").json()
    assert [(c["id"], c["title"], c["turns"]) for c in listed] == [
        ("conv-0002", "別の相談", 1),
        ("conv-0001", "画像認識", 2),
    ]
    detail = alice.get("/api/history/conv-0001").json()
    assert [turn["question"] for turn in detail["turns"]] == ["画像認識", "続きの質問"]
    assert [card["thesis"]["id"] for card in detail["turns"][0]["cards"]] == ["T001", "T002"]
    assert FAKE_STUDENT_ID not in alice.get("/api/history/conv-0001").text
    # ほかの人には、見えない・消せない・続きを足せない
    assert bob.get("/api/history").json() == []
    assert bob.get("/api/history/conv-0001").status_code == 404
    assert bob.delete("/api/history/conv-0001").status_code == 404
    assert ask(bob, "conv-0001", "割り込み").status_code == 200
    assert len(alice.get("/api/history/conv-0001").json()["turns"]) == 2
    assert bob.get("/api/history").json() == []
    assert alice.delete("/api/history/conv-0002").status_code == 200
    assert alice.delete("/api/history").status_code == 200
    assert alice.get("/api/history").json() == []


def test_resumed_history_hides_what_is_no_longer_public(tmp_path):
    app = make_app(tmp_path)
    client = sign_in(TestClient(app))
    ask(client)
    theses = app.state.ask_context.theses
    theses.update("T001", {"restricted": True})
    theses.update("T002", {"status": ThesisStatus.REJECTED.value})
    cards = client.get("/api/history/conv-0001").json()["turns"][0]["cards"]
    # 確認が必要になった卒論は、リンクを返さない。検索から外した卒論は、出さない
    assert [card["thesis"]["id"] for card in cards] == ["T001"]
    assert cards[0]["thesis"]["folder_url"] is None and cards[0]["has_paper"] is False


def test_admin_can_reset_and_delete_but_not_read(tmp_path):
    app = make_app(tmp_path)
    student = sign_in(TestClient(app))
    ask(student)
    admin = TestClient(app, client=("127.0.0.1", 50000))
    assert admin.get("/api/admin/users").status_code == 401
    assert admin.post("/api/admin/setup", json=ADMIN).status_code == 200
    rows = admin.get("/api/admin/users").json()
    assert [(row["login_id"], row["conversations"]) for row in rows] == [("tester", 1)]
    assert set(rows[0]) == {"id", "login_id", "created_at", "conversations"}
    temporary = admin.post(f"/api/admin/users/{rows[0]['id']}/reset").json()["password"]
    # 仮のパスワードを出すと、前のログインは切れる。本人が、新しいパスワードに変えられる
    assert student.get("/api/history").status_code == 401
    login = {"login_id": "tester", "password": temporary}
    assert student.post("/api/account/login", json=login).status_code == 200
    change = {"current": temporary, "new_password": "new-password-22"}
    assert student.post("/api/account/password", json=change).status_code == 200
    assert student.get("/api/history").json()[0]["turns"] == 1
    assert admin.delete(f"/api/admin/users/{rows[0]['id']}").status_code == 200
    assert student.get("/api/account/me").json()["logged_in"] is False
    assert admin.get("/api/admin/users").json() == []


def test_history_is_deleted_30_days_after_the_last_turn(tmp_path):
    from datetime import datetime, timedelta

    app = make_app(tmp_path)
    alice = sign_in(TestClient(app), "alice")
    assert ask(alice).status_code == 200
    history, later = app.state.history, datetime.now() + timedelta(days=29)
    assert history.expire(later) == 0
    assert len(alice.get("/api/history").json()) == 1
    assert history.expire(later + timedelta(days=2)) == 1
    assert alice.get("/api/history").json() == []
    assert alice.get("/api/history/conv-0001").status_code == 404
    # 研究用の利用記録は、消さない
    assert (tmp_path / "logs").exists() and any((tmp_path / "logs").iterdir())


def test_history_is_cleaned_when_the_server_starts(tmp_path):
    app = make_app(tmp_path)
    with TestClient(app) as client:
        assert ask(sign_in(client, "alice")).status_code == 200
        assert len(client.get("/api/history").json()) == 1  # 新しい会話は、起動時の掃除で消えない
