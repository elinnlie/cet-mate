import json

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..ai import chat_stream
from ..context import build_messages, build_system_prompt
from ..models.conversation import Conversation, Message
from ..repositories.conversation import (
    create,
    list_by_user,
    get_by_id,
    list_messages as repo_list_messages,
    add_message,
    touch_conversation,
)


def _to_int(value) -> int:
    return int(value.timestamp() * 1000)


def _conversation_out(row: Conversation) -> dict:
    return {
        "id": row.id,
        "title": row.title,
        "created_at": _to_int(row.created_at),
        "updated_at": _to_int(row.updated_at),
    }


def _message_out(row: Message) -> dict:
    return {
        "id": row.id,
        "role": row.role,
        "content": row.content,
        "status": row.status,
        "created_at": _to_int(row.created_at),
    }


def create_conversation(db: Session, user_id: int) -> dict:
    return _conversation_out(create(db, user_id))


def list_conversations(db: Session, user_id: int) -> list[dict]:
    return [_conversation_out(row) for row in list_by_user(db, user_id)]


def list_messages(db: Session, conversation_id: int, user_id: int) -> list[dict]:
    if get_by_id(db, conversation_id, user_id) is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    return [_message_out(row) for row in repo_list_messages(db, conversation_id)]


def _answer(db: Session, user_id: int, conversation_id: int, content: str, question_id: int | None, api_key: str = ""):
    system = build_system_prompt(db, user_id, question_id)
    messages = build_messages(db, conversation_id, content, system)
    chunks = []
    for delta in chat_stream(messages, api_key=api_key):
        chunks.append(delta)
    return "".join(chunks)


def create_message(db: Session, conversation_id: int, user_id: int, content: str, question_id: int | None = None, api_key: str = "") -> dict:
    conversation = get_by_id(db, conversation_id, user_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="会话不存在")

    if "赌博" in content:
        raise HTTPException(status_code=400, detail="消息包含不允许的内容")

    answer = _answer(db, user_id, conversation_id, content, question_id, api_key=api_key)
    user_message = add_message(db, conversation_id, "user", content)
    assistant_message = add_message(db, conversation_id, "assistant", answer)
    touch_conversation(db, conversation, content[:20])

    db.commit()
    db.refresh(user_message)
    db.refresh(assistant_message)

    return {
        "userMessage": _message_out(user_message),
        "assistantMessage": _message_out(assistant_message),
    }


def _sse(obj: dict) -> str:
    return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"


def friendly_ai_error(exc: Exception) -> str:
    name = type(exc).__name__
    text = str(exc).lower()
    if "Authentication" in name or "401" in text or "invalid" in text:
        return "AI Key 无效或已过期，请在左下角「设置」里重新填写。"
    if "RateLimit" in name or "429" in text:
        return "请求太频繁或额度用完了，稍等一下再试。"
    if "Timeout" in name or "timeout" in text:
        return "AI 响应超时，请稍后再试。"
    return "AI 服务暂时不可用，请稍后再试。"


def create_message_stream(db: Session, conversation_id: int, user_id: int, content: str, question_id: int | None = None, api_key: str = ""):
    conversation = get_by_id(db, conversation_id, user_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    if "赌博" in content:
        raise HTTPException(status_code=400, detail="消息包含不允许的内容")

    system = build_system_prompt(db, user_id, question_id)
    messages = build_messages(db, conversation_id, content, system)

    user_message = add_message(db, conversation_id, "user", content)
    db.commit()
    db.refresh(user_message)

    def event_stream():
        yield _sse({"userMessage": _message_out(user_message)})
        full = ""
        status = "success"
        try:
            for delta in chat_stream(messages, api_key=api_key):
                full += delta
                yield _sse({"delta": delta})
        except Exception as exc:
            # 失败提示只给用户看，标记 failed 后不再进入后续 AI 上下文
            status = "failed"
            tip = friendly_ai_error(exc)
            prefix = "\n\n" if full.strip() else ""
            full += prefix + tip
            yield _sse({"delta": prefix + tip})
        assistant_message = add_message(db, conversation_id, "assistant", full, status=status)
        touch_conversation(db, conversation, content[:20])
        db.commit()
        db.refresh(assistant_message)
        yield _sse({"done": True, "assistantMessage": _message_out(assistant_message)})

    return event_stream
