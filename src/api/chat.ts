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

  return data as ChatResponse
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
