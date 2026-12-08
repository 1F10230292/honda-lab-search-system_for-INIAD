"""ベクトル索引のファイル（ベクトルの行列と、その説明）。件数が少ないので、専用のデータベースは使わない。"""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel

Vectors = NDArray[np.float32]


class IndexMeta(BaseModel):
    ids: list[str]
    model: str
    content_hash: str
    created_at: str


@dataclass(frozen=True)
class VectorIndex:
    vectors: Vectors
    meta: IndexMeta

    def position(self, thesis_id: str) -> int | None:
        try:
            return self.meta.ids.index(thesis_id)
        except ValueError:
            return None


class VectorIndexStore:
    def __init__(self, directory: Path) -> None:
        self._vectors_path = directory / "embeddings.npy"
        self._meta_path = directory / "meta.json"

    def load(self) -> VectorIndex | None:
        if not (self._vectors_path.exists() and self._meta_path.exists()):
            return None
        meta = IndexMeta.model_validate_json(self._meta_path.read_text(encoding="utf-8"))
        vectors: Vectors = np.load(self._vectors_path)
        return VectorIndex(vectors, meta)

    def save(self, index: VectorIndex) -> None:
        self._vectors_path.parent.mkdir(parents=True, exist_ok=True)
        np.save(self._vectors_path, index.vectors)
        text = json.dumps(index.meta.model_dump(), ensure_ascii=False, indent=1)
        self._meta_path.write_text(text, encoding="utf-8")

    def remove(self) -> None:
        self._vectors_path.unlink(missing_ok=True)
        self._meta_path.unlink(missing_ok=True)
