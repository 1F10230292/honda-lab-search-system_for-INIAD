from fastapi.testclient import TestClient

from app.config import DataPaths
from app.main import create_app
from tests.fake_ai import fake_embedder, scripted_engine

ACCOUNT = {"admin_id": "teacher", "password": "test-password-1"}


def make_app(tmp_path):
    engine = scripted_engine({"kind": "cards", "thesis_ids": []})
    return create_app(DataPaths(tmp_path), engine, fake_embedder, saved_key=lambda: "", shared=True)


def client_from(app, host="127.0.0.1"):
    return TestClient(app, client=(host, 50000))


def test_first_setup_only_from_this_pc(tmp_path):
    app = make_app(tmp_path)
    remote, local = client_from(app, "192.168.1.20"), client_from(app)
    assert remote.get("/api/admin/me").json()["can_setup"] is False
    assert remote.post("/api/admin/setup", json=ACCOUNT).status_code == 403
    assert local.get("/api/admin/me").json() == {
        "setup_needed": True,
        "can_setup": True,
        "logged_in": False,
        "admin_id": "",
        "font": "大",
        "shared": True,
    }
    assert local.post("/api/admin/setup", json={**ACCOUNT, "password": "short"}).status_code == 400
    assert local.post("/api/admin/setup", json=ACCOUNT).status_code == 200
    assert local.get("/api/admin/me").json()["logged_in"] is True
    # 2 回目の設定はできない
    assert local.post("/api/admin/setup", json=ACCOUNT).status_code == 409
    # パスワードそのものは、保存されていない
    saved = app.state.admin_auth.settings.get("admin_password")
    assert ACCOUNT["password"] not in saved and saved.startswith("scrypt$")


def test_login_logout_and_cookie(tmp_path):
    app = make_app(tmp_path)
    client_from(app).post("/api/admin/setup", json=ACCOUNT)
    client = client_from(app, "192.168.1.20")
    assert client.get("/api/admin/me").json()["logged_in"] is False
    response = client.post("/api/admin/login", json=ACCOUNT)
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "max-age=28800" in cookie
    me = client.get("/api/admin/me").json()
    assert me["logged_in"] is True and me["admin_id"] == "teacher"
    client.post("/api/admin/logout")
    assert client.get("/api/admin/me").json()["logged_in"] is False


def test_five_wrong_passwords_lock_that_client(tmp_path):
    app = make_app(tmp_path)
    client_from(app).post("/api/admin/setup", json=ACCOUNT)
    attacker, other = client_from(app, "192.168.1.66"), client_from(app, "192.168.1.20")
    wrong = {**ACCOUNT, "password": "wrong-password"}
    for _ in range(5):
        assert attacker.post("/api/admin/login", json=wrong).status_code == 401
    # 正しいパスワードでも、5 分のあいだは受け付けない。ほかの通信元は、ふつうに入れる
    locked = attacker.post("/api/admin/login", json=ACCOUNT)
    assert locked.status_code == 401 and "5 分" in locked.json()["detail"]
    assert other.post("/api/admin/login", json=ACCOUNT).status_code == 200


def test_posts_from_other_sites_are_refused(tmp_path):
    app = make_app(tmp_path)
    client = client_from(app)
    headers = {"Origin": "http://evil.example"}
    assert client.post("/api/admin/setup", json=ACCOUNT, headers=headers).status_code == 403


def test_admin_routes_need_login(tmp_path):
    app = make_app(tmp_path)
    client = client_from(app)
    assert client.post("/api/admin/settings/font", json={"font": "特大"}).status_code == 401
    client.post("/api/admin/setup", json=ACCOUNT)
    assert client.post("/api/admin/settings/font", json={"font": "特大"}).status_code == 200
    assert client.get("/api/admin/me").json()["font"] == "特大"
    assert client.post("/api/admin/settings/font", json={"font": "巨大"}).status_code == 422
