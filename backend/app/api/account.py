"""学生のログインの入口。学生画面のほかの入口は、すべて require_student を通す（F-S70）。"""

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response

from app.api.security import require_same_origin
from app.schemas.account import (
    PasswordChangeRequest,
    StudentAccountRequest,
    StudentMe,
    StudentUser,
)
from app.schemas.student import OkResponse
from app.services.admin_auth import AuthError
from app.services.student_auth import SESSION_SECONDS, StudentAuth

COOKIE = "thesis_student"
router = APIRouter(prefix="/api/account", dependencies=[Depends(require_same_origin)])


def auth_of(request: Request) -> StudentAuth:
    auth: StudentAuth = request.app.state.student_auth
    return auth


Auth = Annotated[StudentAuth, Depends(auth_of)]
Token = Annotated[str | None, Cookie(alias=COOKIE)]


def require_student(auth: Auth, token: Token = None) -> StudentUser:
    """ログインしていない通信には、卒論も論文も返さない。"""
    user = auth.user_of(token)
    if user is None:
        raise HTTPException(status_code=401, detail="ログインが必要です。")
    return user


Student = Annotated[StudentUser, Depends(require_student)]


def _client(request: Request) -> str:
    return request.client.host if request.client else ""


def _set_cookie(response: Response, token: str) -> None:
    # JavaScript から読めず、ほかのサイトからは送られない Cookie にする
    response.set_cookie(
        COOKIE, token, max_age=SESSION_SECONDS, httponly=True, samesite="strict", path="/"
    )


@router.get("/me")
async def me(auth: Auth, token: Token = None) -> StudentMe:
    user = auth.user_of(token)
    return StudentMe(logged_in=user is not None, login_id=user.login_id if user else "")


@router.post("/signup")
async def signup(
    body: StudentAccountRequest, request: Request, response: Response, auth: Auth
) -> OkResponse:
    try:
        token = auth.sign_up(body.login_id, body.password, _client(request))
    except AuthError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    _set_cookie(response, token)
    return OkResponse()


@router.post("/login")
async def login(
    body: StudentAccountRequest, request: Request, response: Response, auth: Auth
) -> OkResponse:
    try:
        token = auth.log_in(body.login_id, body.password, _client(request))
    except AuthError as error:
        raise HTTPException(status_code=401, detail=str(error)) from error
    _set_cookie(response, token)
    return OkResponse()


@router.post("/logout")
async def logout(response: Response, auth: Auth, token: Token = None) -> OkResponse:
    auth.log_out(token)
    response.delete_cookie(COOKIE, path="/")
    return OkResponse()


@router.post("/password")
async def change_password(
    body: PasswordChangeRequest, response: Response, auth: Auth, user: Student
) -> OkResponse:
    try:
        token = auth.change_password(user, body.current, body.new_password)
    except AuthError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    _set_cookie(response, token)
    return OkResponse()
