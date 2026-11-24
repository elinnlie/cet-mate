import { useState, useEffect } from 'react'
import MessageList from './components/MessageList'
import ChatInput from './components/ChatInput'
import AuthPage from './components/AuthPage'
import StudyPage from './components/StudyPage'
import QuizPage from './components/QuizPage'
import AnalyticsPage from './components/AnalyticsPage'
import PlanPage from './components/PlanPage'
import PlaceholderPage from './components/PlaceholderPage'
import ChatContextBar from './components/ChatContextBar'
import AppShell, { type View } from './components/AppShell'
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
  const [view, setView] = useState<View>('analytics')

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
      setView('chat')
    } catch (error) {
      console.log('创建会话失败', error)
    }
  }

  async function handleSelect(id: number) {
    setActiveId(id)
    setView('chat')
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

  let content
  if (view === 'study') {
    content = <StudyPage />
  } else if (view === 'quiz') {
    content = <QuizPage />
  } else if (view === 'analytics') {
    content = <AnalyticsPage onGoPlan={() => setView('plan')} />
  } else if (view === 'plan') {
    content = <PlanPage onGoAnalytics={() => setView('analytics')} />
  } else if (view === 'listening') {
    content = (
      <PlaceholderPage
        title="听力训练"
        description="音频播放、题目与原文对照，能力到位后开放。"
        features={['音频播放器与倍速控制', '边听边作答', '原文对照与错题回顾']}
      />
    )
  } else if (view === 'writing') {
    content = (
      <PlaceholderPage
        title="写作与翻译"
        description="写完即批改，给出语法、表达和评分建议。"
        features={['作文与翻译输入区', 'AI 批改报告', '优秀表达与修改建议']}
      />
    )
  } else {
    content = (
      <div className="chat">
        <h1>AI 学习助手</h1>
        <ChatContextBar />
        {loading ? <p>正在加载</p> : <MessageList messages={messages} />}
        <ChatInput onSend={handleSend} />
      </div>
    )
  }

  return (
    <AppShell
      view={view}
      onNavigate={setView}
      username={user.username}
      onLogout={handleLogout}
      conversations={conversations}
      activeId={activeId}
      onSelectConversation={handleSelect}
      onCreateConversation={handleCreate}
    >
      {content}
    </AppShell>
  )
}

export default App
