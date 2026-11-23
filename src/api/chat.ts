import type { ChatResponse, Message } from '../types/chat'
import type { Conversation } from '../types/chat'

export async function sendMessage(
  content: string,
  conversationId: string,
): Promise<ChatResponse> {
  const response = await fetch(
    `/api/conversations/${conversationId}/messages`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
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

export async function getMessages(conversationId: string): Promise<Message[]> {
  const response = await fetch(
    `/api/conversations/${conversationId}/messages`,
    {
      method: 'GET',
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
  })
  if (!response.ok) {
    throw new Error('创建会话失败')
  }

  const data = await response.json()

  return data as Conversation
}
