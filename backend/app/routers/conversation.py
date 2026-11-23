from fastapi import APIRouter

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
)

router = APIRouter()


@router.post("/api/conversations", response_model=ConversationResponse)
def create_conversation_route():
    return create_conversation()


@router.get("/api/conversations", response_model=list[ConversationResponse])
def list_conversations_route():
    return list_conversations()


@router.get("/api/conversations/{conversation_id}/messages", response_model=list[MessageResponse])
def list_messages_route(conversation_id: str):
    return list_messages(conversation_id)


@router.post("/api/conversations/{conversation_id}/messages", response_model=dict[str, MessageResponse])
def create_message_route(conversation_id: str, payload: MessageCreate):
    return create_message(conversation_id, payload.content)
