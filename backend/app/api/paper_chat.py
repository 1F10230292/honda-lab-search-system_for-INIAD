"""「AI と話す」の入口。学生に見せてよい論文かを、質問のたびに確かめる。"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.api.account import Student
from app.api.history import History
from app.api.papers import NOT_SERVABLE
from app.api.security import effective_api_key, require_same_origin
from app.api.sse import to_sse
from app.schemas.paper_chat import PaperChatRequest
from app.schemas.paper_history import SavedPaperTurn
from app.services.paper_chat_service import PaperChatContext, stream_paper_chat

router = APIRouter(prefix="/api")


def chat_context(request: Request) -> PaperChatContext:
    context: PaperChatContext = request.app.state.paper_chat
    return context


@router.post("/paper_chat", dependencies=[Depends(require_same_origin)])
async def paper_chat(
    body: PaperChatRequest,
    ctx: Annotated[PaperChatContext, Depends(chat_context)],
    api_key: Annotated[str, Depends(effective_api_key)],
    user: Student,
    history: History,
) -> StreamingResponse:
    if not api_key:
        raise HTTPException(status_code=400, detail="この機能には API キーが必要です。")
    paper = ctx.registry.servable(body.thesis_id)
    if paper is None:
        raise HTTPException(status_code=404, detail=NOT_SERVABLE)

    def save(turn: SavedPaperTurn) -> None:
        history.paper_chats.append_turn(user.id, body.thesis_id, turn)

    events = to_sse(stream_paper_chat(ctx, body, api_key, paper, save))
    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    return StreamingResponse(events, media_type="text/event-stream", headers=headers)
