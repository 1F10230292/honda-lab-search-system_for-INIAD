"""AI に返させる形（構造化出力）。UI の JSON は含めない。"""

from typing import Literal

from pydantic import BaseModel, Field


class AgentAnswer(BaseModel):
    kind: Literal["cards", "text"] = Field(
        description="卒論を紹介するなら cards。該当なし・聞き返し・説明や比較なら text"
    )
    text: str = ""
    # 返させるのは番号だけ（書かせる量を減らして、速くするため）
    thesis_ids: list[str] = Field(
        default_factory=list, description="カードにする卒論の番号。関係の強い順"
    )


class FieldGroup(BaseModel):
    name: str = Field(description="質問の言葉に寄せた短い分野名")
    thesis_ids: list[str]


class Grouping(BaseModel):
    fields: list[FieldGroup]
