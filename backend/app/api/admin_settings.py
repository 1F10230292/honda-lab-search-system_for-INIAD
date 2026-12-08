"""管理画面の設定の入口。すべて、ログインが要る。"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.admin_auth import FONT_KEY, Auth, require_admin
from app.api.security import require_same_origin
from app.schemas.admin_auth import FontSize
from app.schemas.student import OkResponse

router = APIRouter(prefix="/api/admin/settings", dependencies=[Depends(require_admin)])


class FontRequest(BaseModel):
    font: FontSize


@router.post("/font", dependencies=[Depends(require_same_origin)])
async def set_font(body: FontRequest, auth: Auth) -> OkResponse:
    auth.settings.set(FONT_KEY, body.font)
    return OkResponse()
