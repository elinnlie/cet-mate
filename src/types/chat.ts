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

export interface Conversation {
  id: string
  title: string
  createdAt: number
  updatedAt: number
}
