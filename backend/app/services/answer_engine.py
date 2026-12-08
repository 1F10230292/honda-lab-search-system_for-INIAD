"""AI に頼む 2 つの仕事の口。検索や進行の処理は、AI の呼び方を知らずに、この口だけを使う。"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol

from app.schemas.answer import AgentAnswer, Grouping
from app.schemas.thesis import PublicThesis

SearchFunction = Callable[[str], Awaitable[list[PublicThesis]]]


@dataclass(frozen=True)
class AgentResult:
    answer: AgentAnswer
    # 道具が実際に返した卒論。AI がここに無い番号を答えたら、捨てる
    seen: dict[str, PublicThesis]
    tokens: int


class AnswerEngine(Protocol):
    async def answer(
        self, api_key: str, model_name: str, question: str, history: str, search: SearchFunction
    ) -> AgentResult: ...

    async def group(
        self, api_key: str, model_name: str, question: str, theses: list[PublicThesis]
    ) -> tuple[Grouping, int]: ...
