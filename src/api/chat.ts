import { aiHeader } from './aiKey'
import type { ChatResponse, Message } from '../types/chat'
import type { Conversation } from '../types/chat'
import { getToken } from './auth'

function authHeaders(): Record<string, string> {
  const token = getToken()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

export async function sendMessage(
  content: string,
  conversationId: number,
): Promise<ChatResponse> {
  const response = await fetch(
    `/api/conversations/${conversationId}/messages`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...authHeaders(),
        ...aiHeader(),
      },
      body: JSON.stringify({
        content: content,
      }),
    },
  )
  if (!response.ok) {
    throw new Error('发送消息失败')
  }

  const data = await response.json()

  return data as ChatResponse
}

export async function sendMessageStream(
  content: string,
  conversationId: number,
  onDelta: (delta: string) => void,
  questionId?: number | null,
): Promise<ChatResponse> {
  const response = await fetch(
    `/api/conversations/${conversationId}/messages/stream`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...authHeaders(),
        ...aiHeader(),
      },
      body: JSON.stringify({ content, questionId: questionId ?? null }),
    },
  )
  if (!response.ok || !response.body) {
    throw new Error('发送消息失败')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let userMessage: Message | null = null
  let assistantMessage: Message | null = null

  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n\n')
    buffer = parts.pop() ?? ''
    for (const part of parts) {
      const line = part.trim()
      if (!line.startsWith('data:')) continue
      const event = JSON.parse(line.slice(5)) as {
        delta?: string
        done?: boolean
        userMessage?: Message
        assistantMessage?: Message
      }
      if (event.userMessage) userMessage = event.userMessage
      if (event.delta) onDelta(event.delta)
      if (event.assistantMessage) assistantMessage = event.assistantMessage
    }
  }

  if (!userMessage || !assistantMessage) {
    throw new Error('发送消息失败')
  }
  return { userMessage, assistantMessage }
}

export async function getMessages(conversationId: number): Promise<Message[]> {
  const response = await fetch(
    `/api/conversations/${conversationId}/messages`,
    {
      method: 'GET',
      headers: authHeaders(),
    },
  )
  if (!response.ok) {
    throw new Error('获取消息失败')
  }

  const data = await response.json()

  return data as Message[]
}

export async function getConversations(): Promise<Conversation[]> {
  const response = await fetch('/api/conversations', {
    method: 'GET',
    headers: authHeaders(),
  })
  if (!response.ok) {
    throw new Error('获取会话列表失败')
  }

  const data = await response.json()

  return data as Conversation[]
}

export async function createConversation(): Promise<Conversation> {
  const response = await fetch('/api/conversations', {
    method: 'POST',
    headers: authHeaders(),
  })
  if (!response.ok) {
    throw new Error('创建会话失败')
  }

  const data = await response.json()

  return data as Conversation
}
