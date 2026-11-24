import { useEffect, useState } from 'react'
import type { StudySession, Article, WrongWord } from '../api/vocabulary'
import {
  getSettings,
  updateSettings,
  createTodaySession,
  getTodaySession,
  submitReview,
  generateArticle,
  getArticle,
  listWrongWords,
  addWrongWord,
  removeWrongWord,
} from '../api/vocabulary'

type Tab = 'study' | 'article' | 'wrong' | 'settings'

interface Props {
  username: string
  onLogout: () => void
  onGoChat: () => void
  onGoQuiz: () => void
  onGoAnalytics: () => void
  onGoPlan: () => void
}

function StudyPage({
  username,
  onLogout,
  onGoChat,
  onGoQuiz,
  onGoAnalytics,
  onGoPlan,
}: Props) {
  const [tab, setTab] = useState<Tab>('study')
  const [session, setSession] = useState<StudySession | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    loadSession()
  }, [])

  async function loadSession() {
    setLoading(true)
    setError('')
    try {
      try {
        setSession(await getTodaySession())
      } catch {
        setSession(await createTodaySession())
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载失败')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="study-app">
      <header className="study-header">
        <div className="study-brand">CET Mate · 智能背词</div>
        <div className="study-header-right">
          <span>{username}</span>
          <button onClick={onGoQuiz}>做题</button>
          <button onClick={onGoAnalytics}>学情</button>
          <button onClick={onGoPlan}>学习计划</button>
          <button onClick={onGoChat}>AI 聊天</button>
          <button onClick={onLogout}>退出登录</button>
        </div>
      </header>

      <nav className="study-tabs">
        {(
          [
            ['study', '今日任务'],
            ['article', 'AI 阅读'],
            ['wrong', '易错词本'],
            ['settings', '学习设置'],
          ] as [Tab, string][]
        ).map(([key, label]) => (
          <button
            key={key}
            className={tab === key ? 'active' : ''}
            onClick={() => setTab(key)}
          >
            {label}
          </button>
        ))}
      </nav>

      <main className="study-main">
        {error && <p className="auth-error">{error}</p>}
        {tab === 'study' && (
          <StudyTab session={session} loading={loading} onReviewed={loadSession} />
        )}
        {tab === 'article' && <ArticleTab />}
        {tab === 'wrong' && <WrongWordsTab session={session} />}
        {tab === 'settings' && <SettingsTab session={session} onSaved={loadSession} />}
      </main>
    </div>
  )
}

function StudyTab({
  session,
  loading,
  onReviewed,
}: {
  session: StudySession | null
  loading: boolean
  onReviewed: () => void
}) {
  const [index, setIndex] = useState(0)
  const [showMeaning, setShowMeaning] = useState(false)
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(0)
  const [error, setError] = useState('')

  useEffect(() => {
    if (session) {
      const firstPending = session.items.findIndex((i) => i.status === 'pending')
      setIndex(firstPending === -1 ? 0 : firstPending)
      setDone(session.items.filter((i) => i.status === 'completed').length)
      setShowMeaning(false)
    }
  }, [session])

  if (loading) return <p>正在加载今日任务…</p>
  if (!session) return <p>暂无学习任务</p>
  if (session.items.length === 0) return <p>今天没有可学习的单词</p>

  const item = session.items[index]

  async function review(isCorrect: boolean) {
    if (!item || busy) return
    setBusy(true)
    try {
      await submitReview(item.id, isCorrect)
      setDone((prev) => prev + 1)
      setShowMeaning(false)
      const next = session!.items.findIndex(
        (i, idx) => idx > index && i.status === 'pending',
      )
      if (next === -1) {
        onReviewed()
      } else {
        setIndex(next)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '提交失败')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="study-card">
      <div className="study-progress">
        <span>
          今日进度 {done} / {session.items.length}
        </span>
        <span>
          新词 {session.items.filter((i) => i.itemType === 'new').length} · 复习{' '}
          {session.items.filter((i) => i.itemType === 'review').length}
        </span>
      </div>
      <div className="progress-bar">
        <div style={{ width: `${(done / session.items.length) * 100}%` }} />
      </div>

      {error && <p className="auth-error">{error}</p>}

      <div className="word-card">
        <div className="word-card-head">
          <span className={`word-tag ${item.itemType}`}>
            {item.itemType === 'new' ? '新词' : '复习'}
          </span>
          <span className="word-mastery">掌握度 {item.masteryLevel}/6</span>
        </div>
        <h2 className="word-title">{item.word}</h2>
        {item.phonetic && <p className="word-phonetic">{item.phonetic}</p>}
        {showMeaning ? (
          <div className="word-detail">
            <p className="word-meaning">{item.meaning}</p>
            {item.example && <p className="word-example">{item.example}</p>}
          </div>
        ) : (
          <button className="reveal-btn" onClick={() => setShowMeaning(true)}>
            显示释义
          </button>
        )}
      </div>

      {showMeaning && (
        <div className="review-actions">
          <button className="review-btn again" disabled={busy} onClick={() => review(false)}>
            不认识
          </button>
          <button className="review-btn know" disabled={busy} onClick={() => review(true)}>
            认识
          </button>
        </div>
      )}

      <div className="word-dots">
        {session.items.map((i, idx) => (
          <button
            key={i.id}
            className={idx === index ? 'current' : i.status === 'completed' ? 'done' : ''}
            onClick={() => {
              setIndex(idx)
              setShowMeaning(false)
            }}
          />
        ))}
      </div>
    </div>
  )
}

function ArticleTab() {
  const [article, setArticle] = useState<Article | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function generate() {
    setLoading(true)
    setError('')
    try {
      setArticle(await generateArticle())
    } catch (err) {
      setError(err instanceof Error ? err.message : '生成失败')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="study-card">
      <h2>AI 阅读文章</h2>
      <p className="hint">把今天的目标词写进一篇短文，在上下文里再记一遍。</p>
      {error && <p className="auth-error">{error}</p>}
      {!article ? (
        <button className="primary-btn" onClick={generate} disabled={loading}>
          {loading ? '正在生成…' : '生成今日文章'}
        </button>
      ) : (
        <>
          <div className="article-meta">
            <span className="coverage">
              目标词覆盖 {article.words.filter((w) => w.appeared).length}/{article.words.length}
            </span>
            <button className="text-btn" onClick={generate} disabled={loading}>
              {loading ? '重新生成中…' : '重新生成'}
            </button>
          </div>
          <div className="word-chips">
            {article.words.map((w) => (
              <span key={w.word} className={w.appeared ? 'chip hit' : 'chip miss'}>
                {w.word} {w.appeared ? `×${w.occurrenceCount}` : '未出现'}
              </span>
            ))}
          </div>
          <article
            className="article-content"
            dangerouslySetInnerHTML={{ __html: formatArticle(article.content || '') }}
          />
        </>
      )}
    </div>
  )
}

function formatArticle(content: string): string {
  const escaped = content
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
  return escaped.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br/>')
}

function WrongWordsTab({ session }: { session: StudySession | null }) {
  const [words, setWords] = useState<WrongWord[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    load()
  }, [])

  async function load() {
    try {
      setWords(await listWrongWords())
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载失败')
    }
  }

  async function add(wordId: number) {
    try {
      await addWrongWord(wordId)
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : '添加失败')
    }
  }

  async function remove(wordId: number) {
    try {
      await removeWrongWord(wordId)
      load()
    } catch (err) {
      setError(err instanceof Error ? err.message : '移除失败')
    }
  }

  const candidates = session?.items.filter(
    (i) => !words.some((w) => w.wordId === i.wordId),
  ) || []

  return (
    <div className="study-card">
      <h2>易错词本</h2>
      <p className="hint">把容易忘的词手动收进来，随时可以移出。</p>
      {error && <p className="auth-error">{error}</p>}
      {candidates.length > 0 && (
        <div className="add-wrong">
          <span>今日词加入：</span>
          {candidates.slice(0, 10).map((i) => (
            <button key={i.id} className="chip-btn" onClick={() => add(i.wordId)}>
              + {i.word}
            </button>
          ))}
        </div>
      )}
      {words.length === 0 ? (
        <p className="empty">易错词本是空的</p>
      ) : (
        <div className="wrong-list">
          {words.map((w) => (
            <div key={w.id} className="wrong-item">
              <div>
                <strong>{w.word}</strong> <span className="word-phonetic">{w.meaning}</span>
              </div>
              <button onClick={() => remove(w.wordId)}>移出</button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function SettingsTab({
  session,
  onSaved,
}: {
  session: StudySession | null
  onSaved: () => void
}) {
  const [goal, setGoal] = useState<number>(20)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    getSettings()
      .then((s) => setGoal(s.dailyNewWordGoal))
      .catch(() => {})
  }, [])

  async function save() {
    try {
      await updateSettings(goal)
      setSaved(true)
      setTimeout(() => setSaved(false), 2000)
      onSaved()
    } catch {
      // 忽略
    }
  }

  return (
    <div className="study-card">
      <h2>学习设置</h2>
      <div className="setting-row">
        <label htmlFor="goal">每日新词目标</label>
        <input
          id="goal"
          type="number"
          min={1}
          max={200}
          value={goal}
          onChange={(e) => setGoal(Number(e.target.value))}
        />
        <span>个 / 天</span>
      </div>
      <p className="hint">
        当前设置会在明天生成新任务时生效。今日目标：{session?.newWordTarget ?? '-'} 个。
      </p>
      <button className="primary-btn" onClick={save}>
        {saved ? '已保存' : '保存设置'}
      </button>
    </div>
  )
}

export default StudyPage
