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
