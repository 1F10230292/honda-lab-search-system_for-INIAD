"""「利用状況」の入口。すべて、ログインが要る。"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.api.admin_auth import require_admin
from app.api.security import require_same_origin
from app.schemas.student import OkResponse
from app.schemas.usage import LabelRequest, UsageView
from app.services.usage_service import UsageService

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])


def usage_of(request: Request) -> UsageService:
    service: UsageService = request.app.state.usage
    return service


Usage = Annotated[UsageService, Depends(usage_of)]


@router.get("/usage")
def usage(service: Usage) -> UsageView:
    return service.view()


@router.post("/usage/label", dependencies=[Depends(require_same_origin)])
def set_label(body: LabelRequest, service: Usage) -> OkResponse:
    """条件の名前（例：改善前／改善後）を付ける。以後の記録に付く（F-A62）。"""
    service.set_label(body.label)
    return OkResponse()


@router.get("/research.zip")
def research_zip(service: Usage) -> Response:
    headers = {
        "Content-Disposition": 'attachment; filename="research.zip"',
        "Cache-Control": "no-store",
    }
    return Response(service.research_zip(), media_type="application/zip", headers=headers)
