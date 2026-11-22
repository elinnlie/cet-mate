import type { Message } from '../types/chat'

export async function sendMessage(
  content: string
): Promise<{ userMessage: Message; assistantMessage: Message }> {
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
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || '发送消息失败')
  }

  const data = await response.json()

  return {
    userMessage: data.userMessage as Message,
    assistantMessage: data.assistantMessage as Message,
  }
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
