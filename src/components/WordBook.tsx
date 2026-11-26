import { useEffect, useState } from 'react'
import { listBooks, listBookWords } from '../api/vocabulary'
import type { WordBook, BookWord } from '../api/vocabulary'

function WordBookTab() {
  const [books, setBooks] = useState<WordBook[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [activeKey, setActiveKey] = useState('')
  const [title, setTitle] = useState('')
  const [items, setItems] = useState<BookWord[]>([])
  const [page, setPage] = useState(0)
  const [hasMore, setHasMore] = useState(false)
  const [total, setTotal] = useState(0)
  const [appending, setAppending] = useState(false)
  const [expandedId, setExpandedId] = useState<number | null>(null)

  useEffect(() => {
    listBooks()
      .then(setBooks)
      .catch((err) => setError(err instanceof Error ? err.message : '加载失败'))
      .finally(() => setLoading(false))
  }, [])

  async function openBook(book: WordBook) {
    setActiveKey(book.key)
    setTitle(book.title)
    setError('')
    try {
      const first = await listBookWords(book.key, 1)
      setItems(first.items)
      setTotal(first.total)
      setPage(1)
      setHasMore(first.hasMore)
      setExpandedId(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载失败')
    }
  }

  async function loadMore() {
    if (!activeKey || appending) return
    setAppending(true)
    try {
      const next = await listBookWords(activeKey, page + 1)
      setItems((prev) => [...prev, ...next.items])
      setPage(next.page)
      setHasMore(next.hasMore)
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载失败')
    } finally {
      setAppending(false)
    }
  }

  if (loading) return <p>正在加载单词书…</p>
  if (error && items.length === 0) return <p className="auth-error">{error}</p>

  if (!activeKey) {
    return (
      <div className="book-shelf">
        <p className="quiz-shelf-sub">选择一本单词书开始浏览</p>
        <div className="book-grid">
          {books.map((b) => (
            <button key={b.key} className="book-card" onClick={() => openBook(b)}>
              <span className="book-title">{b.title}</span>
              <span className="book-desc">{b.description}</span>
              <span className="book-count">{b.wordCount} 词</span>
            </button>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="wordbook">
      <div className="wordbook-head">
        <button className="wordbook-back" onClick={() => setActiveKey('')}>
          ← 返回
        </button>
        <span className="wordbook-title">{title}</span>
        <span className="wordbook-total">{total} 词</span>
      </div>
      {error && <p className="auth-error">{error}</p>}
      <div className="wordbook-list">
        {items.map((w) => (
          <div
            key={w.id}
            className={expandedId === w.id ? 'wordbook-item open' : 'wordbook-item'}
            onClick={() => setExpandedId(expandedId === w.id ? null : w.id)}
          >
            <div className="wordbook-row">
              <span className="wordbook-word">{w.word}</span>
              {w.frequency !== null && (
                <span className="wordbook-freq">出现 {w.frequency} 次</span>
              )}
            </div>
            {expandedId === w.id && (
              <div className="wordbook-detail">
                {w.phonetic && <p className="word-phonetic">{w.phonetic}</p>}
                <p className="wordbook-meaning">{w.meaning}</p>
                {w.example && <p className="wordbook-example">{w.example}</p>}
              </div>
            )}
          </div>
        ))}
      </div>
      {hasMore && (
        <button className="wordbook-more" onClick={loadMore} disabled={appending}>
          {appending ? '加载中…' : '加载更多'}
        </button>
      )}
    </div>
  )
}

export default WordBookTab
