# Chat App — Project Snapshot for GPT

> 本文件由本地工作区生成，是当前最新版（后端已重构为双表 + 分层目录）。
> 复制整份给 GPT 即可获得完整上下文。

## Stack

- Frontend: Vite + React 18 + TypeScript
- Backend: FastAPI + SQLite (Python 3.13, isolated venv)
- Dev proxy: /api -> http://127.0.0.1:8000
- Backend entry: `cd backend && fastapi dev app/main.py`

## Directory tree (CURRENT)

```text
chat-day1/
├── .vscode/settings.json
├── backend/
│   ├── app/
│   │   ├── __init__.py          (empty)
│   │   ├── database.py          <- 连接 + 建表(conversations/messages)
│   │   ├── main.py              <- FastAPI 入口 + 现有 2 个接口
│   │   ├── routers/__init__.py  (empty, 待写)
│   │   ├── schemas/__init__.py  (empty, 待写)
│   │   ├── services/__init__.py (empty, 待写)
│   │   └── repositories/__init__.py (empty, 待写)
│   ├── main.py                  (DEPRECATED: 旧单表版本, 勿参考)
│   ├── chat.db                  (新双表库)
│   ├── chat.db.bak              (旧库备份)
│   └── requirements.txt
├── src/
│   ├── api/chat.ts
│   ├── components/
│   │   ├── ChatInput.tsx
│   │   ├── MessageItem.tsx
│   │   └── MessageList.tsx
│   ├── types/chat.ts
│   ├── App.tsx
│   ├── index.css
│   └── main.tsx
├── .gitignore
├── .prettierrc
├── PROJECT_FOR_GPT.md
├── index.html
├── package.json
├── tsconfig.json
└── vite.config.ts
```

## Implemented API (current, in app/main.py)

- `GET  /api/messages`   -> 返回默认会话最后 10 条消息（字段 createdAt 驼峰）
- `POST /api/chat`       -> 发送一条消息，返回 {userMessage, assistantMessage}

## NOT implemented yet (next step)

- `POST /api/conversations`
- `GET  /api/conversations`
- `GET  /api/conversations/{id}/messages`
- `POST /api/conversations/{id}/messages`

## Design notes

- DB 内部字段用下划线 created_at；API 对外转驼峰 createdAt，前端零改动。
- 目前用固定默认会话 id='conv_default' 过渡（前端还不传 conversation_id）。
- PRAGMA foreign_keys=ON 已开启，ON DELETE CASCADE 级联删除生效。
- 第一条用户消息会自动成为会话标题（截取前 20 字）。

## Files

### `package.json`

```json
{
  "name": "chat-day1",
  "private": true,
  "version": "0.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@types/react": "^18.3.12",
    "@types/react-dom": "^18.3.1",
    "@vitejs/plugin-react": "^5.2.0",
    "prettier": "^3.10.1",
    "typescript": "^5.6.3",
    "vite": "^7.3.8"
  }
}
```

### `tsconfig.json`

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "jsx": "react-jsx",
    "strict": true,
    "skipLibCheck": true,
    "isolatedModules": true,
    "resolveJsonModule": true,
    "noEmit": true
  },
  "include": ["src", "vite.config.ts"]
}
```

### `vite.config.ts`

```ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
```

### `index.html`

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Chat Day 1</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

### `.prettierrc`

```
{
  "semi": false,
  "singleQuote": true,
  "tabWidth": 2,
  "trailingComma": "all"
}
```

### `.vscode/settings.json`

```json
{
  "editor.defaultFormatter": "esbenp.prettier-vscode",
  "editor.formatOnSave": true,
  "[typescript]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  },
  "[typescriptreact]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  },
  "[javascript]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  },
  "[json]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  },
  "[css]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  },
  "[python]": {
    "editor.defaultFormatter": "ms-python.black-formatter",
    "editor.formatOnSave": true
  },
  "python.defaultInterpreterPath": "/Users/lijiayue/.workbuddy/binaries/python/envs/default/bin/python",
  "python-envs.defaultEnvManager": "ms-python.python:venv",
  "python-envs.pythonProjects": [
    {
      "path": "/Users/lijiayue/WorkBuddy/2026-11-21-14-46-15/backend",
      "env": "/Users/lijiayue/.workbuddy/binaries/python/envs/default"
    }
  ]
}
```

### `src/main.tsx`

```tsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
```

### `src/App.tsx`

```tsx
import { useState, useEffect } from 'react'
import MessageList from './components/MessageList'
import ChatInput from './components/ChatInput'
import type { Message } from './types/chat'
import { getMessages, sendMessage } from './api/chat'

function App() {
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState<boolean>(true)

  useEffect(() => {
    async function fetchMessage() {
      try {
        const data = await getMessages()
        setMessages(data)
      } catch (error) {
        console.log('加载消息失败', error)
      } finally {
        setLoading(false)
      }
    }
    fetchMessage()
  }, [])

  async function handleSend(content: string) {
    const newMessage: Message = {
      id: crypto.randomUUID(),
      content: content,
      role: 'user',
      status: 'pending',
      createdAt: Date.now(),
    }
    setMessages((prev) => [...prev, newMessage])

    try {
      const result = await sendMessage(content)

      setMessages((prev) => {
        const updatedMessages = prev.map((item) => {
          if (item.id === newMessage.id) {
            return result.userMessage
          }
          return item
        })
        return [...updatedMessages, result.assistantMessage]
      })

    } catch (error) {
      updateMessageStatus(newMessage.id, 'error')
      console.log('发送消息失败', error)
    }
  }

  function updateMessageStatus(id: string, status: Message['status']) {
    setMessages((prev) => {
      return prev.map((item) => {
        if (item.id == id) {
          return {
            ...item,
            status: status,
          }
        }
        return item
      })
    })
  }

  return (
    <div>
      {loading ? <p>正在加载</p> : <MessageList messages={messages} />}
      <ChatInput onSend={handleSend} />
    </div>
  )
}

export default App
```

### `src/types/chat.ts`

```ts
export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  status: 'pending' | 'success' | 'error' | 'streaming'
  createdAt: number
}

export interface ChatResponse {
  userMessage: Message
  assistantMessage: Message
}
```

### `src/api/chat.ts`

```ts
import type { ChatResponse, Message } from '../types/chat'

export async function sendMessage(content: string): Promise<ChatResponse> {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      content: content,
    }),
  })
  if (!response.ok) {
    throw new Error('发送消息失败')
  }

  const data = await response.json()

  return data.assistantMessage as ChatResponse
}

export async function getMessages(): Promise<Message[]> {
  const response = await fetch('/api/messages', {
    method: 'GET',
  })
  if (!response.ok) {
    throw new Error('获取消息失败')
  }

  const data = await response.json()

  return data as Message[]
}
```

### `src/components/ChatInput.tsx`

```tsx
import { useState } from 'react'

interface Props {
  onSend: (content: string) => void
}

function ChatInput(props: Props) {
  const [text, setText] = useState('')

  function handleChange(event: React.ChangeEvent<HTMLInputElement>) {
    setText(event.target.value)
  }

  function handleSend() {
    if (!text.trim()) return
    props.onSend(text)
    setText('')
  }

  return (
    <div>
      <input value={text} onChange={handleChange} placeholder="询问康护云" />
      <button onClick={handleSend}>发送</button>
    </div>
  )
}

export default ChatInput
```

### `src/components/MessageList.tsx`

```tsx
import MessageItem from './MessageItem'
import type { Message } from '../types/chat'

interface Props {
  messages: Message[]
}

function MessageList(props: Props) {
  return (
    <div>
      {props.messages.map((item) => {
        return <MessageItem key={item.id} message={item} />
      })}
    </div>
  )
}

export default MessageList
```

### `src/components/MessageItem.tsx`

```tsx
import type { Message } from '../types/chat'

interface Props {
  message: Message
}

function MessageItem(props: Props) {
  return (
    <div>
      <span>{props.message.role === 'user' ? '我' : '助手'}</span>
      <p>{props.message.content}</p>
    </div>
  )
}

export default MessageItem
```

### `src/index.css`

```css
* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  background: #f5f6f8;
  color: #222;
}

.app {
  max-width: 640px;
  margin: 40px auto;
  height: calc(100vh - 80px);
  padding: 20px;
  display: flex;
  flex-direction: column;
  background: #fff;
  border-radius: 12px;
}

h1 {
  font-size: 18px;
  margin: 0 0 16px;
}

.message-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.message {
  max-width: 80%;
  padding: 10px 12px;
  border-radius: 10px;
  background: #eef1f5;
}

.message.user {
  align-self: flex-end;
  background: #d9e8ff;
}

.message.assistant {
  align-self: flex-start;
}

.role {
  font-size: 12px;
  color: #666;
  margin-bottom: 4px;
}

.content {
  white-space: pre-wrap;
  word-break: break-word;
}

.time {
  font-size: 11px;
  color: #999;
  margin-top: 4px;
}

.chat-input {
  display: flex;
  gap: 8px;
  margin-top: 16px;
}

.chat-input input {
  flex: 1;
  padding: 10px 12px;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 14px;
}

.chat-input button {
  padding: 10px 18px;
  border: 0;
  border-radius: 8px;
  background: #2f6fed;
  color: #fff;
  cursor: pointer;
}
```

### `backend/requirements.txt`

```
fastapi[standard]
```

### `backend/app/__init__.py` — 空文件，包标记

```python

```

### `backend/app/database.py`

```python
from pathlib import Path
import sqlite3
from time import time

DB_PATH = Path(__file__).resolve().parent.parent / "chat.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT '新会话',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('pending', 'streaming', 'success', 'error')),
                created_at INTEGER NOT NULL,
                FOREIGN KEY (conversation_id)
                REFERENCES conversations(id)
                ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_conversation_id
            ON messages(conversation_id)
        """)
        conn.commit()
    finally:
        conn.close()
```

### `backend/app/main.py`

```python
import sqlite3
from uuid import uuid4
from time import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from .database import get_connection, init_db

app = FastAPI()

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
```

### `backend/app/routers/__init__.py` — 空文件，后续写路由

```python

```

### `backend/app/schemas/__init__.py` — 空文件，后续写 Pydantic 模型

```python

```

### `backend/app/services/__init__.py` — 空文件，后续写业务逻辑

```python

```

### `backend/app/repositories/__init__.py` — 空文件，后续写数据库访问

```python

```

### `backend/main.py` — DEPRECATED - 旧单表版本，已被 app/main.py 取代，勿参考

```python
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
```

### `.gitignore`

```
node_modules/
dist/
backend/chat.db
__pycache__/
*.pyc
.DS_Store
.workbuddy/
```
