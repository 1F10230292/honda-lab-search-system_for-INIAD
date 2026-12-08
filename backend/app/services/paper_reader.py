"""「AI と話す」のために、論文の中身（文字、図・表）と画像を用意する。作ったものは使い回す。"""

from pathlib import Path

from app.repositories.paper_files import FileStamp
from app.services.figure_image import render_figure
from app.services.page_renderer import Image, PageRenderer
from app.services.paper_content import PaperContent, extract_content
from app.services.quote_locator import Found, locate_quotes

MAX_REMEMBERED = 30


class PaperReader:
    def __init__(self, renderer: PageRenderer) -> None:
        self._renderer = renderer
        # 論文が差し替えられたら（目印が変わったら）、読み直す
        self._contents: dict[str, tuple[FileStamp, PaperContent]] = {}

    async def content(self, thesis_id: str, path: Path, stamp: FileStamp) -> PaperContent:
        remembered = self._contents.get(thesis_id)
        if remembered is not None and remembered[0] == stamp:
            return remembered[1]
        content = await self._renderer.run(extract_content, str(path))
        if len(self._contents) >= MAX_REMEMBERED:
            self._contents.pop(next(iter(self._contents)))
        self._contents[thesis_id] = (stamp, content)
        return content

    async def locate(self, path: Path, wanted: list[tuple[int, str]]) -> list[Found | None]:
        """AI が写した根拠の文の場所を探す。"""
        if not wanted:
            return []
        return await self._renderer.run(locate_quotes, str(path), wanted)

    async def figure_image(
        self, thesis_id: str, path: Path, stamp: FileStamp, content: PaperContent, index: int
    ) -> Image:
        key = (thesis_id, stamp.modified_ns, stamp.size, "figure", index)
        return await self._renderer.cached_image(
            key, render_figure, str(path), content.figures[index]
        )

    async def page_image(self, thesis_id: str, path: Path, stamp: FileStamp, page: int) -> Image:
        """page は 0 から。「論文を読む」と同じ画像を使い回す。"""
        return await self._renderer.page_image(
            path, (thesis_id, stamp.modified_ns, stamp.size, page)
        )
