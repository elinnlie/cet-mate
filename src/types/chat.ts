export interface Message {
  id: number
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
  id: number
  title: string
  createdAt: number
  updatedAt: number
}
