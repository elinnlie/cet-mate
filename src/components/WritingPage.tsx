import { useEffect, useRef, useState } from 'react'
import {
  fileToBase64,
  getPractice,
  gradeWritingStream,
  listPractices,
  recognizeImage,
  savePractice,
  type GradeResult,
  type WritingPractice,
} from '../api/writing'

const SAMPLE_PROMPTS: Record<string, string> = {
  writing: 'Write an essay on the importance of learning a second language. You should write at least 120 words.',
  translation: '请将下面这段中文翻译成英文：中国有悠久的历史和丰富的文化，每年吸引大量游客前来参观。',
}

interface Props {
  kind: string
  onKind: (kind: string) => void
}

function WritingPage({ kind, onKind }: Props) {
  const [prompt, setPrompt] = useState(SAMPLE_PROMPTS.writing)
  const [text, setText] = useState('')
  const [stage, setStage] = useState<'input' | 'result'>('input')
  const [result, setResult] = useState<GradeResult | null>(null)
  const [comment, setComment] = useState('')
  const [score, setScore] = useState<number | null>(null)
  const [history, setHistory] = useState<WritingPractice[]>([])
  const [activeHistory, setActiveHistory] = useState<WritingPractice | null>(null)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const fileRef = useRef<HTMLInputElement>(null)

  const kindRef = useRef(kind)

  useEffect(() => {
    listPractices()
      .then(setHistory)
      .catch(() => undefined)
  }, [])

  useEffect(() => {
    if (kindRef.current === kind) return
    kindRef.current = kind
    setPrompt(SAMPLE_PROMPTS[kind])
    setStage('input')
    setResult(null)
    setActiveHistory(null)
    setError('')
  }, [kind])

  async function onPhoto(file: File | undefined) {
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

  async function onGrade() {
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
            <label>题目</label>
            <textarea
              className="writing-prompt"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              rows={3}
            />
          </div>

          {stage === 'input' && (
            <>
              <div className="writing-field">
                <label>作答内容（拍照识别后可修改）</label>
                <textarea
                  className="writing-answer"
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  placeholder="点下方按钮拍照上传，或直接在此输入英文作答"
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
