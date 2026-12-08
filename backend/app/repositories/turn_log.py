"""利用記録を JSON Lines に書き足す。研究用データは、ここから作る。"""

import threading
from pathlib import Path

from pydantic import BaseModel

TURNS_FILE = "turns.jsonl"
ACTIONS_FILE = "actions.jsonl"
PAPER_CHATS_FILE = "paper_chats.jsonl"


class TurnLog:
    def __init__(self, directory: Path) -> None:
        self._directory = directory
        # 同時に来た質問の行が混ざらないよう、書くのは 1 つずつにする
        self._lock = threading.Lock()

    def append_turn(self, record: BaseModel) -> None:
        self._append(TURNS_FILE, record)

    def append_action(self, record: BaseModel) -> None:
        self._append(ACTIONS_FILE, record)

    def append_paper_chat(self, record: BaseModel) -> None:
        self._append(PAPER_CHATS_FILE, record)

    def read_lines(self, file_name: str) -> list[str]:
        path = self._directory / file_name
        if not path.exists():
            return []
        return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def _append(self, file_name: str, record: BaseModel) -> None:
        with self._lock:
            self._directory.mkdir(parents=True, exist_ok=True)
            with (self._directory / file_name).open("a", encoding="utf-8") as file:
                file.write(record.model_dump_json() + "\n")
