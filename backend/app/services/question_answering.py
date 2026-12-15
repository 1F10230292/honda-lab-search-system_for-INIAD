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
from app.schemas.thesis import PublicThesis
from app.services.answer_engine import AgentResult, SearchFunction
from app.services.ask_context import AskContext
from app.services.cards import cards_from_ids, cards_without_ai
from app.services.progress import Progress, quoted
from app.services.turn_trace import TurnTrace

NOT_FOUND = "該当する卒論は見つかりませんでした。言葉を変えて、もう一度お試しください。"
OWN_QUESTION = "あなたの質問"
MODE_KEYWORD = "keyword_only"
MODE_AGENT = "agent"


async def answer_question(
    ctx: AskContext, trace: TurnTrace, api_key: str, history: list[ChatTurn]
) -> AsyncIterator[AskEvent]:
    yield StatusEvent(text="質問を読んでいます")
    trace.session = ctx.new_session(api_key)
    if not api_key:
        trace.answer_mode = MODE_KEYWORD
        yield StatusEvent(text=f"「{quoted(trace.question)}」を、キーワードで探しています")
        found = await trace.session.search(trace.question)
        cards = cards_without_ai(found, ctx.has_paper)
        for event in _show(trace, cards, f"キーワード検索で {len(cards)} 件見つかりました。"):
            yield event
        return
    trace.answer_mode = MODE_AGENT
    progress: Progress[AgentResult] = Progress()
    search = _telling(trace.session.search, progress)
    work = ctx.engine.answer(
        api_key, ctx.model_name(), trace.question, history_text(history), search
    )
    async for status in progress.follow(work):
        yield status
    result = progress.result
    trace.tokens += result.tokens
    yield StatusEvent(text="結果をまとめています")
    if result.answer.kind == "text":
        trace.answered_with_text = True
        yield TextEvent(text=result.answer.text.strip() or NOT_FOUND)
        return
    cards = cards_from_ids(result.answer.thesis_ids, result.seen, ctx.has_paper)
    for event in _show(trace, cards, f"関係しそうな論文 {len(cards)} 件を並べました。"):
        yield event


def _telling(search: SearchFunction, progress: Progress[AgentResult]) -> SearchFunction:
    """検索のたびに、何で探しているか・何件見つかったかを知らせる検索。"""
    calls = 0

    async def told(query: str) -> list[PublicThesis]:
        nonlocal calls
        calls += 1
        again = "言い換えて、" if calls > 1 else ""
        progress.say(f"{again}「{quoted(query)}」で卒論を探しています")
        found = await search(query)
        if found:
            progress.say(f"候補が {len(found)} 件見つかりました。AI が内容を読み比べています")
        else:
            progress.say("候補が見つかりませんでした。AI が別の探し方を考えています")
        return found

    return told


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
