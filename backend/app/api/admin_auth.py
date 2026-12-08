"""管理者のログインの入口。ここ以外の管理用の入口は、すべて require_admin を通す。"""

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response

from app.api.security import THIS_PC, require_same_origin
from app.schemas.admin_auth import DEFAULT_FONT, AccountRequest, MeResponse
from app.schemas.student import OkResponse
from app.services.admin_auth import SESSION_SECONDS, AdminAuth, AuthError

COOKIE = "thesis_admin"
FONT_KEY = "admin_font"
router = APIRouter(prefix="/api/admin")


def auth_of(request: Request) -> AdminAuth:
    auth: AdminAuth = request.app.state.admin_auth
    return auth


Auth = Annotated[AdminAuth, Depends(auth_of)]
Token = Annotated[str | None, Cookie(alias=COOKIE)]


def require_admin(auth: Auth, token: Token = None) -> None:
    """ログインしていない通信には、何も返さず、何も変えない（N-05）。"""
    if not auth.is_logged_in(token):
        raise HTTPException(status_code=401, detail="ログインが必要です。")


def _client(request: Request) -> str:
    return request.client.host if request.client else ""


def _set_cookie(response: Response, token: str) -> None:
    # JavaScript から読めず、ほかのサイトからは送られない Cookie にする（F-A03）
    response.set_cookie(
        COOKIE, token, max_age=SESSION_SECONDS, httponly=True, samesite="strict", path="/"
    )


@router.get("/me")
async def me(request: Request, auth: Auth, token: Token = None) -> MeResponse:
    logged_in = auth.is_logged_in(token)
    font = auth.settings.get(FONT_KEY) or DEFAULT_FONT
    return MeResponse(
        setup_needed=not auth.is_set_up(),
        can_setup=_client(request) in THIS_PC,
        logged_in=logged_in,
        admin_id=auth.admin_id() if logged_in else "",
        font=font if font in ("標準", "大", "特大") else DEFAULT_FONT,
        shared=request.app.state.saved_key_policy.shared,
    )


@router.post("/setup", dependencies=[Depends(require_same_origin)])
async def setup(
    body: AccountRequest, request: Request, response: Response, auth: Auth
) -> OkResponse:
    if auth.is_set_up():
        raise HTTPException(status_code=409, detail="すでに設定されています。")
    if _client(request) not in THIS_PC:
        detail = "最初の設定は、サーバーを動かしている PC で行ってください。"
        raise HTTPException(status_code=403, detail=detail)
    try:
        auth.set_account(body.admin_id, body.password)
    except AuthError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    _set_cookie(response, auth.start_session())
    return OkResponse()


@router.post("/login", dependencies=[Depends(require_same_origin)])
async def login(
    body: AccountRequest, request: Request, response: Response, auth: Auth
) -> OkResponse:
    try:
        token = auth.log_in(body.admin_id, body.password, _client(request))
    except AuthError as error:
        raise HTTPException(status_code=401, detail=str(error)) from error
    _set_cookie(response, token)
    return OkResponse()


@router.post("/logout", dependencies=[Depends(require_same_origin)])
async def logout(response: Response, auth: Auth, token: Token = None) -> OkResponse:
    auth.log_out(token)
    response.delete_cookie(COOKIE, path="/")
    return OkResponse()
