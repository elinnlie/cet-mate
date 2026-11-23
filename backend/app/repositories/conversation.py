import sqlite3

from ..database import get_connection


def insert_conversation(
    conversation_id: str,
    title: str,
    created_at: int,
    updated_at: int,
):
    conn = get_connection()

    try:
        conn.execute(
            """
            INSERT INTO conversations (
                id,
                title,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (conversation_id, title, created_at, updated_at),
        )

        conn.commit()

    finally:
        conn.close()


def get_conversations():
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT id, title, created_at, updated_at
            FROM conversations
            ORDER BY updated_at DESC
            """).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_conversation(conversation_id: str):
    conn = get_connection()
    try:
        return conn.execute(
            "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
    finally:
        conn.close()


def get_messages(conversation_id: str):
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, role, content, status, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY created_at ASC, rowid ASC
            """,
            (conversation_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def insert_messages(user_message, assistant_message):
    conn = get_connection()
    conversation_id = user_message["conversation_id"]
    try:
        conn.execute("BEGIN")
        conn.executemany(
            """
            INSERT INTO messages (id, conversation_id, role, content, status, created_at)
            VALUES (:id, :conversation_id, :role, :content, :status, :created_at)
            """,
            [user_message, assistant_message],
        )
        conn.execute(
            """
            UPDATE conversations
            SET title = CASE WHEN title = '新会话' THEN ? ELSE title END,
                updated_at = ?
            WHERE id = ?
            """,
            (user_message["content"][:20], assistant_message["created_at"], conversation_id),
        )
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()
