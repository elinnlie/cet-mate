import { ensureAiKey } from '../api/aiKey'
import { useEffect, useRef, useState } from 'react'
import {
  fileToBase64,
  getPractice,
  gradeWritingStream,
  listPractices,
  listWritingPrompts,
  recognizeImage,
  savePractice,
  type GradeResult,
  type WritingPractice,
  type WritingPrompt,
} from '../api/writing'
import WritingCanvas from './WritingCanvas'

interface Props {
  kind: string
  level: string
  onKind: (kind: string) => void
}

function WritingPage({ kind, level, onKind }: Props) {
  const [prompts, setPrompts] = useState<WritingPrompt[]>([])
  const [selectedId, setSelectedId] = useState('')
  const [prompt, setPrompt] = useState('')
  const [text, setText] = useState('')
  const [stage, setStage] = useState<'input' | 'result'>('input')
  const [result, setResult] = useState<GradeResult | null>(null)
  const [comment, setComment] = useState('')
  const [score, setScore] = useState<number | null>(null)
  const [history, setHistory] = useState<WritingPractice[]>([])
  const [activeHistory, setActiveHistory] = useState<WritingPractice | null>(null)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [handwriting, setHandwriting] = useState(false)
  const [canvasKey, setCanvasKey] = useState(0)
  const fileRef = useRef<HTMLInputElement>(null)

  const kindRef = useRef(kind)

  useEffect(() => {
    listPractices()
      .then(setHistory)
      .catch(() => undefined)
  }, [])

  useEffect(() => {
    let alive = true
    listWritingPrompts(kind, level)
      .then((items) => {
        if (!alive) return
        setPrompts(items)
        const first = items[0]
        setSelectedId(first?.id ?? '')
        setPrompt(first?.prompt ?? '')
      })
      .catch(() => undefined)
    return () => { alive = false }
  }, [kind, level])

  useEffect(() => {
    if (kindRef.current === kind) return
    kindRef.current = kind
    setStage('input')
    setResult(null)
    setActiveHistory(null)
    setError('')
    setText('')
    setHandwriting(false)
    setCanvasKey((k) => k + 1)
  }, [kind])

  function onSelectPrompt(id: string) {
    setSelectedId(id)
    const found = prompts.find((p) => p.id === id)
    if (found) setPrompt(found.prompt)
  }

  async function onPhoto(file: File | undefined) {
    if (!ensureAiKey()) return
    if (!file) return
    setBusy('识别中…')
    setError('')
    try {
      const b64 = await fileToBase64(file)
      const res = await recognizeImage(b64)
      setText(res.text)
      setStage('input')
    } catch (err) {
      setError(err instanceof Error ? err.message : '识别失败')
    } finally {
      setBusy('')
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  async function onHandwritten(base64: string) {
    if (!ensureAiKey()) return
    setBusy('识别中…')
    setError('')
    try {
      const res = await recognizeImage(base64)
      setText(res.text)
      setStage('input')
      setHandwriting(false)
      setCanvasKey((k) => k + 1)
    } catch (err) {
      setError(err instanceof Error ? err.message : '识别失败')
    } finally {
      setBusy('')
    }
  }

  async function onGrade() {
    if (!ensureAiKey()) return
    if (!text.trim()) {
      setError('请先上传照片或输入作答内容')
      return
    }
    setBusy('批改中…')
    setError('')
    setComment('')
    try {
      const res = await gradeWritingStream(kind, prompt, text, (c) => setComment(c))
      setResult(res.result)
      setScore(res.score)
      setStage('result')
    } catch (err) {
      setError(err instanceof Error ? err.message : '批改失败')
    } finally {
      setBusy('')
    }
  }

  async function onSave() {
    if (!result) return
    setBusy('保存中…')
    setError('')
    try {
      const saved = await savePractice({ kind, prompt, text, result, score })
      setHistory((prev) => [saved, ...prev])
      setActiveHistory(saved)
      setStage('result')
    } catch (err) {
      setError(err instanceof Error ? err.message : '保存失败')
    } finally {
      setBusy('')
    }
  }

  async function openHistory(id: number) {
    setBusy('加载中…')
    setError('')
    try {
      const item = await getPractice(id)
      setActiveHistory(item)
      onKind(item.kind)
      setPrompt(item.prompt)
      setText(item.recognizedText)
      setResult(item.result)
      setScore(item.score)
      setStage('result')
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载失败')
    } finally {
      setBusy('')
    }
  }

  function newPractice() {
    setActiveHistory(null)
    setResult(null)
    setScore(null)
    setComment('')
    setText('')
    setStage('input')
    setError('')
    setHandwriting(false)
    setCanvasKey((k) => k + 1)
  }

  return (
    <div className="page-body writing-page">


      {error && <p className="error-text">{error}</p>}
      {busy === '批改中…' && (
        <div className="writing-stream-comment">
          <p className="writing-busy">批改中…</p>
          {comment && <p className="writing-comment-text">{comment}</p>}
        </div>
      )}
      {busy && busy !== '批改中…' && <p className="writing-busy">{busy}</p>}

      <div className="writing-layout">
        <section className="writing-main">
          <div className="writing-field">
            <label>真题题干</label>
            <select
              className="writing-prompt-select"
              value={selectedId}
              onChange={(e) => onSelectPrompt(e.target.value)}
            >
              {!prompts.length && <option value="">暂无真题（可直接在下方输入题目）</option>}
              {prompts.map((p) => (
                <option key={p.id} value={p.id}>{p.label}</option>
              ))}
            </select>
            <div className="writing-prompt-static">{prompt}</div>
          </div>

          {stage === 'input' && (
            <>
              <div className="writing-field">
                <div className="writing-field-head">
                  <label>作答内容（拍照或手写识别后可修改）</label>
                  <button
                    className="writing-handwrite-toggle"
                    onClick={() => setHandwriting((v) => !v)}
                    disabled={!!busy}
                  >
                    {handwriting ? '收起手写' : '手写作答'}
                  </button>
                </div>
                {handwriting && (
                  <WritingCanvas key={canvasKey} busy={!!busy} onRecognize={onHandwritten} />
                )}
                <textarea
                  className="writing-answer"
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  placeholder="拍照、手写识别，或直接在此输入英文作答"
                  rows={10}
                />
              </div>
              <div className="writing-actions">
                <input
                  ref={fileRef}
                  type="file"
                  accept="image/*"
                  capture="environment"
                  className="writing-file"
                  onChange={(e) => onPhoto(e.target.files?.[0])}
                />
                <button className="writing-btn" onClick={() => fileRef.current?.click()} disabled={!!busy}>
                  拍照 / 上传图片
                </button>
                <button className="primary-btn" onClick={onGrade} disabled={!!busy || !text.trim()}>
                  提交批改
                </button>
              </div>
            </>
          )}

          {stage === 'result' && result && (
            <div className="writing-result">
              <div className="writing-score">
                <strong>{score ?? result.total}</strong>
                <span>总分（满分 100）</span>
              </div>
              <p className="writing-overall">{result.overall}</p>
              <h3>分项评分</h3>
              <div className="writing-dims">
                {result.dimensions.map((dim) => (
                  <div key={dim.name} className="writing-dim">
                    <div className="writing-dim-head">
                      <b>{dim.name}</b><span>{dim.score}</span>
                    </div>
                    <p>{dim.comment}</p>
                  </div>
                ))}
              </div>
              {!!result.issues.length && (
                <>
                  <h3>问题与建议</h3>
                  <ul className="writing-issues">
                    {result.issues.map((issue, i) => (
                      <li key={i}>
                        <b>{issue.original}</b>：{issue.problem}
                        <em>→ {issue.suggestion}</em>
                      </li>
                    ))}
                  </ul>
                </>
              )}
              {result.polished && (
                <>
                  <h3>润色参考</h3>
                  <p className="writing-polished">{result.polished}</p>
                </>
              )}
              <div className="writing-actions">
                {!activeHistory && (
                  <button className="primary-btn" onClick={onSave} disabled={!!busy}>
                    保存这次练习
                  </button>
                )}
                <button className="writing-btn" onClick={newPractice}>再练一篇</button>
              </div>
            </div>
          )}
        </section>

        <aside className="writing-history">
          <h3>历史记录</h3>
          {!history.length && <p className="hint">还没有记录，完成一次批改后可保存。</p>}
          {history.map((item) => (
            <button
              key={item.id}
              className={`writing-history-item${activeHistory?.id === item.id ? ' active' : ''}`}
              onClick={() => openHistory(item.id)}
            >
              <span>{item.kind === 'writing' ? '写作' : '翻译'} · {item.score ?? '—'} 分</span>
              <small>{item.prompt.slice(0, 28)}…</small>
            </button>
          ))}
        </aside>
      </div>
    </div>
  )
}

export default WritingPage
