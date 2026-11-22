from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator
from uuid import uuid4
from time import time
from pathlib import Path

import sqlite3

app = FastAPI()

# 数据库文件保存在 backend 目录下
DB_PATH = Path(__file__).with_name("chat.db")


class ChatRequest(BaseModel):
    content: str = Field(min_length=1, max_length=1000)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("消息不能为空")

        return value


# 获取数据库连接
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# 初始化数据库和数据表
def init_db():
    conn = get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                status TEXT NOT NULL,
                createdAt INTEGER NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()


# 启动时初始化数据库
init_db()


# 获取全部聊天记录
@app.get("/api/messages")
def get_messages():
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT id, role, content, status, createdAt FROM (
                SELECT id, role, content, status, createdAt, rowid AS rid
                FROM messages
                ORDER BY rid DESC
                LIMIT 10
            )
            ORDER BY rid ASC
            """).fetchall()

        return [dict(row) for row in rows]
    finally:
        conn.close()


# 发送消息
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
        "createdAt": now,
    }

    reply = f"你刚刚说的是：{request.content}"

    ai_message = {
        "id": str(uuid4()),
        "role": "assistant",
        "content": reply,
        "status": "success",
        "createdAt": int(time() * 1000),
    }

    conn = get_connection()
    try:
        conn.execute("BEGIN")

        conn.executemany(
            """
            INSERT INTO messages (id, role, content, status, createdAt)
            VALUES (:id, :role, :content, :status, :createdAt)
            """,
            [user_message, ai_message],
        )

        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()

    # 返回完整消息对象，而不只是 reply 字符串
    return {"userMessage": user_message, "assistantMessage": ai_message}
