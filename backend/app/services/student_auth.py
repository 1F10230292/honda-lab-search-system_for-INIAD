"""学生のログイン。パスワードは、管理者と同じく、元に戻せない形（scrypt）でだけ保存する。

ログインの状態は、サーバーを起動し直しても切れないよう、合言葉を元に戻せない形にして
データベースに置く（合言葉そのものは、利用者のブラウザにしか無い）。
"""

import hashlib
import re
import secrets
import time
from dataclasses import dataclass, field

from app.repositories.user_repository import DuplicateLoginId, UserRepository
from app.schemas.account import StudentUser
from app.services.admin_auth import (
    LOCK_SECONDS,
    MAX_FAILS,
    MIN_PASSWORD_CHARS,
    AuthError,
    hash_password,
    password_matches,
)

SESSION_SECONDS = 30 * 24 * 3600
MAX_USERS = 500
MAX_SIGNUPS_PER_HOUR = 5
LOGIN_ID_RE = re.compile(r"^[A-Za-z0-9_-]{3,20}$")
# 学籍番号の形（数字・英字・数字の並び）と、長い数字の並びは、ID に使わせない。
# ID は管理画面の一覧に出るので、学籍番号を出してよい場所を増やさないため（N-02）
LOOKS_LIKE_STUDENT_NUMBER = re.compile(r"\d[A-Za-z]\d{5,}|\d{7,}")
WRONG = "ID かパスワードが違います。"


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@dataclass
class StudentAuth:
    users: UserRepository
    _fails: dict[str, list[float]] = field(default_factory=dict)
    _signups: dict[str, list[float]] = field(default_factory=dict)
    # 無い ID のときも、パスワードの確かめにかかる時間を同じにするための作り物
    _dummy: str = field(default_factory=lambda: hash_password(secrets.token_hex(8)))

    def sign_up(self, login_id: str, password: str, client: str) -> str:
        login_id = login_id.strip()
        if not LOGIN_ID_RE.match(login_id):
            raise AuthError("ID は、半角の英数字・_・- で、3〜20 文字にしてください。")
        if LOOKS_LIKE_STUDENT_NUMBER.search(login_id):
            raise AuthError("学籍番号や長い数字は、ID に使えません。別の名前にしてください。")
        _check_password(password)
        now = time.monotonic()
        recent = [at for at in self._signups.get(client, []) if now - at < 3600]
        if len(recent) >= MAX_SIGNUPS_PER_HOUR or self.users.count() >= MAX_USERS:
            raise AuthError("いまは、新しく作れません。時間をおくか、管理者に伝えてください。")
        try:
            user = self.users.create(login_id, hash_password(password))
        except DuplicateLoginId as error:
            raise AuthError("その ID は使われています。別の ID にしてください。") from error
        self._signups[client] = [*recent, now]
        return self._start_session(user.id)

    def log_in(self, login_id: str, password: str, client: str) -> str:
        now = time.monotonic()
        recent = [at for at in self._fails.get(client, []) if now - at < LOCK_SECONDS]
        if len(recent) >= MAX_FAILS:
            raise AuthError("間違いが続いたので、5 分のあいだ受け付けません。")
        found = self.users.find(login_id.strip())
        right = password_matches(password, found[1] if found else self._dummy)
        if found is None or not right:
            self._fails[client] = [*recent, now]
            raise AuthError(WRONG)
        self._fails.pop(client, None)
        return self._start_session(found[0].id)

    def _start_session(self, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        now = time.time()
        self.users.add_session(_token_hash(token), user_id, now + SESSION_SECONDS, now)
        return token

    def user_of(self, token: str | None) -> StudentUser | None:
        if not token:
            return None
        return self.users.user_of_session(_token_hash(token), time.time())

    def log_out(self, token: str | None) -> None:
        if token:
            self.users.delete_session(_token_hash(token))

    def change_password(self, user: StudentUser, current: str, new_password: str) -> str:
        """パスワードを変える。ほかの場所のログインは切り、この場所の新しい合言葉を返す。"""
        if not password_matches(current, self.users.password_of(user.id)):
            raise AuthError("いまのパスワードが違います。")
        _check_password(new_password)
        self.users.set_password(user.id, hash_password(new_password))
        return self._start_session(user.id)

    def reset_password(self, user_id: str) -> str | None:
        """管理者が、仮のパスワードを出す（F-A80）。その人のログインは、すべて切れる。"""
        temporary = secrets.token_urlsafe(9)
        return temporary if self.users.set_password(user_id, hash_password(temporary)) else None


def _check_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_CHARS:
        raise AuthError(f"パスワードは {MIN_PASSWORD_CHARS} 文字以上にしてください。")
