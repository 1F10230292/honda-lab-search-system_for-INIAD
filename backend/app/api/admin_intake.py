"""「卒論を登録」と、論文ファイルのまとめての登録の入口。すべて、ログインが要る。"""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.api.admin_auth import require_admin
from app.api.admin_data import read_limited
from app.api.security import require_same_origin
from app.config import MAX_PDF_BYTES
from app.schemas.intake import (
    BatchResult,
    EditsRequest,
    IntakeView,
    JobView,
    MatchView,
    PicksRequest,
    SimilarRequest,
    StashedFileView,
)
from app.schemas.student import OkResponse
from app.services.csv_rows import CsvError
from app.services.file_stash import FileStash, StashFull
from app.services.intake_service import IntakeError, IntakeService
from app.services.intake_views import match_view
from app.services.paper_batch import PaperBatchService
from app.services.paper_matching import MatchTarget

MAX_CSV_BYTES = 20 * 1024 * 1024
router = APIRouter(
    prefix="/api/admin",
    dependencies=[Depends(require_admin), Depends(require_same_origin)],
)
Bucket = Literal["intake", "data"]
FileName = Annotated[str, Query(max_length=300)]


def intake_of(request: Request) -> IntakeService:
    service: IntakeService = request.app.state.intake
    return service


def batch_of(request: Request) -> PaperBatchService:
    service: PaperBatchService = request.app.state.paper_batch
    return service


Intake = Annotated[IntakeService, Depends(intake_of)]
Batch = Annotated[PaperBatchService, Depends(batch_of)]


def _refuse(error: IntakeError) -> HTTPException:
    return HTTPException(status_code=error.status, detail=str(error))


def _stash(request: Request, bucket: Bucket) -> FileStash:
    return intake_of(request).stash if bucket == "intake" else batch_of(request).stash


@router.get("/intake")
def intake_state(service: Intake) -> IntakeView:
    return service.view()


@router.post("/intake/csv")
async def intake_csv(request: Request, service: Intake, name: FileName = "") -> IntakeView:
    """CSV を受け取り、必要な列だけを覚える。本文に、CSV そのものを送る。"""
    data = await read_limited(request, MAX_CSV_BYTES)
    try:
        service.load_csv(name, data)
    except CsvError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except IntakeError as error:
        raise _refuse(error) from error
    return service.view()


@router.post("/intake/similar")
def intake_similar(body: SimilarRequest, service: Intake) -> IntakeView:
    try:
        service.set_similar(body.mark, body.same)
    except IntakeError as error:
        raise _refuse(error) from error
    return service.view()


@router.post("/intake/edits")
def intake_edits(body: EditsRequest, service: Intake) -> IntakeView:
    try:
        service.save_edits(body.edits)
    except IntakeError as error:
        raise _refuse(error) from error
    return service.view()


@router.post("/intake/match")
def intake_match(service: Intake) -> MatchView:
    """選んだ論文ファイルが、CSV のどの行のものかを調べる。行は R0、R1…（行の順番）で区別する。"""
    try:
        plan, edits = service.plan()
    except IntakeError as error:
        raise _refuse(error) from error
    targets = [
        MatchTarget(f"R{n}", item.row.csv_no, item.row.student_id, edit.title, item.row.title_en)
        for n, (item, edit) in enumerate(zip(plan, edits, strict=True))
    ]
    return match_view(service.stash.files(), targets)


@router.post("/intake/publish")
def intake_publish(body: PicksRequest, request: Request, service: Intake) -> JobView:
    make_finisher = getattr(request.app.state, "build_finisher", None)
    api_key = request.headers.get("x-api-key", "").strip()
    finisher = make_finisher(api_key) if body.build_after and make_finisher and api_key else None
    try:
        return service.publish(body.picks, finisher)
    except IntakeError as error:
        raise _refuse(error) from error


@router.post("/intake/reset")
def intake_reset(service: Intake) -> OkResponse:
    try:
        service.reset()
    except IntakeError as error:
        raise _refuse(error) from error
    return OkResponse()


@router.post("/stash/{bucket}")
async def stash_put(bucket: Bucket, request: Request, name: FileName) -> StashedFileView:
    """論文ファイルを 1 つ預かる。本文に、PDF そのものを送る。"""
    if not name.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="PDF のファイルを選んでください。")
    data = await read_limited(request, MAX_PDF_BYTES)
    if not data:
        raise HTTPException(status_code=400, detail="ファイルが空です。")
    try:
        file = _stash(request, bucket).put(name, data)
    except StashFull as error:
        detail = (
            "一度に選べる数（または合計の大きさ）を超えました。何回かに分けて登録してください。"
        )
        raise HTTPException(status_code=413, detail=detail) from error
    return StashedFileView(key=file.key, name=file.name, size=len(file.data))


@router.post("/stash/{bucket}/clear")
def stash_clear(bucket: Bucket, request: Request) -> OkResponse:
    _stash(request, bucket).clear()
    return OkResponse()


@router.post("/papers-batch/match")
def batch_match(service: Batch) -> MatchView:
    return service.match()


@router.post("/papers-batch/save")
def batch_save(body: PicksRequest, service: Batch) -> BatchResult:
    try:
        return service.save(body.picks)
    except IntakeError as error:
        raise _refuse(error) from error
