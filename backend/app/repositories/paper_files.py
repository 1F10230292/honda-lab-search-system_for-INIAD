"""論文ファイル（PDF）の置き場。名前は卒論の番号だけにする（元の名前には氏名が入りがちなため）。"""

import os
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

THESIS_ID_PATTERN = re.compile(r"T[0-9]{3,}")


@dataclass(frozen=True)
class FileStamp:
    size: int
    modified_ns: int

    @property
    def updated_text(self) -> str:
        return datetime.fromtimestamp(self.modified_ns / 1e9).strftime("%Y-%m-%d %H:%M")


class PaperFiles:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def path(self, thesis_id: str) -> Path:
        # 番号の形を確かめる（「../」などで、ほかの場所のファイルを指させないため）
        if not THESIS_ID_PATTERN.fullmatch(thesis_id):
            raise ValueError("卒論の番号の形が正しくありません。")
        return self._directory / f"{thesis_id}.pdf"

    def stamp(self, thesis_id: str) -> FileStamp | None:
        try:
            stat = self.path(thesis_id).stat()
        except (OSError, ValueError):
            return None
        return FileStamp(stat.st_size, stat.st_mtime_ns)

    def save(self, thesis_id: str, data: bytes) -> None:
        """いったん別の名前で書いてから置き換える（書いている途中のファイルを、読ませないため）。"""
        target = self.path(thesis_id)
        self._directory.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(".part")
        temporary.write_bytes(data)
        os.replace(temporary, target)

    def delete(self, thesis_id: str) -> bool:
        """消せたら True。ほかのプログラムが開いていて消せないときは False。"""
        try:
            self.path(thesis_id).unlink(missing_ok=True)
        except OSError:
            return False
        return True

    def stored_ids(self) -> list[str]:
        if not self._directory.is_dir():
            return []
        stems = (path.stem for path in self._directory.glob("*.pdf"))
        return sorted(stem for stem in stems if THESIS_ID_PATTERN.fullmatch(stem))
