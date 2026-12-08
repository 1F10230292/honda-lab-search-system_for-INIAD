"""論文ファイルの入出力。画面側の型（frontend/src/api/paperTypes.ts）と一致させる。"""

from pydantic import BaseModel


class PaperInfo(BaseModel):
    thesis_id: str
    title: str
    pages: int


class PaperText(BaseModel):
    page: int
    text: str
