"""学生画面の、質問以外の入出力。"""

from typing import Literal

from pydantic import BaseModel, Field


class ConfigResponse(BaseModel):
    examples: list[str]
    # サーバーの PC 自身で開いたときだけ true になりうる（F-S05）
    stored_key_available: bool


class EventRequest(BaseModel):
    turn_id: str = Field(max_length=40)
    conversation_id: str = Field(pattern=r"^[A-Za-z0-9-]{8,64}$")
    kind: Literal["good", "bad", "read", "download", "chat"]
    thesis_id: str = Field(default="", pattern=r"^(T\d{1,6})?$")
    card_position: int | None = Field(default=None, ge=0, le=100)


class OkResponse(BaseModel):
    ok: bool = True
