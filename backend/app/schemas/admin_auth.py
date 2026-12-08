"""管理者のログインの入出力。画面側の型（frontend/src/api/adminTypes.ts）と一致させる。"""

from typing import Literal

from pydantic import BaseModel, Field

FontSize = Literal["標準", "大", "特大"]
DEFAULT_FONT: FontSize = "大"


class MeResponse(BaseModel):
    setup_needed: bool
    # 最初の設定は、サーバーを動かしている PC で開いたときだけできる
    can_setup: bool
    logged_in: bool
    admin_id: str = ""
    font: FontSize = DEFAULT_FONT
    # 共有モード（暗号化しない通信で、ほかの PC からも開ける）で動いているか（N-08）
    shared: bool = False


class AccountRequest(BaseModel):
    admin_id: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=200)
