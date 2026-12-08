"""POST /api/ask の進行。会話の始まり・質問・A2UI の操作を振り分け、最後に利用記録を書く。"""

import asyncio
from collections.abc import AsyncIterator

from app.a2ui import entry_messages
from app.config import AI_TIMEOUT_SECONDS, MAX_QUESTION_CHARS
from app.schemas.a2ui import A2uiMessage
from app.schemas.ask import (
    A2uiEvent,
    AskEvent,
    AskRequest,
    CardsEvent,
    DoneEvent,
    ErrorEvent,
    TextEvent,
)
from app.schemas.log import EntryLog
from app.services.ask_context import LABEL_KEY, SYSTEM_VERSION, AskContext
from app.services.conversation_store import EntryState
from app.services.question_answering import answer_question
from app.services.turn_trace import TurnTrace

GREETING = "どのようなことを検索したいですか？"
TIMED_OUT = "時間がかかりすぎたので、打ち切りました。もう一度お試しください。"
FAILED = "AI の呼び出しに失敗しました。キーを確かめて、もう一度お試しください。"
BAD_ACTION = "この操作は受け付けられません。「会話をリセット」を押して、やり直してください。"
MODE_FIELD = "field_selected"


async def stream_answer(
    ctx: AskContext, request: AskRequest, api_key: str
) -> AsyncIterator[AskEvent]:
    trace = TurnTrace(conversation_id=request.conversation_id)
    state = ctx.conversations.get(request.conversation_id)
    state.offered_now = False
    try:
        async with asyncio.timeout(AI_TIMEOUT_SECONDS):
            async for event in _dispatch(ctx, request, api_key, trace):
                trace.mark_output()
                yield event
    except TimeoutError:
        trace.error = "timeout"
        yield ErrorEvent(message=TIMED_OUT)
    except Exception as error:  # noqa: BLE001  どんな失敗でも、利用者に知らせて記録を残す
        # 例外の文には、送った内容が入ることがある。記録するのは種類の名前だけにする
        trace.error = type(error).__name__
        yield ErrorEvent(message=FAILED)
    if (state.form_used or trace.shown_ids) and not state.offered_now:
        yield A2uiEvent(messages=entry_messages.to_json(_next_form(state, request.conversation_id)))
    if request.kind != "start":
        ctx.turn_log.append_turn(trace.record(ctx.settings.get(LABEL_KEY), SYSTEM_VERSION))
    yield DoneEvent(turn_id=trace.turn_id, detail=trace.detail())


def _next_form(state: EntryState, conversation_id: str) -> list[A2uiMessage]:
    """別のことを探し直せるように、回答のいちばん下にフォームを出し直す（F-S59）。"""
    old: list[A2uiMessage] = []
    if not state.form_used:
        # 使われなかった前のフォームは消す。フォームは、いつも会話の最後に 1 つだけ
        old = entry_messages.remove(
            entry_messages.form_surface_id(conversation_id, state.form_round)
        )
    state.form_round += 1
    state.form_used = False
    return old + entry_messages.search_form(conversation_id, state.form_round)


async def _dispatch(
    ctx: AskContext, request: AskRequest, api_key: str, trace: TurnTrace
) -> AsyncIterator[AskEvent]:
    if request.kind == "start":
        messages = entry_messages.search_form(request.conversation_id)
        yield TextEvent(text=GREETING)
        yield A2uiEvent(messages=entry_messages.to_json(messages))
        return
    if request.kind == "message":
        trace.question = (request.message or "").strip()
        if not trace.question:
            yield ErrorEvent(message="質問を入力してください。")
            return
        async for event in answer_question(ctx, trace, api_key, request.history, from_form=False):
            yield event
        return
    async for event in _handle_action(ctx, request, api_key, trace):
        yield event


async def _handle_action(
    ctx: AskContext, request: AskRequest, api_key: str, trace: TurnTrace
) -> AsyncIterator[AskEvent]:
    action = request.action
    state = ctx.conversations.get(request.conversation_id)
    if action is None:
        yield ErrorEvent(message=BAD_ACTION)
        return
    form_id = entry_messages.form_surface_id(request.conversation_id, state.form_round)
    if action.name == entry_messages.SUBMIT_SEARCH:
        # いま出しているフォームからの、1 回目の送信だけを受け付ける
        if state.form_used or action.surfaceId != form_id:
            yield ErrorEvent(message=BAD_ACTION)
            return
        query = str(action.context.get("query", "")).strip()[:MAX_QUESTION_CHARS]
        if not query:
            yield ErrorEvent(message="検索したいことを入力してください。")
            return
        state.form_used = True
        state.question = trace.question = query
        used = entry_messages.mark_used(form_id)
        yield A2uiEvent(messages=entry_messages.to_json(used))
        async for event in answer_question(ctx, trace, api_key, [], from_form=True):
            yield event
        return
    field = str(action.context.get("field", ""))
    surface_id = entry_messages.fields_surface_id(request.conversation_id, state.fields_round)
    # サーバーが直前に出した分野のどれかで、まだ選ばれていないときだけ受け付ける
    if (
        action.name != entry_messages.SELECT_FIELD
        or action.surfaceId != surface_id
        or state.field_selected
        or field not in state.fields
    ):
        yield ErrorEvent(message=BAD_ACTION)
        return
    state.field_selected = True
    cards = state.fields[field]
    trace.question = state.question
    trace.answer_mode = MODE_FIELD
    trace.shown_ids = [card.thesis.id for card in cards]
    trace.entry = EntryLog(form_input=state.question, selected_field=field, hit_count=len(cards))
    yield A2uiEvent(messages=entry_messages.to_json(entry_messages.mark_used(surface_id, field)))
    yield TextEvent(text=f"「{field}」の論文 {len(cards)} 件を並べました。")
    yield CardsEvent(cards=cards, question=state.question, source=field)
