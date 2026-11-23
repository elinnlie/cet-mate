from time import time
from uuid import uuid4
from fastapi import HTTPException
from ..ai import ask_ai

from ..repositories.conversation import (
    insert_conversation,
    get_conversations,
    get_messages,
    insert_messages,
    get_conversation,
)


def create_conversation():
    now = int(time() * 1000)

    conversation = {
        "id": str(uuid4()),
        "title": "新会话",
        "created_at": now,
        "updated_at": now,
    }

    insert_conversation(
        conversation["id"],
        conversation["title"],
        conversation["created_at"],
        conversation["updated_at"],
    )

    return conversation


def list_conversations():
    return get_conversations()


def list_messages(conversation_id: str):
    return get_messages(conversation_id)


def create_message(conversation_id: str, content: str):
    if get_conversation(conversation_id) is None:
        raise HTTPException(status_code=404, detail="会话不存在")

    if "赌博" in content:
        raise HTTPException(status_code=400, detail="消息包含不允许的内容")

    now = int(time() * 1000)
    user_message = {
        "id": str(uuid4()),
        "conversation_id": conversation_id,
        "role": "user",
        "content": content,
        "status": "success",
        "created_at": now,
    }
    assistant_message = {
        "id": str(uuid4()),
        "conversation_id": conversation_id,
        "role": "assistant",
        "content": ask_ai(content),
        "status": "success",
        "created_at": int(time() * 1000),
    }

    insert_messages(user_message, assistant_message)

    return {"userMessage": user_message, "assistantMessage": assistant_message}
