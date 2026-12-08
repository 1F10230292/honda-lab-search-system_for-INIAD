"""「設定」の入出力。画面側の型（frontend/src/api/settingsTypes.ts）と一致させる。"""

from pydantic import BaseModel, Field


class StoragePaths(BaseModel):
    """データの保存場所（F-A72）。バックアップは、この 4 つをコピーする。"""

    database: str
    papers: str
    index: str
    logs: str


class SettingsView(BaseModel):
    model: str
    default_model: str
    admin_id: str
    paths: StoragePaths


class ModelRequest(BaseModel):
    """空なら、既定値に戻す。"""

    model: str = Field(max_length=100, pattern=r"^[A-Za-z0-9._:/-]*$")


class ModelTestResult(BaseModel):
    ok: bool
    text: str


class AccountChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    admin_id: str = Field(min_length=1, max_length=50)
    # 空なら、パスワードは変えない
    new_password: str = Field(default="", max_length=200)
