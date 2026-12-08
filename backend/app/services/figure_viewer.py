"""AI が「見たい」と頼んだ図・表・ページの画像を渡す。枚数と回数に上限がある（F-S44）。"""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from app.config import PAPER_CHAT_MAX_ROUNDS, PAPER_CHAT_MAX_VIEWS
from app.repositories.paper_files import FileStamp
from app.services.answer_engine import ViewedImages
from app.services.paper_chat_text import figure_index
from app.services.paper_content import PaperContent
from app.services.paper_reader import PaperReader


@dataclass
class FigureViewer:
    reader: PaperReader
    thesis_id: str
    path: Path
    stamp: FileStamp
    content: PaperContent
    notify: Callable[[list[str]], None]
    viewed: list[str] = field(default_factory=list)
    rounds: int = 0

    async def __call__(self, labels: list[str], pages: list[int]) -> ViewedImages:
        result = ViewedImages([], [], [])
        if self.rounds >= PAPER_CHAT_MAX_ROUNDS:
            return result
        self.rounds += 1
        # 同じ画像（横に並んだ図2・図3 など）は、1 回だけ渡す
        figures = dict.fromkeys(self._figure(label, result) for label in labels[:20])
        for index in figures:
            if index is not None and self._has_room(result):
                image = await self.reader.figure_image(
                    self.thesis_id, self.path, self.stamp, self.content, index
                )
                result.images.append(image)
                result.names.append("・".join(self.content.figures[index].labels))
        for page in dict.fromkeys(pages[:20]):
            if not 1 <= page <= len(self.content.pages):
                result.missing.append(f"p.{page}")
            elif self._has_room(result):
                image = await self.reader.page_image(
                    self.thesis_id, self.path, self.stamp, page - 1
                )
                result.images.append(image)
                result.names.append(f"p.{page}")
        self.viewed += result.names
        if result.names:
            self.notify(result.names)
        return result

    def _figure(self, label: str, result: ViewedImages) -> int | None:
        index = figure_index(self.content, label)
        if index is None:
            result.missing.append(label[:20])
        return index

    def _has_room(self, result: ViewedImages) -> bool:
        return len(self.viewed) + len(result.images) < PAPER_CHAT_MAX_VIEWS
