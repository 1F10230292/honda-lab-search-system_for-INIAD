"""SSE（サーバーから少しずつ送る形式）への変換。イベントの種類を event: の行に書く。"""

from collections.abc import AsyncIterator

from pydantic import BaseModel


async def to_sse(events: AsyncIterator[BaseModel]) -> AsyncIterator[str]:
    async for event in events:
        kind = getattr(event, "type", "message")
        yield f"event: {kind}\ndata: {event.model_dump_json()}\n\n"
