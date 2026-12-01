import { ensureAiKey } from '../api/aiKey'
import { useEffect, useState } from 'react'
import type { StudySession, Article, WrongWord, WordBook } from '../api/vocabulary'
import WordBookTab from './WordBook'
import {
  getSettings,
  updateSettings,
  createTodaySession,
  getTodaySession,
  submitReview,
  generateArticleStream,
  getArticle,
  listWrongWords,
  addWrongWord,
  removeWrongWord,
  listBooks,
} from '../api/vocabulary'

type Tab = 'study' | 'book' | 'article' | 'wrong' | 'settings'

interface Props {
  tab: Tab
  onTab: (tab: Tab) => void
  level: string
  onLevel: (level: string) => Promise<void>
}

function StudyPage({ tab, onTab, level, onLevel }: Props) {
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

      <main className="study-main">
        {error && <p className="auth-error">{error}</p>}
        {tab === 'study' && (
          <StudyTab session={session} loading={loading} onReviewed={loadSession} />
        )}
        {tab === 'book' && <WordBookTab />}
        {tab === 'article' && <ArticleTab />}
        {tab === 'wrong' && <WrongWordsTab session={session} />}
        {tab === 'settings' && (
          <SettingsTab
            session={session}
            onSaved={loadSession}
            level={level}
            onLevel={onLevel}
          />
        )}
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
  const [books, setBooks] = useState<WordBook[]>([])
  const [book, setBook] = useState('')
  const [goal, setGoal] = useState(20)
  const [bookSaved, setBookSaved] = useState(false)
  const [savingBook, setSavingBook] = useState(false)

  useEffect(() => {
    if (session) {
      const firstPending = session.items.findIndex((i) => i.status === 'pending')
      setIndex(firstPending === -1 ? 0 : firstPending)
      setDone(session.items.filter((i) => i.status === 'completed').length)
      setShowMeaning(false)
    }
  }, [session])

  useEffect(() => {
    Promise.all([getSettings(), listBooks()])
      .then(([s, bs]) => {
        setBook(s.wordBook)
        setGoal(s.dailyNewWordGoal)
        setBooks(bs)
      })
      .catch(() => {})
  }, [])

  async function changeBook(next: string) {
    if (next === book) return
    setSavingBook(true)
    setError('')
    try {
      await updateSettings(goal, next)
      setBook(next)
      setBookSaved(true)
      setTimeout(() => setBookSaved(false), 2000)
    } catch (err) {
      setError(err instanceof Error ? err.message : '切换失败')
    } finally {
      setSavingBook(false)
    }
  }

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
      <div className="study-book-pick">
        <label htmlFor="today-book">背诵词书</label>
        <select
          id="today-book"
          value={book}
          disabled={savingBook || books.length === 0}
          onChange={(e) => void changeBook(e.target.value)}
        >
          {books.map((b) => (
            <option key={b.key} value={b.key}>
              {b.title}（{b.wordCount} 词）
            </option>
          ))}
        </select>
        {bookSaved && <span className="book-saved">已保存，明天生效</span>}
      </div>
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
        <button
          className="word-nav prev"
          disabled={index <= 0}
          onClick={() => { setIndex((i) => i - 1); setShowMeaning(false) }}
          aria-label="上一个单词"
        >
          ‹
        </button>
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
        <button
          className="word-nav next"
          disabled={index >= session.items.length - 1}
          onClick={() => { setIndex((i) => i + 1); setShowMeaning(false) }}
          aria-label="下一个单词"
        >
          ›
        </button>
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
  const [streamText, setStreamText] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function generate() {
    if (!ensureAiKey()) return
    setLoading(true)
    setError('')
    setStreamText('')
    try {
      setArticle(await generateArticleStream((text) => setStreamText(text)))
    } catch (err) {
      setError(err instanceof Error ? err.message : '生成失败')
    } finally {
      setLoading(false)
      setStreamText('')
    }
  }

  const showArticle = article && !streamText

  return (
    <div className="study-card">
      <h2>AI 阅读文章</h2>
      <p className="hint">把今天的目标词写进一篇短文，在上下文里再记一遍。</p>
      {error && <p className="auth-error">{error}</p>}
      {!article && !streamText ? (
        <button className="primary-btn" onClick={generate} disabled={loading}>
          生成今日文章
        </button>
      ) : (
        <>
          {showArticle && (
            <div className="article-meta">
              <span className="coverage">
                目标词覆盖 {article.words.filter((w) => w.appeared).length}/{article.words.length}
              </span>
              <button className="text-btn" onClick={generate} disabled={loading}>
                重新生成
              </button>
            </div>
          )}
          {showArticle && (
            <div className="word-chips">
              {article.words.map((w) => (
                <span key={w.word} className={w.appeared ? 'chip hit' : 'chip miss'}>
                  {w.word} {w.appeared ? `×${w.occurrenceCount}` : '未出现'}
                </span>
              ))}
            </div>
          )}
          <article
            className="article-content"
            dangerouslySetInnerHTML={{
              __html: formatArticle(streamText || article?.content || ''),
            }}
          />
          {loading && <p className="hint">正在生成文章…</p>}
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
  level,
  onLevel,
}: {
  session: StudySession | null
  onSaved: () => void
  level: string
  onLevel: (level: string) => Promise<void>
}) {
  const [goal, setGoal] = useState<number>(20)
  const [book, setBook] = useState('cet4_high')
  const [saved, setSaved] = useState(false)
  const [savingLevel, setSavingLevel] = useState(false)

  useEffect(() => {
    getSettings()
      .then((s) => {
        setGoal(s.dailyNewWordGoal)
        setBook(s.wordBook)
      })
      .catch(() => {})
  }, [])

  async function changeLevel(next: string) {
    if (next === level) return
    setSavingLevel(true)
    try {
      await onLevel(next)
      const s = await getSettings()
      setBook(s.wordBook)
    } catch {
      // 忽略
    } finally {
      setSavingLevel(false)
    }
  }

  async function save() {
    try {
      await updateSettings(goal, book)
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
        <label>考试级别</label>
        <div className="level-switch">
          {(['CET4', 'CET6'] as const).map((lv) => (
            <button
              key={lv}
              className={level === lv ? 'active' : ''}
              disabled={savingLevel}
              onClick={() => void changeLevel(lv)}
            >
              {lv === 'CET4' ? '四级' : '六级'}
            </button>
          ))}
        </div>
        <span className="hint-inline">切换后真题书架与词书默认值会跟着变</span>
      </div>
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
      <div className="setting-row">
        <label htmlFor="book">背诵词书</label>
        <select
          id="book"
          value={book}
          onChange={(e) => setBook(e.target.value)}
        >
          <option value="cet4_high">四级高频词</option>
          <option value="cet6_high">六级高频词</option>
          <option value="cet4_all">四级词汇</option>
          <option value="cet6_all">六级词汇</option>
        </select>
      </div>
      <p className="hint">
        词书按各自顺序背诵：高频词按真题词频，词汇按字母序。当前设置会在明天生成新任务时生效。今日目标：{session?.newWordTarget ?? '-'} 个。
      </p>
      <button className="primary-btn" onClick={save}>
        {saved ? '已保存' : '保存设置'}
      </button>
    </div>
  )
}

export default StudyPage
