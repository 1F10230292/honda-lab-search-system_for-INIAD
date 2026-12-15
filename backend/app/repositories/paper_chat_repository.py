"""論文との会話の履歴の読み書き。利用者 1 人につき、論文ごとに 1 つの会話を持つ。"""

from app.repositories.database import Database
from app.repositories.thesis_repository import now_text
from app.schemas.paper_history import SavedPaperTurn

MAX_TURNS = 100


class PaperChatRepository:
    def __init__(self, database: Database) -> None:
        self._database = database

    def append_turn(self, user_id: str, thesis_id: str, turn: SavedPaperTurn) -> bool:
        with self._database.connect() as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM paper_chat_turns WHERE user_id=? AND thesis_id=?",
                (user_id, thesis_id),
            ).fetchone()[0]
            if count >= MAX_TURNS:
                return False
            connection.execute(
                "INSERT INTO paper_chat_turns (user_id, thesis_id, position, body, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, thesis_id, count, turn.model_dump_json(), now_text()),
            )
        return True

    def turns(self, user_id: str, thesis_id: str) -> list[SavedPaperTurn]:
        with self._database.connect() as connection:
            rows = connection.execute(
                "SELECT body FROM paper_chat_turns WHERE user_id=? AND thesis_id=? "
                "ORDER BY position",
                (user_id, thesis_id),
            ).fetchall()
        return [SavedPaperTurn.model_validate_json(row["body"]) for row in rows]

    def summaries(self, user_id: str) -> list[tuple[str, str, int]]:
        """（卒論の番号、最後に話した時刻、往復の数）を、新しい順に返す。"""
        query = (
            "SELECT thesis_id, MAX(created_at) AS updated_at, COUNT(*) AS turns "
            "FROM paper_chat_turns WHERE user_id=? GROUP BY thesis_id "
            "ORDER BY updated_at DESC, MAX(rowid) DESC"
        )
        with self._database.connect() as connection:
            rows = connection.execute(query, (user_id,)).fetchall()
        return [(row["thesis_id"], row["updated_at"], row["turns"]) for row in rows]

    def delete(self, user_id: str, thesis_id: str | None = None) -> None:
        """thesis_id を渡さなければ、その人の論文との会話をすべて消す。"""
        with self._database.connect() as connection:
            if thesis_id is None:
                connection.execute("DELETE FROM paper_chat_turns WHERE user_id=?", (user_id,))
                return
            connection.execute(
                "DELETE FROM paper_chat_turns WHERE user_id=? AND thesis_id=?", (user_id, thesis_id)
            )

    def delete_idle_since(self, cutoff: str) -> int:
        """最後に話したのが cutoff より前の会話（利用者と論文の組）を、丸ごと消す（F-S74）。"""
        idle = (
            "SELECT user_id, thesis_id FROM paper_chat_turns "
            "GROUP BY user_id, thesis_id HAVING MAX(created_at) < ?"
        )
        with self._database.connect() as connection:
            done = connection.execute(
                f"DELETE FROM paper_chat_turns WHERE (user_id, thesis_id) IN ({idle})", (cutoff,)
            ).rowcount
        return int(done)
