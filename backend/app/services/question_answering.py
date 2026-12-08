"""質問に答える。キーがあれば AI エージェント、無ければキーワード検索。"""

from collections.abc import AsyncIterator

from app.schemas.ask import (
    AskEvent,
    CardsEvent,
    ChatTurn,
    StatusEvent,
    TextEvent,
    ThesisCard,
)
from app.services.ask_context import AskContext
from app.services.cards import cards_from_ids, cards_without_ai
from app.services.turn_trace import TurnTrace

NOT_FOUND = "該当する卒論は見つかりませんでした。言葉を変えて、もう一度お試しください。"
OWN_QUESTION = "あなたの質問"
MODE_KEYWORD = "keyword_only"
MODE_AGENT = "agent"


async def answer_question(
    ctx: AskContext, trace: TurnTrace, api_key: str, history: list[ChatTurn]
) -> AsyncIterator[AskEvent]:
    yield StatusEvent(text="検索しています")
    trace.session = ctx.new_session(api_key)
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
    for event in _show(trace, cards, f"関係しそうな論文 {len(cards)} 件を並べました。"):
        yield event


def history_text(history: list[ChatTurn]) -> str:
    lines = []
    for turn in history:
        speaker = "利用者" if turn.role == "user" else "AI"
        shown = f"（紹介した卒論: {', '.join(turn.thesis_ids)}）" if turn.thesis_ids else ""
        lines.append(f"{speaker}: {turn.text}{shown}")
    return "\n".join(lines)


def _show(trace: TurnTrace, cards: list[ThesisCard], guide: str) -> list[AskEvent]:
    """会話の側に 1 文の案内を出し、論文は一覧の側に出す。"""
    if not cards:
        trace.answered_with_text = True
        return [TextEvent(text=NOT_FOUND)]
    trace.shown_ids = [card.thesis.id for card in cards]
    return [
        TextEvent(text=guide),
        CardsEvent(cards=cards, question=trace.question, source=OWN_QUESTION),
    ]
