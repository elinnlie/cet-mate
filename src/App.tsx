import { ensureAiKey } from './api/aiKey'
import { useState, useEffect } from 'react'
import MessageList from './components/MessageList'
import ChatInput from './components/ChatInput'
import AuthPage from './components/AuthPage'
import StudyPage from './components/StudyPage'
import QuizPage, { QUESTION_TYPES } from './components/QuizPage'
import AnalyticsPage from './components/AnalyticsPage'
import PlanPage from './components/PlanPage'
import PlaceholderPage from './components/PlaceholderPage'
import ListeningPage from './components/ListeningPage'
import WritingPage from './components/WritingPage'
import FeedbackPage from './components/FeedbackPage'
import ChatContextBar from './components/ChatContextBar'
import CurrentQuestionCard from './components/CurrentQuestionCard'
import AppShell, { type View } from './components/AppShell'
import type { Message, Conversation } from './types/chat'
import type { User } from './api/auth'
import { getToken, clearToken, getCurrentUser, setCetLevel } from './api/auth'
import { fetchQuestionContext } from './api/question'
import {
  getMessages,
  sendMessageStream,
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
  const [studyTab, setStudyTab] = useState<'study' | 'book' | 'article' | 'wrong' | 'settings'>('study')
  const [quizTab, setQuizTab] = useState<'practice' | 'wrong'>('practice')
  const [quizView, setQuizView] = useState<'shelf' | 'practice'>('shelf')
  const [questionType, setQuestionType] = useState('仔细阅读')
  const [showPdf, setShowPdf] = useState(false)
  const [writingKind, setWritingKind] = useState('writing')
  const [currentQuestionId, setCurrentQuestionId] = useState<number | null>(null)
  const [restoreQuestionId, setRestoreQuestionId] = useState<number | null>(null)
  const [level, setLevel] = useState<string>('CET4')

  useEffect(() => {
    try {
      const raw = localStorage.getItem('cet_current_question_id')
      if (raw) setCurrentQuestionId(Number(raw))
    } catch { /* ignore */ }
  }, [])

  useEffect(() => {
    async function checkLogin() {
      if (!getToken()) {
        setCheckingAuth(false)
        return
      }
      try {
        const u = await getCurrentUser()
        setUser(u)
        if (u.cetLevel) setLevel(u.cetLevel)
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
      goTo('chat')
    } catch (error) {
      console.log('创建会话失败', error)
    }
  }

  async function handleSelect(id: number) {
    setActiveId(id)
    goTo('chat')
    try {
      const data = await getMessages(id)
      setMessages(data)
    } catch (error) {
      console.log('切换对话失败', error)
    }
  }

  async function handleSend(content: string) {
    if (!activeId) return
    if (!ensureAiKey()) return
    const userMsg: Message = {
      id: tempMessageId--,
      content: content,
      role: 'user',
      status: 'pending',
      createdAt: Date.now(),
    }
    const assistantMsg: Message = {
      id: tempMessageId--,
      content: '',
      role: 'assistant',
      status: 'streaming',
      createdAt: Date.now(),
    }
    setMessages((prev) => [...prev, userMsg, assistantMsg])

    try {
      let questionId: number | null = null
      try {
        const raw = localStorage.getItem('cet_current_question_id')
        questionId = raw ? Number(raw) : null
      } catch { /* ignore */ }
      if (questionId) setCurrentQuestionId(questionId)
      const result = await sendMessageStream(content, activeId, (delta) => {
        setMessages((prev) =>
          prev.map((item) =>
            item.id === assistantMsg.id
              ? { ...item, content: item.content + delta }
              : item,
          ),
        )
      }, questionId)

      setMessages((prev) =>
        prev.map((item) => {
          if (item.id === userMsg.id) return result.userMessage
          if (item.id === assistantMsg.id) return result.assistantMessage
          return item
        }),
      )
    } catch (error) {
      updateMessageStatus(userMsg.id, 'error')
      setMessages((prev) => prev.filter((item) => item.id !== assistantMsg.id))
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

  async function handleLevelChange(newLevel: string) {
    await setCetLevel(newLevel)
    setLevel(newLevel)
    if (user) setUser({ ...user, cetLevel: newLevel })
  }

  function handleLogout() {
    clearToken()
    setUser(null)
    setMessages([])
    setConversations([])
    setActiveId(null)
  }

  function goTo(target: View) {
    if (target !== 'quiz') {
      setQuizView('shelf')
      setShowPdf(false)
    }
    setView(target)
  }

  if (checkingAuth) {
    return <div className="auth-page">正在加载…</div>
  }

  if (!user) {
    return (
      <AuthPage
        onSuccess={async () => {
          try {
            const u = await getCurrentUser()
            setUser(u)
            if (u.cetLevel) setLevel(u.cetLevel)
          } catch {
            clearToken()
          }
        }}
      />
    )
  }

  let topbarTools = null
  let content
  if (view === 'study') {
    const tabs: ['study' | 'book' | 'article' | 'wrong' | 'settings', string][] = [
      ['study', '今日任务'],
      ['book', '单词书'],
      ['article', 'AI 阅读'],
      ['wrong', '易错词本'],
      ['settings', '学习设置'],
    ]
    topbarTools = (
      <nav className="topbar-tabs">
        {tabs.map(([key, label]) => (
          <button
            key={key}
            className={studyTab === key ? 'active' : ''}
            onClick={() => setStudyTab(key)}
          >
            {label}
          </button>
        ))}
      </nav>
    )
    content = (
      <StudyPage
        tab={studyTab}
        onTab={setStudyTab}
        level={level}
        onLevel={handleLevelChange}
      />
    )
  } else if (view === 'quiz') {
    topbarTools = (
      <div className="topbar-combo">
        <nav className="topbar-tabs">
          <button
            className={quizTab === 'practice' ? 'active' : ''}
            onClick={() => setQuizTab('practice')}
          >
            做题
          </button>
          <button
            className={quizTab === 'wrong' ? 'active' : ''}
            onClick={() => setQuizTab('wrong')}
          >
            错题本
          </button>
        </nav>
        {quizTab === 'practice' && quizView === 'practice' && (
          <>
            <span className="topbar-divider" />
            <button className="topbar-text" onClick={() => setQuizView('shelf')}>
              ← 返回
            </button>
            <nav className="topbar-tabs topbar-tabs-sub">
              <button
                className={!showPdf ? 'active' : ''}
                onClick={() => setShowPdf(false)}
              >
                做题
              </button>
              <button
                className={showPdf ? 'active' : ''}
                onClick={() => setShowPdf(true)}
              >
                看原卷
              </button>
            </nav>
            {!showPdf && (
              <nav className="topbar-tabs topbar-tabs-sub">
                {QUESTION_TYPES.map((t) => (
                  <button
                    key={t}
                    className={questionType === t ? 'active' : ''}
                    onClick={() => setQuestionType(t)}
                  >
                    {t}
                  </button>
                ))}
              </nav>
            )}
          </>
        )}
      </div>
    )
    content = (
      <QuizPage
        tab={quizTab}
        onTab={setQuizTab}
        view={quizView}
        onView={setQuizView}
        questionType={questionType}
        onQuestionType={setQuestionType}
        showPdf={showPdf}
        onShowPdf={setShowPdf}
        examType={level}
        restoreQuestionId={restoreQuestionId}
        onRestoreDone={() => setRestoreQuestionId(null)}
        onAskAI={(questionId) => {
          try { localStorage.setItem('cet_current_question_id', String(questionId)) } catch { /* ignore */ }
          setCurrentQuestionId(questionId)
          goTo('chat')
        }}
      />
    )
  } else if (view === 'analytics') {
    topbarTools = (
      <button className="topbar-text" onClick={() => setView('plan')}>
        学习计划 →
      </button>
    )
    content = <AnalyticsPage onGoPlan={() => setView('plan')} />
  } else if (view === 'plan') {
    topbarTools = (
      <button className="topbar-text" onClick={() => setView('analytics')}>
        ← 学习总览
      </button>
    )
    content = <PlanPage level={level} />
  } else if (view === 'listening') {
    content = <ListeningPage level={level} />
  } else if (view === 'writing') {
    topbarTools = (
      <nav className="topbar-tabs">
        <button
          className={writingKind === 'writing' ? 'active' : ''}
          onClick={() => setWritingKind('writing')}
        >
          写作
        </button>
        <button
          className={writingKind === 'translation' ? 'active' : ''}
          onClick={() => setWritingKind('translation')}
        >
          翻译
        </button>
      </nav>
    )
    content = <WritingPage kind={writingKind} level={level} onKind={setWritingKind} />
  } else if (view === 'feedback') {
    content = <FeedbackPage />
  } else {
    content = (
      <div className="chat">
        <h1>AI 学习助手</h1>
        <ChatContextBar />
        {currentQuestionId !== null && (
          <CurrentQuestionCard
            questionId={currentQuestionId}
            onJumpToQuiz={() => {
              setRestoreQuestionId(currentQuestionId)
              setQuizTab('practice')
              setQuizView('practice')
              setView('quiz')
            }}
            onClose={() => setCurrentQuestionId(null)}
          />
        )}
        {loading ? <p>正在加载</p> : <MessageList messages={messages} />}
        <ChatInput onSend={handleSend} />
      </div>
    )
  }

  return (
    <AppShell
      view={view}
      topbarTools={topbarTools}
      onNavigate={goTo}
      username={user.username}
      onLogout={handleLogout}
      conversations={conversations}
      activeId={activeId}
      onSelectConversation={handleSelect}
      onCreateConversation={handleCreate}
    >
      {!user.cetLevel && (
        <div className="level-guide-mask">
          <div className="level-guide">
            <h2>选择你的考试级别</h2>
            <p>我们会按你的级别准备真题和词书，之后可在「学习设置」里随时切换。</p>
            <div className="level-guide-choices">
              <button onClick={() => void handleLevelChange('CET4')}>
                <strong>CET4</strong>
                <span>大学英语四级</span>
              </button>
              <button onClick={() => void handleLevelChange('CET6')}>
                <strong>CET6</strong>
                <span>大学英语六级</span>
              </button>
            </div>
          </div>
        </div>
      )}
      {content}
    </AppShell>
  )
}

export default App
