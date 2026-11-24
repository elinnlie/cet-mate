import { useState, useEffect } from 'react'
import MessageList from './components/MessageList'
import ChatInput from './components/ChatInput'
import ConversationList from './components/ConversationList'
import AuthPage from './components/AuthPage'
import StudyPage from './components/StudyPage'
import QuizPage from './components/QuizPage'
import AnalyticsPage from './components/AnalyticsPage'
import PlanPage from './components/PlanPage'
import type { Message, Conversation } from './types/chat'
import type { User } from './api/auth'
import { getToken, clearToken, getCurrentUser } from './api/auth'
import {
  getMessages,
  sendMessage,
  createConversation,
  getConversations,
} from './api/chat'

let tempMessageId = -1

function App() {
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState<boolean>(true)
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [activeId, setActiveId] = useState<number | null>(null)
  const [user, setUser] = useState<User | null>(null)
  const [checkingAuth, setCheckingAuth] = useState<boolean>(true)
  const [view, setView] = useState<'study' | 'chat' | 'quiz' | 'analytics' | 'plan'>('study')

  useEffect(() => {
    async function checkLogin() {
      if (!getToken()) {
        setCheckingAuth(false)
        return
      }
      try {
        setUser(await getCurrentUser())
      } catch {
        clearToken()
      } finally {
        setCheckingAuth(false)
      }
    }
    checkLogin()
  }, [])

  useEffect(() => {
    if (!user) return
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
  }, [user])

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

  async function handleSelect(id: number) {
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
      id: tempMessageId--,
      content: content,
      role: 'user',
      status: 'pending',
      createdAt: Date.now(),
    }
    setMessages((prev) => [...prev, newMessage])

    try {
      const result = await sendMessage(content, activeId)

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

  function updateMessageStatus(id: number, status: Message['status']) {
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

  function handleLogout() {
    clearToken()
    setUser(null)
    setMessages([])
    setConversations([])
    setActiveId(null)
  }

  if (checkingAuth) {
    return <div className="auth-page">正在加载…</div>
  }

  if (!user) {
    return (
      <AuthPage
        onSuccess={async () => {
          try {
            setUser(await getCurrentUser())
          } catch {
            clearToken()
          }
        }}
      />
    )
  }

  if (view === 'study') {
    return (
      <StudyPage
        username={user.username}
        onLogout={handleLogout}
        onGoChat={() => setView('chat')}
        onGoQuiz={() => setView('quiz')}
        onGoAnalytics={() => setView('analytics')}
        onGoPlan={() => setView('plan')}
      />
    )
  }

  if (view === 'quiz') {
    return (
      <QuizPage
        onGoStudy={() => setView('study')}
        onGoChat={() => setView('chat')}
        onGoAnalytics={() => setView('analytics')}
        onGoPlan={() => setView('plan')}
        onLogout={handleLogout}
      />
    )
  }

  if (view === 'analytics') {
    return (
      <AnalyticsPage
        onGoStudy={() => setView('study')}
        onGoQuiz={() => setView('quiz')}
        onGoPlan={() => setView('plan')}
        onLogout={handleLogout}
      />
    )
  }

  if (view === 'plan') {
    return (
      <PlanPage
        onGoStudy={() => setView('study')}
        onGoQuiz={() => setView('quiz')}
        onGoAnalytics={() => setView('analytics')}
        onLogout={handleLogout}
      />
    )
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
        <div className="chat-header">
          <button className="back-study" onClick={() => setView('study')}>
            背单词
          </button>
          <button onClick={() => setView('quiz')}>做题</button>
          <button onClick={() => setView('analytics')}>学情</button>
          <button onClick={() => setView('plan')}>学习计划</button>
          <span>{user.username}</span>
          <button onClick={handleLogout}>退出登录</button>
        </div>
        {loading ? <p>正在加载</p> : <MessageList messages={messages} />}
        <ChatInput onSend={handleSend} />
      </div>
    </div>
  )
}

export default App
