"""POST /api/ask の進行。質問に答え、最後に利用記録を書く。"""

import asyncio
from collections.abc import AsyncIterator, Callable

from app.config import AI_TIMEOUT_SECONDS
from app.schemas.account import SavedTurn
from app.schemas.ask import (
    AskEvent,
    AskRequest,
    CardsEvent,
    DoneEvent,
    ErrorEvent,
    TextEvent,
)
from app.services.ask_context import LABEL_KEY, SYSTEM_VERSION, AskContext
from app.services.question_answering import answer_question
from app.services.turn_trace import TurnTrace

TIMED_OUT = "時間がかかりすぎたので、打ち切りました。もう一度お試しください。"
FAILED = "AI の呼び出しに失敗しました。キーを確かめて、もう一度お試しください。"
EMPTY = "質問を入力してください。"
Saver = Callable[[SavedTurn], None]


async def stream_answer(
    ctx: AskContext, request: AskRequest, api_key: str, save: Saver | None = None
) -> AsyncIterator[AskEvent]:
    """save は、利用者の履歴に 1 往復を残す関数。研究用の利用記録とは別に持つ（F-S71）。"""
    saved = SavedTurn(question=request.message.strip())
    trace = TurnTrace(conversation_id=request.conversation_id, question=request.message.strip())
    try:
        async with asyncio.timeout(AI_TIMEOUT_SECONDS):
            async for event in _answer(ctx, request, api_key, trace):
                trace.mark_output()
                _keep(saved, event)
                yield event
    except TimeoutError:
        trace.error = "timeout"
        saved.error = TIMED_OUT
        yield ErrorEvent(message=TIMED_OUT)
    except Exception as error:  # noqa: BLE001  どんな失敗でも、利用者に知らせて記録を残す
        # 例外の文には、送った内容が入ることがある。記録するのは種類の名前だけにする
        trace.error = type(error).__name__
        saved.error = FAILED
        yield ErrorEvent(message=FAILED)
    ctx.turn_log.append_turn(trace.record(ctx.settings.get(LABEL_KEY), SYSTEM_VERSION))
    if save is not None and saved.question:
        saved.turn_id = trace.turn_id
        await asyncio.to_thread(save, saved)
    yield DoneEvent(turn_id=trace.turn_id, detail=trace.detail())


def _keep(saved: SavedTurn, event: AskEvent) -> None:
    if isinstance(event, TextEvent):
        saved.texts.append(event.text)
    elif isinstance(event, CardsEvent):
        saved.thesis_ids = [card.thesis.id for card in event.cards]
        saved.heading, saved.source = event.question, event.source
    elif isinstance(event, ErrorEvent):
        saved.error = event.message


async def _answer(
    ctx: AskContext, request: AskRequest, api_key: str, trace: TurnTrace
) -> AsyncIterator[AskEvent]:
    if not trace.question:
        yield ErrorEvent(message=EMPTY)
        return
    async for event in answer_question(ctx, trace, api_key, request.history):
        yield event
