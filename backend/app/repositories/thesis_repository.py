"""卒論の読み書き。ここが返すのは内部用の ThesisRecord（学籍番号を含む）。"""

import sqlite3
from datetime import datetime

from app.repositories.database import Database
from app.schemas.thesis import ThesisFields, ThesisRecord, ThesisStatus

LAST_NUMBER_KEY = "last_thesis_no"
FIELD_NAMES = tuple(ThesisFields.model_fields)


def now_text() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _to_record(row: sqlite3.Row) -> ThesisRecord:
    return ThesisRecord.model_validate(dict(row))


class ThesisRepository:
    def __init__(self, database: Database) -> None:
        self._database = database

    def list_by_status(
        self, status: ThesisStatus | None = ThesisStatus.APPROVED
    ) -> list[ThesisRecord]:
        """status が None なら全件。番号順に返す。"""
        with self._database.connect() as connection:
            if status is None:
                rows = connection.execute("SELECT * FROM theses ORDER BY id").fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM theses WHERE status=? ORDER BY id", (status.value,)
                ).fetchall()
        return [_to_record(row) for row in rows]

    def get(self, thesis_id: str) -> ThesisRecord | None:
        with self._database.connect() as connection:
            row = connection.execute("SELECT * FROM theses WHERE id=?", (thesis_id,)).fetchone()
        return _to_record(row) if row else None

    def insert(self, fields: ThesisFields, status: ThesisStatus) -> ThesisRecord:
        with self._database.connect() as connection:
            thesis_id = _next_id(connection)
            now = now_text()
            values = fields.model_dump()
            columns = ["id", *FIELD_NAMES, "status", "created_at", "updated_at"]
            params = [thesis_id, *(values[name] for name in FIELD_NAMES), status.value, now, now]
            marks = ",".join("?" * len(columns))
            connection.execute(f"INSERT INTO theses ({','.join(columns)}) VALUES ({marks})", params)
        return ThesisRecord(id=thesis_id, status=status, created_at=now, updated_at=now, **values)

    def update(self, thesis_id: str, changes: dict[str, str | bool]) -> None:
        """changes は ThesisFields の項目と status・review_note だけを受け付ける。"""
        allowed = {*FIELD_NAMES, "status", "review_note"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError(f"書き換えられない項目です: {sorted(unknown)}")
        if not changes:
            return
        assignments = ",".join(f"{name}=?" for name in changes)
        with self._database.connect() as connection:
            connection.execute(
                f"UPDATE theses SET {assignments}, updated_at=? WHERE id=?",
                [*changes.values(), now_text(), thesis_id],
            )

    def delete(self, thesis_ids: list[str]) -> int:
        if not thesis_ids:
            return 0
        marks = ",".join("?" * len(thesis_ids))
        with self._database.connect() as connection:
            cursor = connection.execute(f"DELETE FROM theses WHERE id IN ({marks})", thesis_ids)
        return cursor.rowcount

    def count_by_status(self) -> dict[ThesisStatus, int]:
        with self._database.connect() as connection:
            rows = connection.execute(
                "SELECT status, COUNT(*) AS n FROM theses GROUP BY status"
            ).fetchall()
        return {ThesisStatus(row["status"]): int(row["n"]) for row in rows}


def _next_id(connection: sqlite3.Connection) -> str:
    """削除した番号を使い回さない（保管してある論文ファイルが、別の卒論に付くのを防ぐため）。"""
    row = connection.execute(
        "SELECT MAX(CAST(SUBSTR(id, 2) AS INTEGER)) AS n FROM theses"
    ).fetchone()
    last = connection.execute(
        "SELECT value FROM settings WHERE key=?", (LAST_NUMBER_KEY,)
    ).fetchone()
    number = max(row["n"] or 0, int(last["value"]) if last else 0) + 1
    connection.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (LAST_NUMBER_KEY, str(number)),
    )
    return f"T{number:03d}"
