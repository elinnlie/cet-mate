from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.conversation import Conversation, Message


def create(db: Session, user_id: int) -> Conversation:
    conversation = Conversation(user_id=user_id, title="新会话")
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def list_by_user(db: Session, user_id: int) -> list[Conversation]:
    return list(
        db.scalars(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
        )
    )


def get_by_id(db: Session, conversation_id: int, user_id: int) -> Conversation | None:
    return db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
    )


def list_messages(db: Session, conversation_id: int) -> list[Message]:
    return list(
        db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id.asc())
        )
    )


def add_message(
    db: Session,
    conversation_id: int,
    role: str,
    content: str,
    status: str = "success",
) -> Message:
    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        status=status,
    )
    db.add(message)
    return message


def touch_conversation(db: Session, conversation: Conversation, title: str) -> None:
    if conversation.title == "新会话":
        conversation.title = title
