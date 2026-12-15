"""答えを待っている間に、いま何をしているかを画面へ知らせる（F-S60）。

AI の呼び出しは数秒かかる。その間、仕事の途中から「〇〇しています」と言えるようにし、
言われた順に StatusEvent として流す。
"""

import asyncio
from collections.abc import AsyncIterator, Awaitable
from typing import Generic, TypeVar

from app.schemas.ask import StatusEvent

T = TypeVar("T")
MAX_QUOTED = 30  # 進み具合に出す、質問や検索の言葉の長さ


def quoted(text: str) -> str:
    """進み具合の文に入れる言葉。長いものは、途中で切る。"""
    flat = " ".join(text.split())
    return flat if len(flat) <= MAX_QUOTED else flat[:MAX_QUOTED] + "…"


class Progress(Generic[T]):
    def __init__(self) -> None:
        self._notices: asyncio.Queue[StatusEvent | None] = asyncio.Queue()
        self._last = ""
        self._result: T | None = None

    def say(self, text: str) -> None:
        # 同じ文が続いたら、2 回は出さない
        if text == self._last:
            return
        self._last = text
        self._notices.put_nowait(StatusEvent(text=text))

    async def follow(self, work: Awaitable[T]) -> AsyncIterator[StatusEvent]:
        """work が終わるまで、言われた進み具合を順に流す。結果は result で受け取る。"""

        async def run() -> T:
            try:
                return await work
            finally:
                self._notices.put_nowait(None)

        task = asyncio.create_task(run())
        try:
            while (notice := await self._notices.get()) is not None:
                yield notice
            self._result = await task
        finally:
            task.cancel()

    @property
    def result(self) -> T:
        if self._result is None:
            raise RuntimeError("follow が終わる前に、結果を読もうとした")
        return self._result
