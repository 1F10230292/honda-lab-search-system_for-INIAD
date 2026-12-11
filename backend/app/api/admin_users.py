"""管理画面の「利用者」。会話の中身は返さない（管理者にも見せない。F-A80）。"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path

from app.api.account import Auth
from app.api.admin_auth import require_admin
from app.api.security import require_same_origin
from app.schemas.account import AdminUserRow, TemporaryPassword
from app.schemas.student import OkResponse

router = APIRouter(
    prefix="/api/admin/users",
    dependencies=[Depends(require_admin), Depends(require_same_origin)],
)
UserId = Annotated[str, Path(pattern=r"^[0-9a-f]{16}$")]
NOT_FOUND = "その利用者は見つかりません。"


@router.get("")
async def list_users(auth: Auth) -> list[AdminUserRow]:
    return [AdminUserRow(**dict(row)) for row in auth.users.list_rows()]


@router.post("/{user_id}/reset")
async def reset_password(user_id: UserId, auth: Auth) -> TemporaryPassword:
    temporary = auth.reset_password(user_id)
    if temporary is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return TemporaryPassword(password=temporary)


@router.delete("/{user_id}")
async def delete_user(user_id: UserId, auth: Auth) -> OkResponse:
    if not auth.users.delete(user_id):
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return OkResponse()
