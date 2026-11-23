import { useState, useEffect } from 'react'
import MessageList from './components/MessageList'
import ChatInput from './components/ChatInput'
import ConversationList from './components/ConversationList'
import type { Message, Conversation } from './types/chat'
import {
  getMessages,
  sendMessage,
  createConversation,
  getConversations,
} from './api/chat'

function App() {
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState<boolean>(true)
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)

  useEffect(() => {
    async function init() {
      try {
        const list = await getConversations()
        setConversations(list)

        if (list.length > 0) {
          setActiveId(list[0].id)
          const data = await getMessages(list[0].id)
          setMessages(data)
        } else {
          const created = await createConversation()
          setConversations([created])
          setActiveId(created.id)
          setMessages([])
        }
      } catch (error) {
        console.log('初始化失败', error)
      } finally {
        setLoading(false)
      }
    }
    init()
  }, [])

  async function handleCreate() {
    try {
      const created = await createConversation()
      setConversations((prev) => [...prev, created])
      setActiveId(created.id)
      setMessages([])
    } catch (error) {
      console.log('创建会话失败', error)
    }
  }

  async function handleSelect(id: string) {
    setActiveId(id)
    try {
      const data = await getMessages(id)
      setMessages(data)
    } catch (error) {
      console.log('切换对话失败', error)
    }
  }

  async function handleSend(content: string) {
    if (!activeId) return
    const newMessage: Message = {
      id: crypto.randomUUID(),
      content: content,
      role: 'user',
      status: 'pending',
      createdAt: Date.now(),
    }
    setMessages((prev) => [...prev, newMessage])

    try {
      const result = await sendMessage(activeId, content)

      setMessages((prev) => {
        const updatedMessages = prev.map((item) =>
          item.id === newMessage.id ? result.userMessage : item,
        )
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
    <div className="app">
      <ConversationList
        conversations={conversations}
        activeId={activeId}
        onSelect={handleSelect}
        onCreate={handleCreate}
      />
      <div className="chat">
        {loading ? <p>正在加载</p> : <MessageList messages={messages} />}
        <ChatInput onSend={handleSend} />
      </div>
    </div>
  )
}

export default App
