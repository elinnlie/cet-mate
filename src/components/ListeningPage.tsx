import { ensureAiKey } from '../api/aiKey'
import { useEffect, useRef, useState } from 'react'
import {
  explainQuestion,
  fetchPapers,
  fetchQuestions,
  submitAnswers,
  type AnswerResult,
  type Explanation,
  type Paper,
  type Question,
} from '../api/question'
import { audioUrl, fetchAudioStatus } from '../api/audio'
import { listeningMarks } from '../data/listeningMarks'

type ListeningSession = {
  key: string
  label: string
  paperId: number
  year: number
  month: number
  setNo: number
}

function formatTime(sec: number) {
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${m}:${String(s).padStart(2, '0')}`
}

function sessionAudioKey(s: ListeningSession, level?: string) {
  const prefix = level === 'CET6' ? 'CET6-' : ''
  return `${prefix}${s.year}-${String(s.month).padStart(2, '0')}-${s.setNo}`
}

function ListeningPage({ level }: { level: string }) {
  const [view, setView] = useState<'shelf' | 'practice'>('shelf')
  const [sessions, setSessions] = useState<ListeningSession[]>([])
  const [sessionKey, setSessionKey] = useState('')
  const [questions, setQuestions] = useState<Question[]>([])
  const [answers, setAnswers] = useState<Record<number, string>>({})
  const [result, setResult] = useState<AnswerResult[] | null>(null)
  const [accuracy, setAccuracy] = useState<number | null>(null)
  const [explanations, setExplanations] = useState<Record<number, Explanation>>({})
  const [loadingExplain, setLoadingExplain] = useState<number | null>(null)
  const [audioOk, setAudioOk] = useState<Record<string, boolean> | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const audioRef = useRef<HTMLAudioElement>(null)

  useEffect(() => {
    if (!level) return
    setSessions([])
    fetchPapers(level)
      .then((list) => {
        const byKey = new Map<string, Paper>()
        list.forEach((p) => {
          const key = `${p.year}-${p.month}`
          const cur = byKey.get(key)
          if (!cur || p.setNo < cur.setNo) byKey.set(key, p)
        })
        const lvName = level === 'CET6' ? '六级' : '四级'
        const ss = Array.from(byKey.entries())
          .map(([key, p]) => ({
            key,
            label: `${String(p.year).slice(2)}年${p.month}月听力（${lvName}）`,
            paperId: p.id,
            year: p.year,
            month: p.month,
            setNo: p.setNo,
          }))
          .sort((a, b) => b.year - a.year || b.month - a.month)
        setSessions(ss)
      })
      .catch((err) => setError(err instanceof Error ? err.message : '加载试卷失败'))
    fetchAudioStatus().then(setAudioOk).catch(() => setAudioOk({}))
  }, [level])

  const shelfSessions = [...sessions].sort((a, b) => {
    const aHas = audioOk !== null && audioOk[sessionAudioKey(a, level)] === true
    const bHas = audioOk !== null && audioOk[sessionAudioKey(b, level)] === true
    if (aHas !== bHas) return aHas ? -1 : 1
    return b.year - a.year || b.month - a.month
  })

  const session = sessions.find((s) => s.key === sessionKey) ?? null
  const audioKey = session ? sessionAudioKey(session, level) : ''
  const hasAudio = audioOk === null ? false : audioOk[audioKey] === true
  const marks = listeningMarks[audioKey]

  useEffect(() => {
    if (view !== 'practice' || !sessionKey) return
    const s = sessions.find((x) => x.key === sessionKey)
    if (!s) return
    fetchQuestions(undefined, '听力理解', s.paperId)
      .then((list) => {
        setQuestions(list)
        setAnswers({})
        setResult(null)
        setAccuracy(null)
        setExplanations({})
        if (audioRef.current) {
          audioRef.current.pause()
          audioRef.current.currentTime = 0
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : '加载听力题失败'))
  }, [sessionKey, view])

  // 按官方题号区间分组，跳转按钮索引与 listeningMarks 的组序对齐
  const LEVEL_GROUPS: [number, number][] = level === 'CET6'
    ? [[1, 4], [5, 8], [9, 12], [13, 16], [17, 19], [20, 22], [23, 25]]
    : [[1, 2], [3, 4], [5, 7], [8, 11], [12, 15], [16, 18], [19, 21], [22, 25]]
  const byRange: Question[][] = LEVEL_GROUPS.map(() => [])
  const tail: Question[] = []
  questions.forEach((q) => {
    const gi = LEVEL_GROUPS.findIndex(([lo, hi]) => q.questionNo >= lo && q.questionNo <= hi)
    if (gi >= 0) byRange[gi].push(q)
    else tail.push(q)
  })
  // markIndex 对应 listeningMarks 数组下标；超出官方区间的题合并到末尾组（无时间戳）
  const groups: { markIndex: number; items: Question[] }[] = []
  byRange.forEach((items, i) => {
    if (items.length) groups.push({ markIndex: i, items })
  })
  if (tail.length) groups.push({ markIndex: -1, items: tail })
  const visibleGroups = groups

  const resultMap = result ? new Map(result.map((r) => [r.questionId, r])) : null
  const answeredCount = Object.keys(answers).length

  async function submit() {
    if (!answeredCount) return
    setBusy(true)
    try {
      const res = await submitAnswers(
        Object.entries(answers).map(([id, answer]) => ({ questionId: Number(id), answer })),
      )
      setResult(res.results)
      setAccuracy(res.accuracy)
    } catch (err) {
      setError(err instanceof Error ? err.message : '判分失败')
    } finally {
      setBusy(false)
    }
  }

  async function explain(questionId: number) {
    if (!ensureAiKey()) return
    if (explanations[questionId]) return
    setLoadingExplain(questionId)
    try {
      const e = await explainQuestion(questionId)
      setExplanations((prev) => ({ ...prev, [questionId]: e }))
    } catch (err) {
      setError(err instanceof Error ? err.message : '解析生成失败')
    } finally {
      setLoadingExplain(null)
    }
  }

  function seek(to: number) {
    const audio = audioRef.current
    if (!audio || !hasAudio) return
    audio.currentTime = to
    audio.play().catch(() => undefined)
  }

  if (view === 'shelf') {
    return (
      <div className="page-body listening-page listening-shelf-main">
        {error && <p className="error-text">{error}</p>}
        <div className="quiz-shelf">
          {shelfSessions.map((s) => {
            const sHasAudio = audioOk !== null && audioOk[sessionAudioKey(s, level)] === true
            return (
              <button
                key={s.key}
                className="quiz-book"
                onClick={() => {
                  setSessionKey(s.key)
                  setView('practice')
                  window.dispatchEvent(new Event('cetmate:close-sidebar'))
                }}
              >
                <span className="quiz-book-year">
                  {s.year}
                  <span> 年 {s.month} 月</span>
                </span>
                <span className="quiz-book-set">
                  听力（{level === 'CET6' ? '六级' : '四级'}）
                  <span className={sHasAudio ? 'listening-badge has-audio' : 'listening-badge no-audio'}>
                    {audioOk === null ? '检测中…' : sHasAudio ? '有录音' : '无录音'}
                  </span>
                </span>
                <span className="quiz-book-meta">
                  开始练习
                  <span className="quiz-book-go">→</span>
                </span>
              </button>
            )
          })}
        </div>
      </div>
    )
  }

  return (
    <div className="page-body listening-page">

      <div className="listening-toolbar">
        <button className="quiz-back" onClick={() => setView('shelf')}>
          ← 返回
        </button>
        <strong className="listening-current">{session?.label}</strong>
        {session && audioOk !== null && !hasAudio && <span className="listening-hint">该考次暂无开源音频，可看题自测</span>}
      </div>

      {error && <p className="error-text">{error}</p>}

      <div className="listening-workbench">
        <aside className="listening-left">
          <div className="listening-player">
            <div className="listening-player-head">
              <strong>真题听力</strong>
              {session && <span>{session.year}年{session.month}月</span>}
            </div>
            {session && hasAudio ? (
              <audio ref={audioRef} controls preload="metadata" src={audioUrl(session.year, session.month, session.setNo, level)} />
            ) : (
              <p className="hint">{audioOk === null ? '音频资源检测中…' : '该考次暂无开源音频，可看题自测。'}</p>
            )}
            {!!groups.length && (
              <div className="listening-jumps">
                <span>跳转到各组</span>
                {groups.map((g, i) => {
                  const at = g.markIndex >= 0 ? marks?.[g.markIndex] : undefined
                  return (
                    <button key={i} onClick={() => seek(at ?? 0)}>
                      第 {i + 1} 组{at != null && ` ${formatTime(at)}`}
                    </button>
                  )
                })}
              </div>
            )}
          </div>
        </aside>

        <section className="listening-questions">
          {!questions.length && <p className="hint">该卷不含听力题。</p>}
          {groups.map((group, gi) => (
            <div key={gi} className="listening-group">
              <div className="listening-group-head">Questions {group.items[0].questionNo}–{group.items[group.items.length - 1].questionNo}</div>
              {group.items.map((q) => {
                const r = resultMap?.get(q.id)
                const exp = explanations[q.id]
                return (
                  <div key={q.id} className="listening-question">
                    <div className="listening-stem">{q.questionNo}. {q.content}</div>
                    <div className="listening-options">
                      {q.options.map((opt) => {
                        const picked = answers[q.id] === opt.label
                        const state = r ? (picked && r.isCorrect ? ' correct' : opt.label === r.correctAnswer ? ' right' : picked ? ' wrong' : '') : ''
                        return (
                          <button
                            key={opt.label}
                            className={`listening-option${picked ? ' picked' : ''}${state}`}
                            onClick={() => !r && setAnswers((prev) => ({ ...prev, [q.id]: opt.label }))}
                          >
                            <b>{opt.label}</b> {opt.content}
                          </button>
                        )
                      })}
                    </div>
                    {r && !r.isCorrect && (
                      <div className="listening-explain">
                        <span>正确答案 {r.correctAnswer}</span>
                        <button onClick={() => explain(q.id)} disabled={loadingExplain === q.id}>
                          {loadingExplain === q.id ? '生成中…' : exp ? '已生成解析' : '看 AI 解析'}
                        </button>
                      </div>
                    )}
                    {exp && <p className="listening-explain-text">{exp.explanation}</p>}
                  </div>
                )
              })}
            </div>
          ))}
          {!!questions.length && (
            <div className="listening-submit-bar">
              <button className="primary-btn" onClick={submit} disabled={busy || !answeredCount}>
                {busy ? '判分中…' : `提交答案（已选 ${answeredCount} 题）`}
              </button>
              {accuracy !== null && <strong>正确率 {accuracy}%</strong>}
            </div>
          )}
        </section>
      </div>
    </div>
  )
}

export default ListeningPage
