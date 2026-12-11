"""会話の履歴の入口。見られるのは、ログインしている本人のものだけ（F-S72）。"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request

from app.api.account import Student
from app.api.security import require_same_origin
from app.schemas.account import ConversationDetail, ConversationSummary
from app.schemas.paper_history import PaperChatHistory, PaperChatSummary
from app.schemas.student import OkResponse
from app.services.history_service import HistoryService

router = APIRouter(prefix="/api/history", dependencies=[Depends(require_same_origin)])
ThesisId = Annotated[str, Path(pattern=r"^T[0-9]{3,6}$")]
ConversationId = Annotated[str, Path(pattern=r"^[A-Za-z0-9-]{8,64}$")]
NOT_FOUND = "その会話は見つかりません。"


def history_of(request: Request) -> HistoryService:
    service: HistoryService = request.app.state.history
    return service


History = Annotated[HistoryService, Depends(history_of)]


@router.get("")
async def list_conversations(user: Student, history: History) -> list[ConversationSummary]:
    return history.conversations.list_for(user.id)


@router.get("/papers")
async def list_paper_chats(user: Student, history: History) -> list[PaperChatSummary]:
    return history.paper_summaries(user.id)


@router.get("/papers/{thesis_id}")
async def get_paper_chat(thesis_id: ThesisId, user: Student, history: History) -> PaperChatHistory:
    found = history.paper_history(user.id, thesis_id)
    if found is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return found


@router.delete("/papers/{thesis_id}")
async def delete_paper_chat(thesis_id: ThesisId, user: Student, history: History) -> OkResponse:
    history.paper_chats.delete(user.id, thesis_id)
    return OkResponse()


@router.get("/{conversation_id}")
async def get_conversation(
    conversation_id: ConversationId, user: Student, history: History
) -> ConversationDetail:
    detail = history.detail(user.id, conversation_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return detail


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: ConversationId, user: Student, history: History
) -> OkResponse:
    if not history.conversations.delete(user.id, conversation_id):
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return OkResponse()


@router.delete("")
async def delete_all(user: Student, history: History) -> OkResponse:
    history.conversations.delete_all(user.id)
    history.paper_chats.delete(user.id)
    return OkResponse()
