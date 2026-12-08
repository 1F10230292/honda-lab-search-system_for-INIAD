"""質問に答える。キーがあれば AI エージェント、無ければキーワード検索。"""

from collections.abc import AsyncIterator

from app.a2ui import entry_messages
from app.config import FIELD_BUTTON_THRESHOLD
from app.schemas.ask import (
    A2uiEvent,
    AskEvent,
    CardsEvent,
    ChatTurn,
    StatusEvent,
    TextEvent,
    ThesisCard,
)
from app.schemas.log import EntryLog
from app.services.ask_context import AskContext
from app.services.cards import cards_from_ids, cards_without_ai
from app.services.field_groups import clean_grouping
from app.services.turn_trace import TurnTrace

NOT_FOUND = "該当する卒論は見つかりませんでした。言葉を変えて、もう一度お試しください。"
OWN_QUESTION = "あなたの質問"
MODE_KEYWORD = "keyword_only"
MODE_AGENT = "agent"


async def answer_question(
    ctx: AskContext, trace: TurnTrace, api_key: str, history: list[ChatTurn], from_form: bool
) -> AsyncIterator[AskEvent]:
    """from_form は、フォームからの質問かどうか。分野ボタンは、入力欄からの質問でも出す。"""
    yield StatusEvent(text="検索しています")
    trace.session = ctx.new_session(api_key)
    if from_form:
        trace.entry = EntryLog(form_input=trace.question)
    if not api_key:
        trace.answer_mode = MODE_KEYWORD
        found = await trace.session.search(trace.question)
        cards = cards_without_ai(found, ctx.has_paper)
        for event in _show(trace, cards, f"キーワード検索で {len(cards)} 件見つかりました。"):
            yield event
        return
    trace.answer_mode = MODE_AGENT
    result = await ctx.engine.answer(
        api_key, ctx.model_name(), trace.question, history_text(history), trace.session.search
    )
    trace.tokens += result.tokens
    if result.answer.kind == "text":
        trace.answered_with_text = True
        yield TextEvent(text=result.answer.text.strip() or NOT_FOUND)
        return
    cards = cards_from_ids(result.answer.thesis_ids, result.seen, ctx.has_paper)
    if len(cards) >= FIELD_BUTTON_THRESHOLD:
        yield StatusEvent(text="分野に分けています")
        fields = await _split_into_fields(ctx, trace, api_key, cards)
        if fields is not None:
            for event in _offer_fields(ctx, trace, fields, len(cards)):
                yield event
            return
    for event in _show(trace, cards, _few_hits_text(len(cards), from_form)):
        yield event


def _few_hits_text(count: int, from_form: bool) -> str:
    if from_form and count < FIELD_BUTTON_THRESHOLD:
        return f"該当する論文が {count} 件だけだったので、分野に分けずにそのまま並べました。"
    return f"関係しそうな論文 {count} 件を並べました。"


def history_text(history: list[ChatTurn]) -> str:
    lines = []
    for turn in history:
        speaker = "利用者" if turn.role == "user" else "AI"
        shown = f"（紹介した卒論: {', '.join(turn.thesis_ids)}）" if turn.thesis_ids else ""
        lines.append(f"{speaker}: {turn.text}{shown}")
    return "\n".join(lines)


def _show(trace: TurnTrace, cards: list[ThesisCard], guide: str) -> list[AskEvent]:
    """会話の側に 1 文の案内を出し、論文は一覧の側に出す。"""
    if trace.entry is not None:
        trace.entry.hit_count = len(cards)
    if not cards:
        trace.answered_with_text = True
        return [TextEvent(text=NOT_FOUND)]
    trace.shown_ids = [card.thesis.id for card in cards]
    return [
        TextEvent(text=guide),
        CardsEvent(cards=cards, question=trace.question, source=OWN_QUESTION),
    ]


async def _split_into_fields(
    ctx: AskContext, trace: TurnTrace, api_key: str, cards: list[ThesisCard]
) -> dict[str, list[ThesisCard]] | None:
    theses = [card.thesis for card in cards]
    grouping, tokens = await ctx.engine.group(api_key, ctx.model_name(), trace.question, theses)
    trace.tokens += tokens
    by_id = {card.thesis.id: card for card in cards}
    fields = clean_grouping(grouping, list(by_id))
    if fields is None:
        return None
    return {name: [by_id[thesis_id] for thesis_id in ids] for name, ids in fields.items()}


def _offer_fields(
    ctx: AskContext, trace: TurnTrace, fields: dict[str, list[ThesisCard]], total: int
) -> list[AskEvent]:
    state = ctx.conversations.get(trace.conversation_id)
    state.fields = fields
    state.question = trace.question
    state.fields_round += 1
    state.field_selected = False
    state.offered_now = True
    counts = {name: len(cards) for name, cards in fields.items()}
    if trace.entry is not None:
        trace.entry.hit_count = total
        trace.entry.buttons_shown = True
        trace.entry.fields = counts
    messages = entry_messages.field_buttons(trace.conversation_id, counts, state.fields_round)
    guide = (
        f"関係しそうな論文が {total} 件ありました。分野ごとに分けたので、近いものを選んでください。"
    )
    return [TextEvent(text=guide), A2uiEvent(messages=entry_messages.to_json(messages))]
