"""会話の履歴の読み書き。どの操作も、持ち主（user_id）が合うものだけを扱う。"""

from app.repositories.database import Database
from app.repositories.thesis_repository import now_text
from app.schemas.account import ConversationSummary, SavedTurn

MAX_CONVERSATIONS = 200
MAX_TURNS = 100
TITLE_CHARS = 60


class ConversationRepository:
    def __init__(self, database: Database) -> None:
        self._database = database

    def append_turn(self, user_id: str, conversation_id: str, turn: SavedTurn) -> bool:
        """1 往復を足す。ほかの人の会話の番号だったとき・上限のときは、何もしない。"""
        now = now_text()
        with self._database.connect() as connection:
            row = connection.execute(
                "SELECT user_id FROM conversations WHERE id=?", (conversation_id,)
            ).fetchone()
            if row is not None and row["user_id"] != user_id:
                return False
            count = connection.execute(
                "SELECT COUNT(*) FROM conversation_turns WHERE conversation_id=?",
                (conversation_id,),
            ).fetchone()[0]
            if count >= MAX_TURNS:
                return False
            if row is None:
                title = turn.question.strip()[:TITLE_CHARS] or "（質問なし）"
                connection.execute(
                    "INSERT INTO conversations (id, user_id, title, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (conversation_id, user_id, title, now, now),
                )
            connection.execute(
                "INSERT INTO conversation_turns (conversation_id, position, body) VALUES (?, ?, ?)",
                (conversation_id, count, turn.model_dump_json()),
            )
            connection.execute(
                "UPDATE conversations SET updated_at=? WHERE id=?", (now, conversation_id)
            )
        self._drop_oldest(user_id)
        return True

    def _drop_oldest(self, user_id: str) -> None:
        for summary in self.list_for(user_id)[MAX_CONVERSATIONS:]:
            self.delete(user_id, summary.id)

    def list_for(self, user_id: str) -> list[ConversationSummary]:
        query = (
            "SELECT c.id, c.title, c.updated_at, COUNT(t.position) AS turns "
            "FROM conversations c LEFT JOIN conversation_turns t ON t.conversation_id = c.id "
            "WHERE c.user_id=? GROUP BY c.id ORDER BY c.updated_at DESC, c.rowid DESC"
        )
        with self._database.connect() as connection:
            rows = connection.execute(query, (user_id,)).fetchall()
        return [ConversationSummary(**dict(row)) for row in rows]

    def turns(self, user_id: str, conversation_id: str) -> list[SavedTurn] | None:
        with self._database.connect() as connection:
            owned = connection.execute(
                "SELECT 1 FROM conversations WHERE id=? AND user_id=?", (conversation_id, user_id)
            ).fetchone()
            if owned is None:
                return None
            rows = connection.execute(
                "SELECT body FROM conversation_turns WHERE conversation_id=? ORDER BY position",
                (conversation_id,),
            ).fetchall()
        return [SavedTurn.model_validate_json(row["body"]) for row in rows]

    def delete(self, user_id: str, conversation_id: str) -> bool:
        with self._database.connect() as connection:
            done = connection.execute(
                "DELETE FROM conversations WHERE id=? AND user_id=?", (conversation_id, user_id)
            ).rowcount
            if done:
                connection.execute(
                    "DELETE FROM conversation_turns WHERE conversation_id=?", (conversation_id,)
                )
        return done > 0

    def delete_idle_since(self, cutoff: str) -> int:
        """最後に話したのが cutoff より前の会話を、だれのものでも消す（F-S74）。消した数を返す。"""
        idle = "SELECT id FROM conversations WHERE updated_at < ?"
        with self._database.connect() as connection:
            connection.execute(
                f"DELETE FROM conversation_turns WHERE conversation_id IN ({idle})", (cutoff,)
            )
            done = connection.execute(
                "DELETE FROM conversations WHERE updated_at < ?", (cutoff,)
            ).rowcount
        return int(done)

    def delete_all(self, user_id: str) -> None:
        own = "SELECT id FROM conversations WHERE user_id=?"
        with self._database.connect() as connection:
            connection.execute(
                f"DELETE FROM conversation_turns WHERE conversation_id IN ({own})", (user_id,)
            )
            connection.execute("DELETE FROM conversations WHERE user_id=?", (user_id,))
