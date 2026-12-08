"""AI-MOP のエンベディング API。卒論（索引づくり）と質問の両方が、ここを通る。"""

import numpy as np
from openai import AsyncOpenAI

from app.config import AI_BASE_URL, EMBEDDING_MODEL
from app.repositories.vector_index import Vectors

BATCH_SIZE = 50


async def embed_texts(
    api_key: str, texts: list[str], model: str = EMBEDDING_MODEL
) -> tuple[Vectors, int]:
    """文章の並びを、長さ 1 にそろえたベクトルにする。使ったトークン数も返す。

    キーは引数で受け取り、どこにも置かない（ほかの利用者に使わせないため）。
    """
    client = AsyncOpenAI(api_key=api_key, base_url=AI_BASE_URL)
    rows: list[list[float]] = []
    tokens = 0
    try:
        for start in range(0, len(texts), BATCH_SIZE):
            response = await client.embeddings.create(
                model=model, input=texts[start : start + BATCH_SIZE]
            )
            rows.extend(item.embedding for item in sorted(response.data, key=lambda d: d.index))
            tokens += response.usage.total_tokens
    finally:
        await client.close()
    return normalize(np.asarray(rows, dtype=np.float32)), tokens


def normalize(vectors: Vectors) -> Vectors:
    lengths = np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-12
    normalized: Vectors = (vectors / lengths).astype(np.float32)
    return normalized
