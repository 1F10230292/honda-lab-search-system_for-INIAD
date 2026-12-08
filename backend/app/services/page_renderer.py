"""論文のページを画像にする。重い処理なので別プロセスで行い、作った画像は覚えておいて使い回す。"""

import asyncio
from collections import OrderedDict
from collections.abc import Callable
from concurrent.futures import BrokenExecutor, Executor, ProcessPoolExecutor
from pathlib import Path
from typing import TypeVar

import pymupdf

RENDER_WORKERS = 2
CACHE_LIMIT_BYTES = 200 * 1024 * 1024
ZOOM = 1.6
MAX_WIDTH_PX = 1400
JPEG_OVER_BYTES = 600_000

PageKey = tuple[str, int, int, int]
T = TypeVar("T")


def render_page(path: str, page_index: int) -> tuple[bytes, str]:
    """1 ページを画像にする（別プロセスで動く）。画像と、その種類（image/png など）を返す。"""
    with pymupdf.open(path) as document:
        page = document[page_index]
        zoom = min(ZOOM, MAX_WIDTH_PX / max(page.rect.width, 1))
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        png: bytes = pixmap.tobytes("png")
        if len(png) <= JPEG_OVER_BYTES:
            return png, "image/png"
        # 写真の多いページは PNG だと大きいので、JPEG にして送る量を減らす
        jpeg: bytes = pixmap.tobytes("jpeg", jpg_quality=80)
        return jpeg, "image/jpeg"


def worker_ready() -> bool:
    """何もしない仕事。プロセスを先に起こして、部品を読み込ませておくために頼む。"""
    return True


def read_page_text(path: str, page_index: int) -> str:
    with pymupdf.open(path) as document:
        text: str = document[page_index].get_text()
        return text


class PageRenderer:
    def __init__(self, executor: Executor | None = None) -> None:
        self._executor = executor or ProcessPoolExecutor(max_workers=RENDER_WORKERS)
        self._cache: OrderedDict[PageKey, tuple[bytes, str]] = OrderedDict()
        self._cache_bytes = 0
        # 同時に描く数をしぼる。待つ順番は来た順なので、1 人が大量に頼んでも、ほかの人が割り込める
        self._slots = asyncio.Semaphore(RENDER_WORKERS)

    async def page_image(self, path: Path, key: PageKey) -> tuple[bytes, str]:
        cached = self._cache.get(key)
        if cached is not None:
            self._cache.move_to_end(key)
            return cached
        async with self._slots:
            image = await self._run(render_page, str(path), key[3])
        self._remember(key, image)
        return image

    async def page_text(self, path: Path, page_index: int) -> str:
        return await self._run(read_page_text, str(path), page_index)

    async def _run(self, work: Callable[[str, int], T], path: str, page_index: int) -> T:
        loop = asyncio.get_running_loop()
        try:
            return await loop.run_in_executor(self._executor, work, path, page_index)
        except BrokenExecutor:
            # 描くプロセスが落ちると、二度と使えない。作り直し、今回はこの中で描く
            self._executor = ProcessPoolExecutor(max_workers=RENDER_WORKERS)
            return await asyncio.to_thread(work, path, page_index)

    def warm_up(self) -> None:
        """最初の 1 枚を待たせないよう、起動のときにプロセスを起こしておく。"""
        for _ in range(RENDER_WORKERS):
            self._executor.submit(worker_ready)

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)

    def _remember(self, key: PageKey, image: tuple[bytes, str]) -> None:
        self._cache[key] = image
        self._cache_bytes += len(image[0])
        # 上限を超えたら、長く使っていないページから忘れる
        while self._cache_bytes > CACHE_LIMIT_BYTES and len(self._cache) > 1:
            _, dropped = self._cache.popitem(last=False)
            self._cache_bytes -= len(dropped[0])
