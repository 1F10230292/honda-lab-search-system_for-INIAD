"""「承認待ち」の入口。すべて、ログインが要る。"""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.admin_auth import require_admin
from app.api.security import api_key_header, require_same_origin
from app.config import AI_TIMEOUT_SECONDS
from app.schemas.review import ReviewList, ReviewRequest
from app.schemas.student import OkResponse
from app.schemas.thesis import ThesisStatus
from app.services.ask_context import AskContext
from app.services.review_service import ReviewError, ReviewService

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])
SameOrigin = Depends(require_same_origin)
AI_FAILED = "要点を作れませんでした。API キーとモデルを確かめてください。"


def review_of(request: Request) -> ReviewService:
    service: ReviewService = request.app.state.review
    return service


Review = Annotated[ReviewService, Depends(review_of)]
ApiKey = Annotated[str, Depends(api_key_header)]


@router.get("/pending")
def pending(service: Review) -> ReviewList:
    return service.listing()


@router.post("/theses/{thesis_id}/review", dependencies=[SameOrigin])
def review(thesis_id: str, body: ReviewRequest, service: Review) -> OkResponse:
    try:
        service.review(thesis_id, body)
    except ReviewError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return OkResponse()


@router.post("/theses/{thesis_id}/summarize", dependencies=[SameOrigin])
async def summarize(
    thesis_id: str, request: Request, service: Review, api_key: ApiKey
) -> OkResponse:
    """承認待ちの卒論の、要点の下書きを AI で作って入れる（F-A51）。あとから直せる。"""
    thesis = service.theses.get(thesis_id)
    if thesis is None or thesis.status is not ThesisStatus.PENDING:
        raise HTTPException(status_code=404, detail="承認待ちの卒論ではありません。")
    if not api_key:
        raise HTTPException(status_code=400, detail="管理用の API キーを入れてください。")
    if not thesis.abstract.strip():
        raise HTTPException(status_code=400, detail="アブストラクトが無いので、作れません。")
    context: AskContext = request.app.state.ask_context
    try:
        call = context.engine.summarize(api_key, context.model_name(), thesis.abstract)
        text, _ = await asyncio.wait_for(call, AI_TIMEOUT_SECONDS)
    except Exception:
        # AI からの文は返さない（キーの一部が入りうるため）
        raise HTTPException(status_code=502, detail=AI_FAILED) from None
    service.theses.update(thesis_id, {"summary": text})
    return OkResponse()
