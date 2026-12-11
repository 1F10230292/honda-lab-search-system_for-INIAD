"""テストで、学生としてログインする。ID もパスワードも、テスト用の作り物。"""

from fastapi.testclient import TestClient

PASSWORD = "test-password-1"


def sign_in(client: TestClient, login_id: str = "tester") -> TestClient:
    body = {"login_id": login_id, "password": PASSWORD}
    assert client.post("/api/account/signup", json=body).status_code == 200
    return client
