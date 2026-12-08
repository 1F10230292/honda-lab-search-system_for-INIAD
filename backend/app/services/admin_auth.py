"""管理者のログイン。パスワードは、元に戻せない形（scrypt）でだけ保存する。

ログインの状態は、当てずっぽうでは作れない合言葉で持つ。合言葉は、サーバーが動いている間だけ覚える。
"""

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass, field

from app.repositories.settings_repository import SettingsRepository

ID_KEY = "admin_id"
PASSWORD_KEY = "admin_password"
SESSION_SECONDS = 8 * 3600
MAX_FAILS = 5
LOCK_SECONDS = 300
MIN_PASSWORD_CHARS = 8
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**14, 8, 1


class AuthError(Exception):
    """利用者に見せてよい理由だけを入れる。"""


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P)
    return f"scrypt${salt.hex()}${digest.hex()}"


def password_matches(password: str, saved: str) -> bool:
    try:
        _, salt_hex, _ = saved.split("$")
        expected = hash_password(password, bytes.fromhex(salt_hex))
    except ValueError:
        return False
    return hmac.compare_digest(expected, saved)


@dataclass
class AdminAuth:
    settings: SettingsRepository
    _sessions: dict[str, float] = field(default_factory=dict)  # 合言葉 → 切れる時刻
    _fails: dict[str, list[float]] = field(default_factory=dict)  # 通信元 → 間違えた時刻

    def is_set_up(self) -> bool:
        return self.settings.get(PASSWORD_KEY) != ""

    def admin_id(self) -> str:
        return self.settings.get(ID_KEY)

    def set_account(self, admin_id: str, password: str) -> None:
        """ID とパスワードを決める（最初の設定と変更で使う）。ほかの場所のログインは切る。"""
        admin_id = admin_id.strip()
        if not admin_id:
            raise AuthError("管理者 ID を入れてください。")
        if len(password) < MIN_PASSWORD_CHARS:
            raise AuthError(f"パスワードは {MIN_PASSWORD_CHARS} 文字以上にしてください。")
        self.settings.set(ID_KEY, admin_id)
        self.settings.set(PASSWORD_KEY, hash_password(password))
        self._sessions.clear()

    def change_account(self, current: str, admin_id: str, new_password: str) -> bool:
        """ID（と、入っていればパスワード）を変える。パスワードを変えたかを返す（F-A71）。"""
        if not self.check_password(current):
            raise AuthError("いまのパスワードが違います。")
        if new_password:
            self.set_account(admin_id, new_password)
            return True
        if not admin_id.strip():
            raise AuthError("管理者 ID を入れてください。")
        self.settings.set(ID_KEY, admin_id.strip())
        return False

    def log_in(self, admin_id: str, password: str, client: str) -> str:
        """合っていれば、合言葉を返す。間違いが続いた通信元は、しばらく受け付けない。"""
        now = time.monotonic()
        recent = [at for at in self._fails.get(client, []) if now - at < LOCK_SECONDS]
        if len(recent) >= MAX_FAILS:
            raise AuthError("間違いが続いたので、5 分のあいだ受け付けません。")
        # ID が違うときも、パスワードの確かめにかかる時間を同じにする
        right_password = password_matches(password, self.settings.get(PASSWORD_KEY))
        if not (right_password and hmac.compare_digest(admin_id.strip(), self.admin_id())):
            self._fails[client] = [*recent, now]
            raise AuthError("管理者 ID かパスワードが違います。")
        self._fails.pop(client, None)
        return self.start_session()

    def start_session(self) -> str:
        now = time.monotonic()
        self._sessions = {token: until for token, until in self._sessions.items() if until > now}
        token = secrets.token_urlsafe(32)
        self._sessions[token] = now + SESSION_SECONDS
        return token

    def is_logged_in(self, token: str | None) -> bool:
        return token is not None and self._sessions.get(token, 0.0) > time.monotonic()

    def log_out(self, token: str | None) -> None:
        if token is not None:
            self._sessions.pop(token, None)

    def check_password(self, password: str) -> bool:
        return password_matches(password, self.settings.get(PASSWORD_KEY))
