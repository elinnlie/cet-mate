import { ensureAiKey } from '../api/aiKey'
import { useEffect, useState } from 'react'
import { explainQuestion, fetchQuestionContext, type QuestionContext } from '../api/question'

interface Props {
  questionId: number
  onJumpToQuiz: () => void
  onClose: () => void
}

function CurrentQuestionCard({ questionId, onJumpToQuiz, onClose }: Props) {
  const [ctx, setCtx] = useState<QuestionContext | null>(null)
  const [explanation, setExplanation] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    let alive = true
    fetchQuestionContext(questionId)
      .then((data) => { if (alive) setCtx(data) })
      .catch(() => { if (alive) setCtx(null) })
    return () => { alive = false }
  }, [questionId])

  async function showExplanation() {
    if (!ensureAiKey()) return
    if (explanation) { setExplanation(null); return }
    setLoading(true)
    try {
      const data = await explainQuestion(questionId)
      setExplanation(data.explanation)
    } catch {
      setExplanation('解析暂时不可用')
    } finally {
      setLoading(false)
    }
  }

  if (!ctx) return null

  const correctLabel = ctx.options.find((o) => o.label === ctx.answer)?.content || ctx.answer
  const userLabel = ctx.options.find((o) => o.label === ctx.userAnswer)?.content || ctx.userAnswer

  return (
    <div className="current-q-card">
      <div className="current-q-head">
        <span className="current-q-tag">当前题目</span>
        <span className="current-q-meta">
          {ctx.year ? `${ctx.year} 年 ` : ''}{ctx.questionType || '真题'} · 第 {ctx.questionNo ?? '?'} 题
        </span>
        <button className="current-q-close" onClick={onClose} title="关闭">×</button>
      </div>
      <p className="current-q-stem">
        {(ctx.content || '').slice(0, 220)}{(ctx.content || '').length > 220 ? '…' : ''}
      </p>
      {ctx.userAnswer !== null && (
        <div className="current-q-answer">
          <span className={ctx.isCorrect ? 'ok' : 'bad'}>
            {ctx.isCorrect ? '✓ 答对' : '✗ 答错'}
          </span>
          <span>你的答案：{userLabel || '—'}</span>
          <span>正确答案：{correctLabel || '—'}</span>
        </div>
      )}
      <div className="current-q-actions">
        <button className="current-q-btn" onClick={showExplanation} disabled={loading}>
          {loading ? '解析中…' : explanation ? '收起解析' : '看解析'}
        </button>
        <button className="current-q-btn primary" onClick={onJumpToQuiz}>跳回做题</button>
      </div>
      {explanation && <p className="current-q-explanation">{explanation}</p>}
    </div>
  )
}

export default CurrentQuestionCard
