from fastapi.testclient import TestClient

from app.config import DataPaths
from app.main import create_app
from tests.fake_ai import RecordingEngine, fake_embedder, scripted_engine
from tests.student_login import sign_in

SAVED = "saved-key-for-test"


class KeySpy(RecordingEngine):
    """AI に渡ったキーを覚えておく。"""

    def __init__(self, inner: RecordingEngine, keys: list[str]) -> None:
        super().__init__(inner._build, inner.seen_prompts)
        self.keys = keys

    async def answer(self, api_key, model_name, question, history, search):
        self.keys.append(api_key)
        return await super().answer(api_key, model_name, question, history, search)


def make_client(tmp_path, shared: bool, host: str):
    keys: list[str] = []
    engine = KeySpy(scripted_engine({"kind": "text", "text": "ありません。"}), keys)
    app = create_app(
        DataPaths(tmp_path), engine, fake_embedder, saved_key=lambda: SAVED, shared=shared
    )
    return sign_in(TestClient(app, client=(host, 50000))), keys


def ask(client, headers=None):
    body = {"conversation_id": "conv-0001", "message": "画像認識", "history": []}
    return client.post("/api/ask", json=body, headers=headers or {})


def test_saved_key_is_used_only_from_this_pc(tmp_path):
    client, keys = make_client(tmp_path, shared=False, host="127.0.0.1")
    config = client.get("/api/config")
    assert config.json()["stored_key_available"] is True and SAVED not in config.text
    assert SAVED not in ask(client).text and keys == [SAVED]


def test_other_pcs_never_get_the_saved_key(tmp_path):
    client, keys = make_client(tmp_path, shared=False, host="192.168.1.20")
    assert client.get("/api/config").json()["stored_key_available"] is False
    # 送り主を偽るヘッダーを付けても、使わせない
    ask(client, {"X-Forwarded-For": "127.0.0.1", "X-Real-IP": "127.0.0.1"})
    assert keys == []


def test_shared_mode_never_uses_the_saved_key(tmp_path):
    client, keys = make_client(tmp_path, shared=True, host="127.0.0.1")
    assert client.get("/api/config").json()["stored_key_available"] is False
    ask(client)
    assert keys == []


def test_own_key_and_keyless_take_priority(tmp_path):
    client, keys = make_client(tmp_path, shared=False, host="127.0.0.1")
    ask(client, {"X-Api-Key": "own-test-key"})
    ask(client, {"X-Keyless": "1"})
    assert keys == ["own-test-key"]
