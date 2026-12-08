"""POST /api/ask の進行。質問に答え、最後に利用記録を書く。"""

import asyncio
from collections.abc import AsyncIterator

from app.config import AI_TIMEOUT_SECONDS
from app.schemas.ask import AskEvent, AskRequest, DoneEvent, ErrorEvent
from app.services.ask_context import LABEL_KEY, SYSTEM_VERSION, AskContext
from app.services.question_answering import answer_question
from app.services.turn_trace import TurnTrace

TIMED_OUT = "時間がかかりすぎたので、打ち切りました。もう一度お試しください。"
FAILED = "AI の呼び出しに失敗しました。キーを確かめて、もう一度お試しください。"
EMPTY = "質問を入力してください。"


async def stream_answer(
    ctx: AskContext, request: AskRequest, api_key: str
) -> AsyncIterator[AskEvent]:
    trace = TurnTrace(conversation_id=request.conversation_id, question=request.message.strip())
    try:
        async with asyncio.timeout(AI_TIMEOUT_SECONDS):
            async for event in _answer(ctx, request, api_key, trace):
                trace.mark_output()
                yield event
    except TimeoutError:
        trace.error = "timeout"
        yield ErrorEvent(message=TIMED_OUT)
    except Exception as error:  # noqa: BLE001  どんな失敗でも、利用者に知らせて記録を残す
        # 例外の文には、送った内容が入ることがある。記録するのは種類の名前だけにする
        trace.error = type(error).__name__
        yield ErrorEvent(message=FAILED)
    ctx.turn_log.append_turn(trace.record(ctx.settings.get(LABEL_KEY), SYSTEM_VERSION))
    yield DoneEvent(turn_id=trace.turn_id, detail=trace.detail())


async def _answer(
    ctx: AskContext, request: AskRequest, api_key: str, trace: TurnTrace
) -> AsyncIterator[AskEvent]:
    if not trace.question:
        yield ErrorEvent(message=EMPTY)
        return
    async for event in answer_question(ctx, trace, api_key, request.history):
        yield event
