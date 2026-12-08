"""登録の前に、選んだ論文ファイルを預かっておく場所。

プログラムが動いている間だけ覚え、どこにも保存しない。登録が終わったら捨てる。
"""

import threading
from dataclasses import dataclass, field

MAX_FILES = 300
MAX_TOTAL_BYTES = 800 * 1024 * 1024


class StashFull(Exception):
    pass


@dataclass(frozen=True)
class StashedFile:
    key: int
    name: str
    data: bytes


@dataclass
class FileStash:
    _files: list[StashedFile] = field(default_factory=list)
    _next_key: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def put(self, name: str, data: bytes) -> StashedFile:
        with self._lock:
            # 同じファイルを、もう一度選んだときは増やさない
            for file in self._files:
                if file.name == name and len(file.data) == len(data):
                    return file
            total = sum(len(file.data) for file in self._files) + len(data)
            if len(self._files) >= MAX_FILES or total > MAX_TOTAL_BYTES:
                raise StashFull
            file = StashedFile(self._next_key, name, data)
            self._next_key += 1
            self._files.append(file)
            return file

    def files(self) -> list[StashedFile]:
        with self._lock:
            return list(self._files)

    def clear(self) -> None:
        with self._lock:
            self._files = []
