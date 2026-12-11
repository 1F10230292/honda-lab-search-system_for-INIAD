"""POST /api/paper_chat の進行。論文の中身を用意し、AI に答えさせ、利用記録を書く。

論文の本文には、著者の氏名が書かれていることがある。本文は AI に送られる。論文を開いて読める人が、
自分のキーで送るものなので、検索の回答（学籍番号を送らない）とは扱いが違う。研究用の記録には、回答の文を
残さない。回答の文を残すのは、本人だけが見られる履歴（F-S73）だけ。
"""

import asyncio
import time
import uuid
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass

from app.config import AI_TIMEOUT_SECONDS
from app.repositories.paper_files import FileStamp
from app.repositories.thesis_repository import now_text
from app.schemas.ask import DoneEvent, ErrorEvent, StatusEvent
from app.schemas.log import PaperChatRecord
from app.schemas.paper_chat import PaperAnswerEvent, PaperChatEvent, PaperChatRequest
from app.schemas.paper_history import SavedPaperTurn
from app.schemas.thesis import ThesisRecord
from app.services.answer_engine import PaperChatJob
from app.services.ask_context import SYSTEM_VERSION, AskContext
from app.services.ask_service import FAILED, TIMED_OUT
from app.services.figure_viewer import FigureViewer
from app.services.highlights import build_highlights, quotes_in, strip_quotes
from app.services.paper_chat_text import paper_material, resolve_marks, tidy
from app.services.paper_reader import PaperReader
from app.services.paper_registry import PaperRegistry

Paper = tuple[ThesisRecord, FileStamp]
Saver = Callable[[SavedPaperTurn], None]


@dataclass
class PaperChatContext:
    ask: AskContext
    registry: PaperRegistry
    reader: PaperReader


async def stream_paper_chat(
    ctx: PaperChatContext,
    request: PaperChatRequest,
    api_key: str,
    paper: Paper,
    save: Saver | None = None,
) -> AsyncIterator[PaperChatEvent]:
    """paper は、入口で「学生に見せてよい」と確かめた卒論と、そのファイルの目印。"""
    stamp = paper[1]
    saved = SavedPaperTurn(
        question=request.question, file_size=stamp.size, file_modified_ns=stamp.modified_ns
    )
    record = PaperChatRecord(
        time=now_text(),
        turn_id=uuid.uuid4().hex,
        conversation_id=request.conversation_id,
        thesis_id=request.thesis_id,
        question=request.question,
        history_count=len(request.history),
        version=SYSTEM_VERSION,
    )
    started = time.monotonic()
    try:
        async with asyncio.timeout(AI_TIMEOUT_SECONDS):
            async for event in _answer(ctx, request, api_key, paper, record):
                if isinstance(event, PaperAnswerEvent):
                    saved.answer, saved.marks = event.text, event.marks
                    saved.highlights = event.highlights
                yield event
    except TimeoutError:
        record.error = "timeout"
        saved.error = TIMED_OUT
        yield ErrorEvent(message=TIMED_OUT)
    except Exception as error:  # noqa: BLE001  どんな失敗でも、利用者に知らせて記録を残す
        record.error = type(error).__name__
        saved.error = FAILED
        yield ErrorEvent(message=FAILED)
    record.seconds = round(time.monotonic() - started, 2)
    ctx.ask.turn_log.append_paper_chat(record)
    if save is not None:
        await asyncio.to_thread(save, saved)
    yield DoneEvent(turn_id=record.turn_id)


async def _answer(
    ctx: PaperChatContext,
    request: PaperChatRequest,
    api_key: str,
    paper: Paper,
    record: PaperChatRecord,
) -> AsyncIterator[PaperChatEvent]:
    thesis, stamp = paper
    path = ctx.registry.files.path(thesis.id)
    yield StatusEvent(text="論文を読んでいます")
    content = await ctx.reader.content(thesis.id, path, stamp)
    # AI が画像を見始めたことを、答えを待っている間に画面へ知らせる
    notices: asyncio.Queue[StatusEvent | None] = asyncio.Queue()

    def notify(names: list[str]) -> None:
        notices.put_nowait(StatusEvent(text=f"{'、'.join(names)} を見ています"))

    viewer = FigureViewer(ctx.reader, thesis.id, path, stamp, content, notify)
    history = "\n".join(
        f"{'学生' if line.role == 'user' else 'AI'}: {line.text}" for line in request.history
    )
    job = PaperChatJob(paper_material(thesis.title, content), history, request.question, viewer)

    async def work() -> tuple[str, int]:
        try:
            return await ctx.ask.engine.paper_chat(api_key, ctx.ask.model_name(), job)
        finally:
            notices.put_nowait(None)

    task = asyncio.create_task(work())
    try:
        yield StatusEvent(text="考えています")
        while (notice := await notices.get()) is not None:
            yield notice
        text, record.tokens = await task
    finally:
        task.cancel()
        record.viewed = viewer.viewed
    raw = tidy(text)
    marks = resolve_marks(raw, content)
    located = await ctx.reader.locate(path, quotes_in(raw))
    answer = strip_quotes(raw, located)
    record.answer_chars = len(answer)
    highlights = build_highlights(raw, marks, located, content)
    yield PaperAnswerEvent(text=answer, marks=marks, highlights=highlights)
