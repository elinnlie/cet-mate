import sqlite3
from uuid import uuid4
from time import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator
from .database import get_connection, init_db
from .routers.conversation import router as conversation_router
from .routers.auth import router as auth_router

app = FastAPI()
app.include_router(conversation_router)
app.include_router(auth_router)


DEFAULT_CONVERSATION_ID = "conv_default"


class ChatRequest(BaseModel):
    content: str = Field(min_length=1, max_length=1000)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("消息不能为空")

        return value


def ensure_default_conversation():
    conn = get_connection()
    try:
        now = int(time() * 1000)
        conn.execute(
            """
            INSERT OR IGNORE INTO conversations (id, title, created_at, updated_at)
            VALUES (?, '新会话', ?, ?)
            """,
            (DEFAULT_CONVERSATION_ID, now, now),
        )
        conn.commit()
    finally:
        conn.close()


def row_to_message(row):
    return {
        "id": row["id"],
        "role": row["role"],
        "content": row["content"],
        "status": row["status"],
        "createdAt": row["created_at"],
    }


init_db()
ensure_default_conversation()


@app.get("/api/messages")
def get_messages():
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, role, content, status, created_at FROM (
                SELECT id, role, content, status, created_at, rowid AS rid
                FROM messages
                WHERE conversation_id = ?
                ORDER BY rid DESC
                LIMIT 10
            )
            ORDER BY rid ASC
            """,
            (DEFAULT_CONVERSATION_ID,),
        ).fetchall()

        return [row_to_message(row) for row in rows]
    finally:
        conn.close()


@app.post("/api/chat")
def chat(request: ChatRequest):
    now = int(time() * 1000)

    if "赌博" in request.content:
        raise HTTPException(status_code=400, detail="消息包含不允许的内容")

    user_message = {
        "id": str(uuid4()),
        "role": "user",
        "content": request.content,
        "status": "success",
        "created_at": now,
    }

    reply = f"你刚刚说的是：{request.content}"

    ai_message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": reply,
        "status": "success",
        "created_at": int(time() * 1000),
    }

    conn = get_connection()
    try:
        conn.execute("BEGIN")

        conn.executemany(
            """
            INSERT INTO messages (id, conversation_id, role, content, status, created_at)
            VALUES (:id, :conversation_id, :role, :content, :status, :created_at)
            """,
            [
                {**user_message, "conversation_id": DEFAULT_CONVERSATION_ID},
                {**ai_message, "conversation_id": DEFAULT_CONVERSATION_ID},
            ],
        )

        conn.execute(
            """
            UPDATE conversations
            SET title = CASE WHEN title = '新会话' THEN ? ELSE title END,
                updated_at = ?
            WHERE id = ?
            """,
            (request.content[:20], ai_message["created_at"], DEFAULT_CONVERSATION_ID),
        )

        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {
        "userMessage": {
            "id": user_message["id"],
            "role": user_message["role"],
            "content": user_message["content"],
            "status": user_message["status"],
            "createdAt": user_message["created_at"],
        },
        "assistantMessage": {
            "id": ai_message["id"],
            "role": ai_message["role"],
            "content": ai_message["content"],
            "status": ai_message["status"],
            "createdAt": ai_message["created_at"],
        },
    }
