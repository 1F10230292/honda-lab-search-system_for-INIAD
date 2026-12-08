import pytest
from fastapi.testclient import TestClient

from app.agents.engine import PydanticAiEngine
from app.config import DEFAULT_CHAT_MODEL, DataPaths
from app.main import create_app
from tests.fake_ai import fake_embedder

ACCOUNT = {"admin_id": "teacher", "password": "test-password-1"}
KEY = {"X-Api-Key": "dummy-test-key"}


class CheckEngine(PydanticAiEngine):
    async def check(self, api_key, model_name):
        if model_name == "broken":
            raise RuntimeError("dummy-test-key は使えません")


async def fake_models(api_key: str) -> list[str]:
    return ["gpt-a", "gpt-b"]


@pytest.fixture
def setup(tmp_path):
    app = create_app(
        DataPaths(tmp_path), CheckEngine(), fake_embedder, saved_key=lambda: "", shared=True
    )
    app.state.model_lister = fake_models
    client = TestClient(app, client=("127.0.0.1", 50000))
    assert client.post("/api/admin/setup", json=ACCOUNT).status_code == 200
    return client, app, tmp_path


def test_settings_show_model_and_storage_paths(setup):
    client, _, tmp_path = setup
    view = client.get("/api/admin/settings").json()
    assert view["model"] == DEFAULT_CHAT_MODEL and view["admin_id"] == "teacher"
    assert view["paths"]["database"] == str((tmp_path / "theses.db").resolve())


def test_model_list_test_switch_and_reset(setup):
    client, app, _ = setup
    assert client.get("/api/admin/models").status_code == 400
    assert client.get("/api/admin/models", headers=KEY).json() == ["gpt-a", "gpt-b"]
    good = client.post("/api/admin/models/test", json={"model": "gpt-a"}, headers=KEY).json()
    assert good == {"ok": True, "text": "gpt-a につながりました。"}
    bad = client.post("/api/admin/models/test", json={"model": "broken"}, headers=KEY).json()
    assert bad["ok"] is False and "dummy-test-key" not in bad["text"]
    assert client.post("/api/admin/settings/model", json={"model": "bad name!"}).status_code == 422
    client.post("/api/admin/settings/model", json={"model": "gpt-b"})
    assert app.state.ask_context.model_name() == "gpt-b"
    client.post("/api/admin/settings/model", json={"model": ""})
    assert app.state.ask_context.model_name() == DEFAULT_CHAT_MODEL


def test_account_change_needs_the_current_password_and_ends_other_sessions(setup):
    client, app, _ = setup
    other = TestClient(app, client=("127.0.0.1", 50001))
    assert other.post("/api/admin/login", json=ACCOUNT).status_code == 200
    path = "/api/admin/settings/account"
    wrong = {"current_password": "wrong-password", "admin_id": "new", "new_password": "x" * 12}
    assert client.post(path, json=wrong).status_code == 400
    # ID だけ変えるときは、ほかの場所のログインは切らない
    only_id = {"current_password": ACCOUNT["password"], "admin_id": "boss"}
    assert client.post(path, json=only_id).status_code == 200
    assert other.get("/api/admin/settings").json()["admin_id"] == "boss"
    short = {**only_id, "new_password": "short"}
    assert client.post(path, json=short).status_code == 400
    changed = {**only_id, "new_password": "new-password-22"}
    assert client.post(path, json=changed).status_code == 200
    assert client.get("/api/admin/settings").status_code == 200
    assert other.get("/api/admin/settings").status_code == 401
    assert other.post("/api/admin/login", json=ACCOUNT).status_code == 401
    new_login = {"admin_id": "boss", "password": "new-password-22"}
    assert other.post("/api/admin/login", json=new_login).status_code == 200


def test_needs_login(setup):
    client, _, _ = setup
    client.post("/api/admin/logout")
    assert client.get("/api/admin/settings").status_code == 401
    assert client.get("/api/admin/models", headers=KEY).status_code == 401
    assert client.post("/api/admin/settings/model", json={"model": "x"}).status_code == 401
