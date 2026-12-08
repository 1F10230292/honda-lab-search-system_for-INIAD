"""論文を読む・ダウンロードする入口。どれも、学生に見せてよい論文かを先に確かめる。"""

from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, Response

from app.repositories.paper_files import FileStamp
from app.schemas.paper import PaperInfo, PaperText
from app.schemas.thesis import ThesisRecord
from app.services.page_renderer import PageRenderer
from app.services.paper_registry import PaperRegistry, download_name
from app.services.pdf_check import PaperError, check_pdf

router = APIRouter(prefix="/api/papers")
NOT_SERVABLE = "この論文は表示できません。"


def registry_of(request: Request) -> PaperRegistry:
    registry: PaperRegistry = request.app.state.papers
    return registry


def renderer_of(request: Request) -> PageRenderer:
    renderer: PageRenderer = request.app.state.page_renderer
    return renderer


Registry = Annotated[PaperRegistry, Depends(registry_of)]
Renderer = Annotated[PageRenderer, Depends(renderer_of)]


def _servable(registry: PaperRegistry, thesis_id: str) -> tuple[ThesisRecord, FileStamp]:
    found = registry.servable(thesis_id)
    if found is None:
        # 無い・公開していない・確認が必要、のどれなのかは知らせない
        raise HTTPException(status_code=404, detail=NOT_SERVABLE)
    return found


def _page_count(registry: PaperRegistry, thesis_id: str) -> int:
    try:
        return check_pdf(registry.files.path(thesis_id).read_bytes())
    except (PaperError, OSError) as error:
        raise HTTPException(status_code=404, detail=NOT_SERVABLE) from error


@router.get("/{thesis_id}")
async def paper_info(thesis_id: str, registry: Registry) -> PaperInfo:
    thesis, _ = _servable(registry, thesis_id)
    return PaperInfo(
        thesis_id=thesis.id, title=thesis.title, pages=_page_count(registry, thesis.id)
    )


@router.get("/{thesis_id}/pages/{page}")
async def paper_page(thesis_id: str, page: int, registry: Registry, renderer: Renderer) -> Response:
    thesis, stamp = _servable(registry, thesis_id)
    if not 1 <= page <= _page_count(registry, thesis.id):
        raise HTTPException(status_code=404, detail="そのページはありません。")
    key = (thesis.id, stamp.modified_ns, stamp.size, page - 1)
    image, media_type = await renderer.page_image(registry.files.path(thesis.id), key)
    # 利用者のブラウザにだけ覚えさせる。公開をやめたあとに残り続けないよう、短めにする
    return Response(image, media_type=media_type, headers={"Cache-Control": "private, max-age=300"})


@router.get("/{thesis_id}/text")
async def paper_text(
    thesis_id: str, page: int, registry: Registry, renderer: Renderer
) -> PaperText:
    thesis, _ = _servable(registry, thesis_id)
    if not 1 <= page <= _page_count(registry, thesis.id):
        raise HTTPException(status_code=404, detail="そのページはありません。")
    text = await renderer.page_text(registry.files.path(thesis.id), page - 1)
    return PaperText(page=page, text=text)


@router.get("/{thesis_id}/download")
async def paper_download(thesis_id: str, registry: Registry) -> FileResponse:
    thesis, _ = _servable(registry, thesis_id)
    name = download_name(thesis)
    # 日本語のファイル名は、そのままではヘッダーに書けないので、決まった形に直す
    disposition = f"attachment; filename=\"{thesis.id}.pdf\"; filename*=UTF-8''{quote(name)}"
    headers = {"Content-Disposition": disposition, "Cache-Control": "no-store"}
    return FileResponse(
        registry.files.path(thesis.id), media_type="application/pdf", headers=headers
    )
