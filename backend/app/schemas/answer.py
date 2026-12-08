"""AI に返させる形（構造化出力）。UI の JSON は含めない。"""

from typing import Literal

from pydantic import BaseModel, Field


class Pick(BaseModel):
    """カードにする卒論 1 件。"""

    thesis_id: str
    headline: str = Field(description="質問の言葉を使い、その卒論が何をしたかを 1 行で書く")
    tags: list[str] = Field(default_factory=list, description="質問と卒論の近い点。2〜3 個")


class AgentAnswer(BaseModel):
    kind: Literal["cards", "text"] = Field(
        description="卒論を紹介するなら cards。該当なし・聞き返し・説明や比較なら text"
    )
    text: str = ""
    picks: list[Pick] = Field(default_factory=list)


class FieldGroup(BaseModel):
    name: str = Field(description="質問の言葉に寄せた短い分野名")
    thesis_ids: list[str]


class Grouping(BaseModel):
    fields: list[FieldGroup]
