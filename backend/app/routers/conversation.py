from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_ai_key
from ..models.user import User
from ..schemas.conversation import (
    ConversationResponse,
    MessageResponse,
    MessageCreate,
)
from ..services.conversation import (
    create_conversation,
    list_conversations,
    list_messages,
    create_message,
    create_message_stream,
)

router = APIRouter()


@router.post("/api/conversations", response_model=ConversationResponse)
def create_conversation_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_conversation(db, current_user.id)


@router.get("/api/conversations", response_model=list[ConversationResponse])
def list_conversations_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_conversations(db, current_user.id)


@router.get(
    "/api/conversations/{conversation_id}/messages",
    response_model=list[MessageResponse],
)
def list_messages_route(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_messages(db, conversation_id, current_user.id)


@router.post(
    "/api/conversations/{conversation_id}/messages",
    response_model=dict[str, MessageResponse],
)
def create_message_route(
    conversation_id: int,
    payload: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    api_key: str = Depends(require_ai_key),
):
    return create_message(db, conversation_id, current_user.id, payload.content, payload.questionId, api_key=api_key)


@router.post("/api/conversations/{conversation_id}/messages/stream")
def create_message_stream_route(
    conversation_id: int,
    payload: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    api_key: str = Depends(require_ai_key),
):
    event_stream = create_message_stream(db, conversation_id, current_user.id, payload.content, payload.questionId, api_key=api_key)
    return StreamingResponse(event_stream(), media_type="text/event-stream")
