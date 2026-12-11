"""学生画面の入口（設定、質問、操作の記録）。処理の中身は services/ にある。"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from app.api.account import Student
from app.api.history import History
from app.api.security import (
    SavedKeyPolicy,
    effective_api_key,
    require_same_origin,
    saved_key_policy,
)
from app.api.sse import to_sse
from app.repositories.thesis_repository import now_text
from app.schemas.account import SavedTurn
from app.schemas.ask import AskRequest
from app.schemas.log import ActionRecord
from app.schemas.student import ConfigResponse, EventRequest, OkResponse
from app.services.ask_context import AskContext
from app.services.ask_service import stream_answer

router = APIRouter(prefix="/api")

EXAMPLE_QUESTIONS = [
    "画像認識を使った卒論はありますか？",
    "機械学習で予測をした卒論は？",
]


def ask_context(request: Request) -> AskContext:
    context: AskContext = request.app.state.ask_context
    return context


Context = Annotated[AskContext, Depends(ask_context)]


@router.get("/config")
async def get_config(
    request: Request, policy: Annotated[SavedKeyPolicy, Depends(saved_key_policy)]
) -> ConfigResponse:
    # キーそのものは返さない。使えるかどうかだけを知らせる
    stored = policy.key_for(request) != ""
    return ConfigResponse(examples=EXAMPLE_QUESTIONS, stored_key_available=stored)


@router.post("/ask", dependencies=[Depends(require_same_origin)])
async def ask(
    body: AskRequest,
    ctx: Context,
    api_key: Annotated[str, Depends(effective_api_key)],
    user: Student,
    history: History,
) -> StreamingResponse:
    def save(turn: SavedTurn) -> None:
        history.conversations.append_turn(user.id, body.conversation_id, turn)

    events = to_sse(stream_answer(ctx, body, api_key, save))
    # 途中の中継でためこまれると、進み具合が届かない。ためずに流すよう頼む
    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    return StreamingResponse(events, media_type="text/event-stream", headers=headers)


@router.post("/event", dependencies=[Depends(require_same_origin)])
async def record_event(body: EventRequest, ctx: Context, _: Student) -> OkResponse:
    ctx.turn_log.append_action(ActionRecord(time=now_text(), **body.model_dump()))
    return OkResponse()
