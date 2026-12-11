"""学生のアカウントと、ログインの状態の読み書き。"""

import secrets
import sqlite3

from app.repositories.database import Database
from app.repositories.thesis_repository import now_text
from app.schemas.account import StudentUser


class DuplicateLoginId(Exception):
    pass


class UserRepository:
    def __init__(self, database: Database) -> None:
        self._database = database

    def create(self, login_id: str, password_hash: str) -> StudentUser:
        user_id = secrets.token_hex(8)
        try:
            with self._database.connect() as connection:
                connection.execute(
                    "INSERT INTO users (id, login_id, password, created_at) VALUES (?, ?, ?, ?)",
                    (user_id, login_id, password_hash, now_text()),
                )
        except sqlite3.IntegrityError as error:
            raise DuplicateLoginId from error
        return StudentUser(id=user_id, login_id=login_id)

    def find(self, login_id: str) -> tuple[StudentUser, str] | None:
        """利用者と、保存してあるパスワード（元に戻せない形）を返す。"""
        with self._database.connect() as connection:
            row = connection.execute(
                "SELECT id, login_id, password FROM users WHERE login_id=?", (login_id,)
            ).fetchone()
        if row is None:
            return None
        return StudentUser(id=row["id"], login_id=row["login_id"]), str(row["password"])

    def password_of(self, user_id: str) -> str:
        with self._database.connect() as connection:
            row = connection.execute("SELECT password FROM users WHERE id=?", (user_id,)).fetchone()
        return str(row["password"]) if row else ""

    def set_password(self, user_id: str, password_hash: str) -> bool:
        """パスワードを変え、ほかの場所のログインを切る。"""
        with self._database.connect() as connection:
            done = connection.execute(
                "UPDATE users SET password=? WHERE id=?", (password_hash, user_id)
            ).rowcount
            connection.execute("DELETE FROM user_sessions WHERE user_id=?", (user_id,))
        return done > 0

    def count(self) -> int:
        with self._database.connect() as connection:
            return int(connection.execute("SELECT COUNT(*) FROM users").fetchone()[0])

    def list_rows(self) -> list[sqlite3.Row]:
        query = (
            "SELECT u.id, u.login_id, u.created_at, COUNT(c.id) AS conversations "
            "FROM users u LEFT JOIN conversations c ON c.user_id = u.id "
            "GROUP BY u.id ORDER BY u.created_at"
        )
        with self._database.connect() as connection:
            return list(connection.execute(query).fetchall())

    def delete(self, user_id: str) -> bool:
        """アカウントと、その人の会話・ログインの状態をまとめて消す。"""
        own = "SELECT id FROM conversations WHERE user_id=?"
        with self._database.connect() as connection:
            connection.execute(
                f"DELETE FROM conversation_turns WHERE conversation_id IN ({own})", (user_id,)
            )
            connection.execute("DELETE FROM conversations WHERE user_id=?", (user_id,))
            connection.execute("DELETE FROM paper_chat_turns WHERE user_id=?", (user_id,))
            connection.execute("DELETE FROM user_sessions WHERE user_id=?", (user_id,))
            return connection.execute("DELETE FROM users WHERE id=?", (user_id,)).rowcount > 0

    def add_session(self, token_hash: str, user_id: str, expires_at: float, now: float) -> None:
        with self._database.connect() as connection:
            connection.execute("DELETE FROM user_sessions WHERE expires_at<=?", (now,))
            connection.execute(
                "INSERT INTO user_sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
                (token_hash, user_id, expires_at),
            )

    def user_of_session(self, token_hash: str, now: float) -> StudentUser | None:
        query = (
            "SELECT u.id, u.login_id FROM user_sessions s JOIN users u ON u.id = s.user_id "
            "WHERE s.token_hash=? AND s.expires_at>?"
        )
        with self._database.connect() as connection:
            row = connection.execute(query, (token_hash, now)).fetchone()
        return StudentUser(id=row["id"], login_id=row["login_id"]) if row else None

    def delete_session(self, token_hash: str) -> None:
        with self._database.connect() as connection:
            connection.execute("DELETE FROM user_sessions WHERE token_hash=?", (token_hash,))
