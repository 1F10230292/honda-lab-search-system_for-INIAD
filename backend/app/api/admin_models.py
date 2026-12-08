"""「設定」の、モデルの切り替え・ID とパスワードの変更・保存場所の入口。すべて、ログインが要る。"""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.api.admin_auth import Auth, _set_cookie, require_admin
from app.api.security import api_key_header, require_same_origin
from app.config import AI_TIMEOUT_SECONDS, DEFAULT_CHAT_MODEL, DataPaths
from app.schemas.admin_settings import (
    AccountChange,
    ModelRequest,
    ModelTestResult,
    SettingsView,
    StoragePaths,
)
from app.schemas.student import OkResponse
from app.services.admin_auth import AuthError
from app.services.ask_context import CHAT_MODEL_KEY, AskContext

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])
SameOrigin = Depends(require_same_origin)
ApiKey = Annotated[str, Depends(api_key_header)]
NO_KEY = "管理用の API キーを入れてください（画面の右上）。"
AI_FAILED = "つながりませんでした。API キーとモデルの名前を確かめてください。"


def context_of(request: Request) -> AskContext:
    context: AskContext = request.app.state.ask_context
    return context


Context = Annotated[AskContext, Depends(context_of)]


@router.get("/settings")
def settings(request: Request, context: Context, auth: Auth) -> SettingsView:
    paths: DataPaths = request.app.state.data_paths
    return SettingsView(
        model=context.model_name(),
        default_model=DEFAULT_CHAT_MODEL,
        admin_id=auth.admin_id(),
        paths=StoragePaths(
            database=str(paths.database.resolve()),
            papers=str(paths.papers.resolve()),
            index=str(paths.index.resolve()),
            logs=str(paths.logs.resolve()),
        ),
    )


@router.get("/models")
async def models(request: Request, api_key: ApiKey) -> list[str]:
    """AI-MOP で使えるモデルの一覧（F-A70）。"""
    if not api_key:
        raise HTTPException(status_code=400, detail=NO_KEY)
    try:
        call = request.app.state.model_lister(api_key)
        found: list[str] = await asyncio.wait_for(call, AI_TIMEOUT_SECONDS)
    except Exception:
        # AI からの文は返さない（キーの一部が入りうるため）
        raise HTTPException(status_code=502, detail=AI_FAILED) from None
    return found


@router.post("/models/test", dependencies=[SameOrigin])
async def test_model(body: ModelRequest, context: Context, api_key: ApiKey) -> ModelTestResult:
    if not api_key:
        raise HTTPException(status_code=400, detail=NO_KEY)
    name = body.model or DEFAULT_CHAT_MODEL
    try:
        await asyncio.wait_for(context.engine.check(api_key, name), AI_TIMEOUT_SECONDS)
    except Exception:
        return ModelTestResult(ok=False, text=AI_FAILED)
    return ModelTestResult(ok=True, text=f"{name} につながりました。")


@router.post("/settings/model", dependencies=[SameOrigin])
def set_model(body: ModelRequest, context: Context) -> OkResponse:
    """使うモデルを切り替える。空なら、既定値に戻す。"""
    if body.model:
        context.settings.set(CHAT_MODEL_KEY, body.model)
    else:
        context.settings.delete(CHAT_MODEL_KEY)
    return OkResponse()


@router.post("/settings/account", dependencies=[SameOrigin])
def change_account(body: AccountChange, response: Response, auth: Auth) -> OkResponse:
    """ID とパスワードを変える（F-A71）。パスワードを変えたら、ほかの場所のログインは切る。"""
    try:
        password_changed = auth.change_account(
            body.current_password, body.admin_id, body.new_password
        )
    except AuthError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    if password_changed:
        # いま操作している画面だけは、ログインしたままにする
        _set_cookie(response, auth.start_session())
    return OkResponse()
