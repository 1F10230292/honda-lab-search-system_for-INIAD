"""管理画面の「データ」の入口。すべて、ログインが要る。処理の中身は services/admin_theses.py。"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.api.admin_auth import require_admin
from app.api.security import require_same_origin
from app.config import MAX_PDF_BYTES
from app.schemas.admin_data import (
    AdminThesis,
    DeleteResult,
    IdsRequest,
    Overview,
    PaperSaved,
    ThesisEdit,
)
from app.schemas.student import OkResponse
from app.services.admin_theses import AdminTheses, EditError
from app.services.pdf_check import PaperError

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])
SameOrigin = Depends(require_same_origin)
NOT_FOUND = "その卒論はありません。"


def service_of(request: Request) -> AdminTheses:
    service: AdminTheses = request.app.state.admin_theses
    return service


Service = Annotated[AdminTheses, Depends(service_of)]


@router.get("/overview")
async def overview(service: Service) -> Overview:
    return service.overview()


@router.get("/theses")
async def list_theses(service: Service) -> list[AdminThesis]:
    return service.list_all()


@router.post("/theses/delete", dependencies=[SameOrigin])
async def delete_theses(body: IdsRequest, service: Service) -> DeleteResult:
    return service.delete(body.ids)


@router.get("/theses/{thesis_id}")
async def thesis_detail(thesis_id: str, service: Service) -> AdminThesis:
    return _found(service.detail(thesis_id))


@router.post("/theses/{thesis_id}", dependencies=[SameOrigin])
async def edit_thesis(thesis_id: str, body: ThesisEdit, service: Service) -> AdminThesis:
    try:
        return _found(service.edit(thesis_id, body))
    except EditError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/theses/{thesis_id}/unpublish", dependencies=[SameOrigin])
async def unpublish(thesis_id: str, service: Service) -> OkResponse:
    if not service.unpublish(thesis_id):
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return OkResponse()


@router.get("/export.csv")
async def export_csv(service: Service) -> Response:
    headers = {
        "Content-Disposition": 'attachment; filename="theses.csv"',
        "Cache-Control": "no-store",
    }
    return Response(service.export_csv(), media_type="text/csv; charset=utf-8", headers=headers)


@router.post("/papers/orphans/delete", dependencies=[SameOrigin])
async def delete_orphans(body: IdsRequest, service: Service) -> DeleteResult:
    """卒論が登録されていない番号の論文ファイルを消す。卒論のあるファイルは、ここでは消さない。"""
    orphans = set(service.papers.orphan_ids())
    wanted = [thesis_id for thesis_id in body.ids if thesis_id in orphans]
    left = [thesis_id for thesis_id in wanted if not service.papers.delete(thesis_id)]
    return DeleteResult(deleted=len(wanted) - len(left), files_left=left)


@router.post("/papers/{thesis_id}", dependencies=[SameOrigin])
async def save_paper(thesis_id: str, request: Request, service: Service) -> PaperSaved:
    """論文ファイルを登録・差し替える。本文に、PDF そのものを送る。"""
    thesis = service.theses.get(thesis_id)
    if thesis is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    data = await _read_limited(request, MAX_PDF_BYTES)
    try:
        return PaperSaved(pages=service.papers.save(thesis, data))
    except PaperError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/papers/{thesis_id}/delete", dependencies=[SameOrigin])
async def delete_paper(thesis_id: str, service: Service) -> OkResponse:
    if service.theses.get(thesis_id) is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    if not service.papers.delete(thesis_id):
        detail = "ファイルを消せませんでした。ほかのプログラムで開いていないか確かめてください。"
        raise HTTPException(status_code=409, detail=detail)
    return OkResponse()


def _found(thesis: AdminThesis | None) -> AdminThesis:
    if thesis is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return thesis


async def _read_limited(request: Request, limit: int) -> bytes:
    """本文を、上限を超えたところで打ち切りながら読む（大きすぎるファイルを、ため込まないため）。"""
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > limit:
            raise HTTPException(status_code=413, detail="ファイルが大きすぎます（100 MB まで）。")
        chunks.append(chunk)
    return b"".join(chunks)
