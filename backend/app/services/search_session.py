"""1 つの質問のあいだの検索。何で探して何が出たかを覚えておき、あとで利用記録に書く。"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from app.config import SEARCH_RESULT_LIMIT
from app.repositories.vector_index import VectorIndex, Vectors
from app.schemas.log import RankedResult, SearchLog
from app.schemas.thesis import PublicThesis, ThesisRecord
from app.services.public_view import to_public
from app.services.retrievers import RetrieverKind, retrieve, usable_kind
from app.services.scored import ScoredThesis

# キーと文章から、ベクトルと使ったトークン数を返す関数（本物は repositories/embedding_client.py）
Embedder = Callable[[str, list[str]], Awaitable[tuple[Vectors, int]]]


@dataclass
class SearchSession:
    theses: list[ThesisRecord]
    index: VectorIndex | None
    wanted: RetrieverKind
    api_key: str = ""
    embedder: Embedder | None = None
    logs: list[SearchLog] = field(default_factory=list)
    tokens: int = 0

    @property
    def kind(self) -> RetrieverKind:
        if not self.api_key or self.embedder is None:
            return RetrieverKind.KEYWORD
        return usable_kind(self.wanted, self.index)

    async def search(self, query: str) -> list[PublicThesis]:
        """上位だけを、公開してよい形にして返す（LLM に渡るのは、この返り値）。"""
        ranked = await self._ranked(query)
        top = ranked[:SEARCH_RESULT_LIMIT]
        results = [
            RankedResult(thesis_id=item.thesis.id, rank=rank, score=round(item.score, 4))
            for rank, item in enumerate(top, start=1)
        ]
        self.logs.append(SearchLog(query=query, results=results))
        return [to_public(item.thesis) for item in top]

    async def _ranked(self, query: str) -> list[ScoredThesis]:
        kind = self.kind
        if kind is RetrieverKind.KEYWORD or self.embedder is None:
            return retrieve(RetrieverKind.KEYWORD, query, self.theses)
        vectors, tokens = await self.embedder(self.api_key, [query])
        self.tokens += tokens
        return retrieve(kind, query, self.theses, self.index, vectors[0])
