"""「要点・索引」と「やること」の入口。ログインが要る。AI を使う処理には、管理用のキーも要る。"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.admin_auth import require_admin
from app.api.security import api_key_header, require_same_origin
from app.schemas.build import BuildKind, BuildStatus, TodoItem
from app.services.admin_theses import AdminTheses
from app.services.build_service import BuildError, BuildService

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])
NO_KEY = "管理用の API キーを入れてください（画面の右上）。"


def build_of(request: Request) -> BuildService:
    service: BuildService = request.app.state.build
    return service


Build = Annotated[BuildService, Depends(build_of)]
ApiKey = Annotated[str, Depends(api_key_header)]


@router.get("/build")
def build_status(service: Build) -> BuildStatus:
    return service.status()


@router.post("/build/{kind}", dependencies=[Depends(require_same_origin)])
def start_build(kind: BuildKind, service: Build, api_key: ApiKey) -> BuildStatus:
    if not api_key:
        raise HTTPException(status_code=400, detail=NO_KEY)
    try:
        service.start(kind, api_key)
    except BuildError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return service.status()


@router.get("/todo")
def todo(request: Request, service: Build) -> list[TodoItem]:
    """いま必要な作業（F-A10）。無ければ、空の並びを返す。"""
    theses: AdminTheses = request.app.state.admin_theses
    overview, status = theses.overview(), service.status()
    items = []
    if overview.searchable + overview.pending + overview.rejected == 0:
        items.append(TodoItem(tab="intake", text="卒論が、まだ登録されていません。"))
    if overview.pending:
        items.append(
            TodoItem(tab="pending", text=f"承認待ちの卒論が {overview.pending} 件あります。")
        )
    if status.no_summary:
        items.append(
            TodoItem(tab="build", text=f"要点が無い卒論が {status.no_summary} 件あります。")
        )
    if status.approved and status.index_state == "none":
        items.append(TodoItem(tab="build", text="索引が、まだ作られていません。"))
    if status.approved and status.index_state == "stale":
        text = "索引が古くなっています（作ったあとで、卒論が変わりました）。"
        items.append(TodoItem(tab="build", text=text))
    return items
