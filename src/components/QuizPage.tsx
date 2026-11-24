import { useEffect, useRef, useState } from 'react'
import {
  fetchQuestions,
  fetchWrongQuestions,
  pdfUrl,
  removeWrongQuestion,
  submitAnswers,
  type AnswerResult,
  type Question,
  type WrongQuestion,
} from '../api/question'

const QUESTION_TYPES = ['仔细阅读', '长篇阅读匹配', '选词填空']
const LETTERS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O']
const ANSWER_PDF = 'cet4_2024_06_1_ans.pdf'

function answerPageOf(no: number): number {
  if (no >= 55) return 18
  if (no >= 51) return 17
  if (no >= 49) return 16
  if (no >= 46) return 15
  if (no >= 43) return 14
  if (no >= 38) return 13
  if (no >= 36) return 12
  if (no >= 34) return 11
  return 10
}

interface Props {
  onGoStudy: () => void
  onGoChat: () => void
  onGoAnalytics: () => void
  onGoPlan: () => void
  onLogout: () => void
}

function QuizPage({
  onGoStudy,
  onGoChat,
  onGoAnalytics,
  onGoPlan,
  onLogout,
}: Props) {
  const [tab, setTab] = useState<'practice' | 'wrong'>('practice')
  const [questions, setQuestions] = useState<Question[]>([])
  const [questionType, setQuestionType] = useState('仔细阅读')
  const [answers, setAnswers] = useState<Record<number, string>>({})
  const [result, setResult] = useState<AnswerResult[] | null>(null)
  const [accuracy, setAccuracy] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [wrongList, setWrongList] = useState<WrongQuestion[]>([])
  const [pdfFile, setPdfFile] = useState('')
  const [pdfMode, setPdfMode] = useState<'exam' | 'answer'>('exam')
  const iframeRef = useRef<HTMLIFrameElement>(null)

  useEffect(() => {
    fetchQuestions(undefined, questionType)
      .then((list) => {
        setQuestions(list)
        setAnswers({})
        setResult(null)
        setAccuracy(null)
        setPdfMode('exam')
        if (list.length && list[0].pdfFile) setPdfFile(list[0].pdfFile)
      })
      .catch((err) => setError(err instanceof Error ? err.message : '加载失败'))
  }, [questionType])

  async function refreshWrong() {
    try {
      setWrongList(await fetchWrongQuestions())
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载错题失败')
    }
  }

  useEffect(() => {
    if (tab === 'wrong') refreshWrong()
  }, [tab])

  function jumpTo(questionNo: number, pageNo: number | null, file: string) {
    if (file) setPdfFile(file)
    setPdfMode('exam')
    const src = pdfUrl(file)
    const url = pageNo ? `${src}#page=${pageNo}` : src
    if (iframeRef.current) iframeRef.current.src = url
  }

  function showAnswer(questionNo: number) {
    setPdfMode('answer')
    const src = `${pdfUrl(ANSWER_PDF)}#page=${answerPageOf(questionNo)}`
    if (iframeRef.current) iframeRef.current.src = src
  }

  function showExam() {
    setPdfMode('exam')
    if (iframeRef.current) iframeRef.current.src = pdfUrl(pdfFile)
  }

  function pickAnswer(questionId: number, letter: string) {
    setAnswers((prev) => ({ ...prev, [questionId]: letter }))
  }

  async function handleSubmit() {
    const payload = questions
      .filter((q) => answers[q.id])
      .map((q) => ({ questionId: q.id, answer: answers[q.id] }))
    if (!payload.length) {
      setError('请先选择答案')
      return
    }
    setBusy(true)
    setError('')
    try {
      const res = await submitAnswers(payload)
      setResult(res.results)
      setAccuracy(res.accuracy)
      if (tab === 'wrong') refreshWrong()
    } catch (err) {
      setError(err instanceof Error ? err.message : '提交失败')
    } finally {
      setBusy(false)
    }
  }

  async function handleRemoveWrong(questionId: number) {
    try {
      await removeWrongQuestion(questionId)
      await refreshWrong()
    } catch (err) {
      setError(err instanceof Error ? err.message : '移除失败')
    }
  }

  const resultMap = result ? new Map(result.map((r) => [r.questionId, r])) : null
  const answeredCount = Object.keys(answers).length

  return (
    <div className="study-app">
      <div className="study-header">
        <span className="study-brand">CET Mate · 做题</span>
        <div className="study-header-right">
          <button onClick={onGoStudy}>背单词</button>
          <button onClick={onGoAnalytics}>学情</button>
          <button onClick={onGoPlan}>学习计划</button>
          <button onClick={onGoChat}>AI 聊天</button>
          <button onClick={onLogout}>退出登录</button>
        </div>
      </div>

      <div className="study-tabs">
        <button className={tab === 'practice' ? 'active' : ''} onClick={() => setTab('practice')}>
          做题
        </button>
        <button className={tab === 'wrong' ? 'active' : ''} onClick={() => setTab('wrong')}>
          错题本
        </button>
      </div>

      {error && <p className="quiz-error">{error}</p>}

      {tab === 'practice' ? (
        <div className="quiz-layout">
          <div className="quiz-pdf-panel">
            <div className="quiz-pdf-head">
              <span>{pdfMode === 'exam' ? '真题原卷' : '答案解析'}</span>
              <div className="quiz-pdf-actions">
                <button className={pdfMode === 'exam' ? 'active' : ''} onClick={showExam}>
                  原卷
                </button>
                <button className={pdfMode === 'answer' ? 'active' : ''} onClick={() => showAnswer(26)}>
                  解析
                </button>
                {pdfMode === 'exam' && pdfFile && (
                  <a href={pdfUrl(pdfFile)} target="_blank" rel="noreferrer">
                    新窗口打开
                  </a>
                )}
              </div>
            </div>
            {pdfFile ? (
              <iframe ref={iframeRef} src={pdfUrl(pdfFile)} title="真题PDF" className="quiz-pdf" />
            ) : (
              <div className="empty">暂无 PDF</div>
            )}
          </div>

          <div className="quiz-answer-panel">
            <h2>今日练习</h2>
            <p className="hint">先在左侧原卷看题，再在下面作答，点题号可跳到对应页。</p>

            <div className="quiz-type-tabs">
              {QUESTION_TYPES.map((t) => (
                <button
                  key={t}
                  className={questionType === t ? 'active' : ''}
                  onClick={() => setQuestionType(t)}
                >
                  {t}
                </button>
              ))}
            </div>

            {accuracy !== null && (
              <div className="quiz-score">
                本次正确率 {Math.round(accuracy * 100)}%（{answeredCount} 题中答对{' '}
                {result?.filter((r) => r.isCorrect).length || 0} 题）
              </div>
            )}

            <div className="quiz-question-list">
              {questions.map((q) => {
                const r = resultMap?.get(q.id)
                return (
                  <div key={q.id} className="quiz-question">
                    <div className="quiz-question-head">
                      <button
                        className="quiz-jump"
                        onClick={() => jumpTo(q.questionNo, q.pageNo, q.pdfFile || pdfFile)}
                      >
                        第 {q.questionNo} 题 ↗
                      </button>
                      {r && (
                        <span className={r.isCorrect ? 'quiz-right' : 'quiz-wrong'}>
                          {r.isCorrect ? '正确' : `答案 ${r.correctAnswer}`}
                        </span>
                      )}
                      {r && !r.isCorrect && (
                        <button className="quiz-explain" onClick={() => showAnswer(q.questionNo)}>
                          看解析
                        </button>
                      )}
                    </div>
                    <div className="quiz-options">
                      {LETTERS.slice(0, q.questionType === '仔细阅读' ? 4 : 15).map((letter) => (
                        <button
                          key={letter}
                          className={
                            answers[q.id] === letter
                              ? 'quiz-option selected'
                              : r && r.userAnswer === letter && !r.isCorrect
                                ? 'quiz-option wrong-pick'
                                : 'quiz-option'
                          }
                          onClick={() => pickAnswer(q.id, letter)}
                        >
                          {letter}
                        </button>
                      ))}
                    </div>
                  </div>
                )
              })}
            </div>

            <button className="primary-btn quiz-submit" onClick={handleSubmit} disabled={busy}>
              {busy ? '判分中…' : `提交答案（已选 ${answeredCount} 题）`}
            </button>
          </div>
        </div>
      ) : (
        <div className="study-main">
          <div className="study-card">
            <h2>错题本</h2>
            <p className="hint">答错的题自动收进来，答对后自动移出。也可以手动移除。</p>
            {wrongList.length === 0 ? (
              <p className="empty">还没有错题，去做几道题吧。</p>
            ) : (
              wrongList.map((w) => (
                <div key={w.id} className="wrong-item">
                  <div>
                    <button
                      className="quiz-jump"
                      onClick={() => jumpTo(w.questionNo, w.pageNo, w.pdfFile || pdfFile)}
                    >
                      第 {w.questionNo} 题（{w.questionType}）
                    </button>
                    <span className="quiz-wrong-count"> · 错 {w.wrongCount} 次</span>
                  </div>
                  <div>
                    <button className="quiz-explain" onClick={() => showAnswer(w.questionNo)}>
                      看解析
                    </button>
                    <button onClick={() => handleRemoveWrong(w.questionId)}>移除</button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default QuizPage
