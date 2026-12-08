"""「要点・索引」と「やること」の入出力。画面側の型（frontend/src/api/buildTypes.ts）と一致させる。"""

from typing import Literal

from pydantic import BaseModel

BuildKind = Literal["summaries", "index", "both"]
# none：まだ作っていない／stale：作ったあとで卒論が変わった／fresh：最新
IndexState = Literal["none", "stale", "fresh"]


class BuildJobView(BaseModel):
    kind: BuildKind
    finished: bool
    done: int
    total: int
    text: str
    warn: bool


class BuildStatus(BaseModel):
    # 要点が無く、アブストラクトはある卒論（まとめて作れる数）
    no_summary: int
    approved: int
    index_state: IndexState
    indexed: int
    index_created_at: str
    job: BuildJobView | None


class TodoItem(BaseModel):
    """いま必要な作業（F-A10）。tab は、その作業をする画面。"""

    tab: Literal["intake", "pending", "build"]
    text: str
