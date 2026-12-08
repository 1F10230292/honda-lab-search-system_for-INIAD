"""AI に頼む 3 つの仕事の口。検索や進行の処理は、AI の呼び方を知らずに、この口だけを使う。"""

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


@dataclass(frozen=True)
class ViewedImages:
    """AI が頼んだ図・表・ページの画像。names は渡せたもの、missing は見つからなかったもの。"""

    names: list[str]
    missing: list[str]
    images: list[tuple[bytes, str]]


ViewFunction = Callable[[list[str], list[int]], Awaitable[ViewedImages]]


@dataclass(frozen=True)
class PaperChatJob:
    material: str  # 図・表の一覧と、論文の本文
    history: str
    question: str
    view: ViewFunction


class AnswerEngine(Protocol):
    async def answer(
        self, api_key: str, model_name: str, question: str, history: str, search: SearchFunction
    ) -> AgentResult: ...

    async def group(
        self, api_key: str, model_name: str, question: str, theses: list[PublicThesis]
    ) -> tuple[Grouping, int]: ...

    async def paper_chat(self, api_key: str, model_name: str, job: PaperChatJob) -> tuple[str, int]:
        """論文について答える。(回答の文, トークン数) を返す。"""
        ...

    async def summarize(self, api_key: str, model_name: str, abstract: str) -> tuple[str, int]:
        """アブストラクトから、カードに出す要点を書く。(要点, 使ったトークン数) を返す。"""
        ...

    async def check(self, api_key: str, model_name: str) -> None:
        """モデルにつながるかを確かめる。つながらなければ、例外を出す。"""
        ...
