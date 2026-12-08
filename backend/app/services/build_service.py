"""要点をまとめて作る（F-A41）、ベクトル索引を作る（F-A42）。

別のスレッドで動かし、進み具合を覚えておく。AI を続けて呼ぶので、1 分 40 回までに抑える（N-12）。
キーは引数で受け取り、覚えない。失敗の記録にも、AI からの文は残さない（キーの一部が入りうるため）。
"""

import asyncio
import logging
import threading
from dataclasses import dataclass

from app.config import AI_TIMEOUT_SECONDS, BULK_CALLS_PER_MINUTE, EMBEDDING_MODEL
from app.repositories.thesis_repository import now_text
from app.repositories.vector_index import IndexMeta, VectorIndex
from app.schemas.build import BuildJobView, BuildKind, BuildStatus, IndexState
from app.schemas.thesis import ThesisRecord, ThesisStatus
from app.services.ask_context import AskContext
from app.services.search_text import content_hash, embedding_text

FAILED = "途中で止まりました。API キーとモデルを確かめて、もう一度行ってください。"
logger = logging.getLogger(__name__)


class BuildError(Exception):
    """利用者に見せてよい文を持つ失敗。"""


@dataclass
class BuildJob:
    kind: BuildKind
    total: int = 0
    done: int = 0
    finished: bool = False
    text: str = ""
    warn: bool = False

    def view(self) -> BuildJobView:
        return BuildJobView(
            kind=self.kind,
            finished=self.finished,
            done=self.done,
            total=self.total,
            text=self.text,
            warn=self.warn,
        )


class BuildService:
    def __init__(self, context: AskContext) -> None:
        self._context = context
        self._lock = threading.Lock()
        self._job: BuildJob | None = None
        # 呼び出しの間に空ける秒数（テストでは 0 にする）
        self.pause = 60 / BULK_CALLS_PER_MINUTE

    def status(self) -> BuildStatus:
        approved = self._context.theses.list_by_status(ThesisStatus.APPROVED)
        index = self._context.index_store.load()
        state: IndexState = "none"
        if index is not None:
            state = "fresh" if index.meta.content_hash == content_hash(approved) else "stale"
        return BuildStatus(
            no_summary=len(self._without_summary()),
            approved=len(approved),
            index_state=state,
            indexed=len(index.meta.ids) if index else 0,
            index_created_at=index.meta.created_at if index else "",
            job=self._job.view() if self._job else None,
        )

    def start(self, kind: BuildKind, api_key: str) -> None:
        with self._lock:
            if self._job is not None and not self._job.finished:
                raise BuildError("前の処理が、まだ終わっていません。")
            job = self._job = BuildJob(kind)
        work = threading.Thread(target=lambda: asyncio.run(self._run(job, api_key)), daemon=True)
        work.start()

    def run_after_publish(self, api_key: str) -> str:
        """公開の処理の続きで、要点と索引を作る（F-A29）。公開のスレッドの中から呼ぶ。"""
        job = BuildJob("both")
        asyncio.run(self._run(job, api_key))
        if job.warn:
            raise BuildError(job.text)
        return job.text

    async def _run(self, job: BuildJob, api_key: str) -> None:
        parts = []
        try:
            if job.kind != "index":
                await self._write_summaries(job, api_key)
                parts.append(f"要点を {job.done} 件作りました。")
            if job.kind != "summaries":
                count = await self._build_index(api_key)
                parts.append(f"索引を作りました（{count} 件）。")
            job.text = "".join(parts)
        except Exception as error:
            logger.error("要点・索引づくりに失敗: %s", type(error).__name__)
            made = f"（要点は {job.done} 件まで作りました）" if job.done else ""
            job.text, job.warn = FAILED + made, True
        finally:
            job.finished = True

    def _without_summary(self) -> list[ThesisRecord]:
        return [
            thesis
            for thesis in self._context.theses.list_by_status(None)
            if thesis.status is not ThesisStatus.REJECTED
            and not thesis.summary.strip()
            and thesis.abstract.strip()
        ]

    async def _write_summaries(self, job: BuildJob, api_key: str) -> None:
        targets = self._without_summary()
        job.total = len(targets)
        model = self._context.model_name()
        for number, thesis in enumerate(targets):
            if number:
                await asyncio.sleep(self.pause)
            call = self._context.engine.summarize(api_key, model, thesis.abstract)
            text, _ = await asyncio.wait_for(call, AI_TIMEOUT_SECONDS)
            if text:
                self._context.theses.update(thesis.id, {"summary": text})
            job.done += 1

    async def _build_index(self, api_key: str) -> int:
        """検索に出る卒論だけを索引にする。1 件も無ければ、索引を消す。"""
        approved = self._context.theses.list_by_status(ThesisStatus.APPROVED)
        if not approved:
            self._context.index_store.remove()
            return 0
        texts = [embedding_text(thesis) for thesis in approved]
        call = self._context.embedder(api_key, texts)
        vectors, _ = await asyncio.wait_for(call, AI_TIMEOUT_SECONDS * 2)
        meta = IndexMeta(
            ids=[thesis.id for thesis in approved],
            model=EMBEDDING_MODEL,
            content_hash=content_hash(approved),
            created_at=now_text(),
        )
        self._context.index_store.save(VectorIndex(vectors, meta))
        return len(approved)
