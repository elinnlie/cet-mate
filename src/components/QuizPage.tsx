import { ensureAiKey } from '../api/aiKey'
import { useEffect, useRef, useState } from 'react'
import AnnotationCanvas from './AnnotationCanvas'
import {
  explainQuestion,
  fetchPaper,
  fetchPapers,
  fetchQuestionContext,
  fetchQuestions,
  fetchWrongQuestions,
  pdfUrl,
  removeWrongQuestion,
  submitAnswers,
  translateMaterialStream,
  type AnswerResult,
  type Explanation,
  type Paper,
  type Question,
  type WrongQuestion,
} from '../api/question'

export const QUESTION_TYPES = ['仔细阅读', '长篇阅读匹配', '选词填空']
const LETTERS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O']
// 答案册 PDF 目前只有 2024.06 第一套入库，页码映射也只对它有效
const ANSWER_PDF_OF: Record<string, string> = { 'cet4_2024_06_1.pdf': 'cet4_2024_06_1_ans.pdf' }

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

// 占位/纯导语题干没有可作答内容，提示去原卷查看
function isPlaceholderStem(content: string | null | undefined): boolean {
  const c = (content || '').trim()
  if (!c) return true
  if (/^(Question|Blank)\s+\d+$/i.test(c)) return true
  if (/^Questions?\s+\d+\s+(to|and)\s+\d+$/i.test(c)) return true
  if (/^Questions?\s+\d+.*(based on|you have just heard)/i.test(c)) return true
  if (/^Directions?:|^In this section/i.test(c)) return true
  return c.length < 20
}

interface Props {
  tab: 'practice' | 'wrong'
  onTab: (tab: 'practice' | 'wrong') => void
  view: 'shelf' | 'practice'
  onView: (view: 'shelf' | 'practice') => void
  questionType: string
  onQuestionType: (type: string) => void
  showPdf: boolean
  onShowPdf: (show: boolean) => void
  examType?: string
  onAskAI?: (questionId: number) => void
  restoreQuestionId?: number | null
  onRestoreDone?: () => void
}

function QuizPage({
  tab,
  onTab,
  view,
  onView,
  questionType,
  onQuestionType,
  showPdf,
  onShowPdf,
  examType,
  onAskAI,
  restoreQuestionId,
  onRestoreDone,
}: Props) {
  const [paperList, setPaperList] = useState<Paper[]>([])
  const [paper, setPaper] = useState<Paper | null>(null)
  const [questions, setQuestions] = useState<Question[]>([])
  const [answers, setAnswers] = useState<Record<number, string>>({})
  const [result, setResult] = useState<AnswerResult[] | null>(null)
  const [accuracy, setAccuracy] = useState<number | null>(null)
  const [explanations, setExplanations] = useState<Record<number, Explanation>>({})
  const [loadingExplain, setLoadingExplain] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [wrongList, setWrongList] = useState<WrongQuestion[]>([])
  const [pdfMode, setPdfMode] = useState<'exam' | 'answer'>('exam')
  const [activeMaterialId, setActiveMaterialId] = useState<number | null>(null)
  const [translations, setTranslations] = useState<Record<number, string>>({})
  const [translating, setTranslating] = useState<number | null>(null)
  const [showTranslationIds, setShowTranslationIds] = useState<Record<number, boolean>>({})
  const [annotating, setAnnotating] = useState(false)
  const iframeRef = useRef<HTMLIFrameElement>(null)

  useEffect(() => {
    if (!examType) return
    setPaperList([])
    fetchPapers(examType)
      .then(setPaperList)
      .catch((err) => setError(err instanceof Error ? err.message : '加载试卷失败'))
  }, [examType])

  const [restoring, setRestoring] = useState(false)

  useEffect(() => {
    if (!restoreQuestionId || paper || view !== 'practice') return
    let alive = true
    setRestoring(true)
    setError('')
    fetchQuestionContext(restoreQuestionId)
      .then((ctx) => {
        if (!alive) return
        if (!ctx.paperId) {
          setError('无法定位这道题所在的试卷，请从书架重新选择')
          return
        }
        if (
          ctx.questionType &&
          QUESTION_TYPES.includes(ctx.questionType) &&
          ctx.questionType !== questionType
        ) {
          onQuestionType(ctx.questionType)
        }
        return loadPaper(ctx.paperId)
      })
      .catch((err) => {
        if (alive) setError(err instanceof Error ? err.message : '恢复试卷失败')
      })
      .finally(() => {
        if (alive) {
          setRestoring(false)
          onRestoreDone?.()
        }
      })
    return () => {
      alive = false
    }
  }, [restoreQuestionId])

  async function loadPaper(id: number) {
    try {
      const detail = await fetchPaper(id)
      setPaper(detail)
      const cached: Record<number, string> = {}
      detail.materials.forEach((m) => {
        if (m.translation) cached[m.id] = m.translation
      })
      setTranslations(cached)
      setActiveMaterialId(null)
      setShowTranslationIds({})
    } catch (err) {
      setError(err instanceof Error ? err.message : '加载试卷失败')
    }
  }

  useEffect(() => {
    if (!paper) return
    fetchQuestions(undefined, questionType, paper.id)
      .then((list) => {
        setQuestions(list)
        setAnswers({})
        setResult(null)
        setAccuracy(null)
      })
      .catch((err) => setError(err instanceof Error ? err.message : '加载失败'))
  }, [questionType, paper])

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

  function jumpTo(questionNo: number, pageNo: number | null) {
    if (!paper?.sourcePdf) {
      setError('请先从书架选择一套卷，再看原卷')
      return
    }
    onShowPdf(true)
    setPdfMode('exam')
    const file = paper?.sourcePdf || ''
    const src = pdfUrl(file)
    const url = pageNo ? `${src}#page=${pageNo}` : src
    setTimeout(() => {
      if (iframeRef.current) iframeRef.current.src = url
    }, 0)
  }

  function showAnswerPdf(questionNo: number) {
    const file = paper?.sourcePdf ? ANSWER_PDF_OF[paper.sourcePdf] : undefined
    if (!file) {
      setError('该套卷暂无答案册 PDF，请以 AI 解析为准')
      return
    }
    onShowPdf(true)
    setPdfMode('answer')
    const src = `${pdfUrl(file)}#page=${answerPageOf(questionNo)}`
    setTimeout(() => {
      if (iframeRef.current) iframeRef.current.src = src
    }, 0)
  }

  function pickAnswer(questionId: number, letter: string) {
    setAnswers((prev) => ({ ...prev, [questionId]: letter }))
    try { localStorage.setItem('cet_current_question_id', String(questionId)) } catch { /* ignore */ }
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
    } catch (err) {
      setError(err instanceof Error ? err.message : '提交失败')
    } finally {
      setBusy(false)
    }
  }

  async function handleExplain(questionId: number) {
    if (!ensureAiKey()) return
    setLoadingExplain(questionId)
    setError('')
    try { localStorage.setItem('cet_current_question_id', String(questionId)) } catch { /* ignore */ }
    try {
      const data = await explainQuestion(questionId)
      setExplanations((prev) => ({ ...prev, [questionId]: data }))
    } catch (err) {
      setError(err instanceof Error ? err.message : '解析生成失败')
    } finally {
      setLoadingExplain(null)
    }
  }

  function setShown(materialId: number, shown: boolean) {
    setShowTranslationIds((prev) => ({ ...prev, [materialId]: shown }))
  }

  async function handleTranslate(materialId: number) {
    if (!ensureAiKey()) return
    setShown(materialId, true)
    if (translations[materialId]) return
    setTranslating(materialId)
    setError('')
    try {
      setTranslations((prev) => ({ ...prev, [materialId]: '' }))
      await translateMaterialStream(materialId, (text) => {
        setTranslations((prev) => ({ ...prev, [materialId]: text }))
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : '翻译失败')
      setShown(materialId, false)
    } finally {
      setTranslating(null)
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
  const withStem = questions.filter((q) => (q.content || '').trim())
  const withoutStem = questions.filter((q) => !(q.content || '').trim())
  const hasAnswerPdf = Boolean(paper?.sourcePdf && ANSWER_PDF_OF[paper.sourcePdf])
  const materialGroups = (paper?.materials || [])
    .map((m) => ({ material: m, items: withStem.filter((q) => q.materialId === m.id) }))
    .filter((g) => g.items.length > 0)
  const activeGroup = materialGroups.find((g) => g.material.id === activeMaterialId) || materialGroups[0]
  const translationText = activeGroup ? translations[activeGroup.material.id] : ''
  const isTranslating = activeGroup ? translating === activeGroup.material.id : false
  const showTranslation = activeGroup ? Boolean(showTranslationIds[activeGroup.material.id]) : false

  const wordBankMaterial = (paper?.materials || []).find((m) => m.kind === 'word_bank')
  const wordBank = (wordBankMaterial?.content || '')
    .split('\n')
    .map((line) => line.trim().match(/^([A-O])\.\s*(.+)$/))
    .filter((m): m is RegExpMatchArray => Boolean(m))
    .map((m) => ({ label: m[1], word: m[2] }))
  const bankCount = wordBank.length || 15
  const matchingMaterial = (paper?.materials || []).find((m) => m.kind === 'matching_passage')
  const paraCount = (matchingMaterial?.content.match(/^[A-Z]\)/gm) || []).length || 15

  function renderChoices(q: Question) {
    const r = resultMap?.get(q.id)
    if (q.options.length) {
      return (
        <div className="quiz-choices">
          {q.options.map((o) => {
            const picked = answers[q.id] === o.label
            const isRight = r && o.label === r.correctAnswer
            const isWrongPick = r && picked && !r.isCorrect
            return (
              <button
                key={o.label}
                className={`quiz-choice${picked ? ' selected' : ''}${isRight ? ' right' : ''}${
                  isWrongPick ? ' wrong-pick' : ''
                }`}
                onClick={() => pickAnswer(q.id, o.label)}
              >
                <span className="quiz-choice-label">{o.label}</span>
                <span>{o.content}</span>
              </button>
            )
          })}
        </div>
      )
    }
    const count = q.questionType === '仔细阅读' ? 4 : q.questionType === '选词填空' ? bankCount : paraCount
    return (
      <div className="quiz-options">
        {LETTERS.slice(0, count).map((letter) => (
          <button
            key={letter}
            className={answers[q.id] === letter ? 'quiz-option selected' : 'quiz-option'}
            onClick={() => pickAnswer(q.id, letter)}
          >
            {letter}
          </button>
        ))}
      </div>
    )
  }

  function renderQuestion(q: Question) {
    const r = resultMap?.get(q.id)
    const exp = explanations[q.id]
    return (
      <div key={q.id} className="quiz-q">
        <div className="quiz-q-head">
          <span className="quiz-q-no">第 {q.questionNo} 题</span>
          {r && (
            <span className={r.isCorrect ? 'quiz-right' : 'quiz-wrong'}>
              {r.isCorrect ? '正确' : `答错，正确答案 ${r.correctAnswer}`}
            </span>
          )}
          {onAskAI && (
            <button className="quiz-ask-ai" onClick={() => onAskAI(q.id)}>问 AI ↗</button>
          )}
        </div>
        {isPlaceholderStem(q.content) ? (
          <div className="quiz-stem-missing">
            <span>该题干需查看原卷 PDF（原卷未结构化此题干）</span>
            <button className="quiz-jump" onClick={() => jumpTo(q.questionNo, q.pageNo)}>
              打开原卷第 {q.questionNo} 题 ↗
            </button>
          </div>
        ) : (
          <p className="quiz-stem">{q.content}</p>
        )}
        {renderChoices(q)}
        {r && !r.isCorrect && !exp && (
          <div className="quiz-explain-actions">
            <button
              className="quiz-explain"
              onClick={() => handleExplain(q.id)}
              disabled={loadingExplain === q.id}
            >
              {loadingExplain === q.id ? 'AI 正在分析…' : 'AI 解析'}
            </button>
            {hasAnswerPdf && (
              <button
                className="quiz-explain-ghost"
                onClick={() => showAnswerPdf(q.questionNo)}
              >
                看原卷解析
              </button>
            )}
          </div>
        )}
        {exp && (
          <div className="quiz-explain-body">
            <div className="quiz-explain-head">
              <span className="quiz-explain-tag">AI 生成</span>
              <span className="hint">仅供参考，以官方解析为准</span>
            </div>
            <p>{exp.explanation}</p>
          </div>
        )}
      </div>
    )
  }

  return (
    <div className="study-app quiz-app">

      {error && <p className="quiz-error">{error}</p>}

      {tab === 'practice' ? (
        view === 'shelf' ? (
          <div className="quiz-main quiz-shelf-main">
            <div className="quiz-shelf-head">
              <span className="quiz-shelf-level">
                {examType === 'CET6' ? '六级' : '四级'}真题 · {paperList.length} 套
              </span>
            </div>
            {paperList.length === 0 ? (
              <div className="quiz-shelf-empty">
                <p>暂无{examType === 'CET6' ? '六级' : '四级'}真题</p>
                <span>{examType === 'CET6' ? '六级真题正在补充中，词书和学习计划仍可正常使用' : '试卷正在整理中'}</span>
              </div>
            ) : (
              <div className="quiz-shelf">
                {paperList.map((p) => (
                  <button
                    key={p.id}
                    className="quiz-book"
                    onClick={() => {
                      onView('practice')
                      window.dispatchEvent(new Event('cetmate:close-sidebar'))
                      void loadPaper(p.id)
                    }}
                  >
                    <span className="quiz-book-year">
                      {p.year}
                      <span> 年 {p.month} 月</span>
                    </span>
                    <span className="quiz-book-set">
                      {p.examType === 'CET6' ? '六级' : '四级'} · 第{'一二三'[p.setNo - 1] || p.setNo}套
                    </span>
                    <span className="quiz-book-meta">
                      共 {p.totalQuestions} 题
                      <span className="quiz-book-go">开始做题 →</span>
                    </span>
                  </button>
                ))}
              </div>
            )}
          </div>
        ) : (
        <div className="quiz-main">
          {!paper && (
            <div className="quiz-restoring">
              {restoring ? '正在加载试卷…' : '请先从书架选择一套试卷'}
              {!restoring && (
                <button className="text-btn" onClick={() => onView('shelf')}>返回书架</button>
              )}
            </div>
          )}
          {paper && showPdf && (
            <div className="quiz-pdf-panel">
              <div className="quiz-pdf-head">
                <span>{pdfMode === 'exam' ? '真题原卷' : '答案解析'}</span>
                <div className="quiz-pdf-actions">
                  <button
                    className={pdfMode === 'exam' ? 'active' : ''}
                    onClick={() => {
                      setPdfMode('exam')
                      if (iframeRef.current && paper?.sourcePdf) iframeRef.current.src = pdfUrl(paper.sourcePdf)
                    }}
                  >
                    原卷
                  </button>
                  <button
                    className={pdfMode === 'answer' ? 'active' : ''}
                    onClick={() => {
                      setPdfMode('answer')
                      const file = paper?.sourcePdf ? ANSWER_PDF_OF[paper.sourcePdf] : undefined
                      if (iframeRef.current && file) iframeRef.current.src = `${pdfUrl(file)}#page=10`
                    }}
                  >
                    解析
                  </button>
                </div>
              </div>
              <iframe
                ref={iframeRef}
                src={pdfUrl(paper?.sourcePdf || '')}
                title="真题PDF"
                className="quiz-pdf"
              />
            </div>
          )}

          {!showPdf && accuracy !== null && (
            <div className="quiz-score">
              本次正确率 {Math.round(accuracy * 100)}%（{answeredCount} 题中答对{' '}
              {result?.filter((r) => r.isCorrect).length || 0} 题）
            </div>
          )}

          {!showPdf && activeGroup && (
            <div className="quiz-workbench">
              <section className="quiz-doc">
                <div className="quiz-doc-head">
                  <div className="quiz-doc-tabs">
                    {materialGroups.map((g) => (
                      <button
                        key={g.material.id}
                        className={g.material.id === activeGroup.material.id ? 'active' : ''}
                        onClick={() => setActiveMaterialId(g.material.id)}
                      >
                        {g.material.title}
                      </button>
                    ))}
                  </div>
                  <div className="quiz-doc-actions">
                    <button
                      className={`quiz-translate${annotating ? ' active' : ''}`}
                      onClick={() => {
                        const next = !annotating
                        setAnnotating(next)
                        if (next) setShown(activeGroup.material.id, false)
                      }}
                    >
                      {annotating ? '退出标注' : '标注'}
                    </button>
                    <button
                      className="quiz-translate"
                      onClick={() =>
                        showTranslation
                          ? setShown(activeGroup.material.id, false)
                          : handleTranslate(activeGroup.material.id)
                      }
                    >
                      {showTranslation ? '看原文' : '翻译'}
                    </button>
                  </div>
                </div>
                <div className="quiz-doc-body">
                  {showTranslation ? (
                    translationText ? (
                      <div className="quiz-translation">
                        {translationText.split('\n\n').map((para, i) => (
                          <p key={i}>
                            {para}
                            {isTranslating && i === translationText.split('\n\n').length - 1 && (
                              <span className="typing-caret" />
                            )}
                          </p>
                        ))}
                      </div>
                    ) : (
                      <p className="quiz-doc-loading">正在翻译…</p>
                    )
                  ) : (
                    <AnnotationCanvas
                      storageKey={`annotation-${paper?.id}-${activeGroup.material.id}`}
                      active={annotating}
                    >
                      <div className="quiz-passage">
                        {activeGroup.material.content.split('\n\n').map((para, i) => (
                          <p key={i}>{para}</p>
                        ))}
                      </div>
                    </AnnotationCanvas>
                  )}
                </div>
              </section>

              <div className="quiz-answer-col">
                {questionType === '选词填空' && wordBank.length > 0 && (
                  <div className="quiz-word-bank">
                    <div className="quiz-word-bank-list">
                      {wordBank.map((item) => (
                        <span key={item.label}>
                          <b>{item.label}.</b> {item.word}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                {activeGroup.items.map(renderQuestion)}
                <div className="quiz-submit-bar">
                  <button className="primary-btn quiz-submit" onClick={handleSubmit} disabled={busy}>
                    {busy ? '判分中…' : `提交答案（已选 ${answeredCount} 题）`}
                  </button>
                </div>
              </div>
            </div>
          )}

          {!showPdf && paper && questions.length === 0 && !restoring && (
            <div className="quiz-restoring">
              这套卷的「{questionType}」暂时没有可作答的题目
              <button className="text-btn" onClick={() => onView('shelf')}>返回书架</button>
            </div>
          )}

          {!showPdf && withStem.length === 0 && questions.length > 0 && (
            <p className="empty">该题型暂未结构化，可点「看原卷」直接在原卷上作答。</p>
          )}

          {!showPdf && withoutStem.length > 0 && (
            <section className="quiz-material">
              <div className="quiz-material-head">
                <h2>未结构化题目</h2>
                <span className="hint">这些题只有题号和答案，需要在原卷上看题</span>
              </div>
              {withoutStem.map((q) => {
                const r = resultMap?.get(q.id)
                return (
                  <div key={q.id} className="quiz-q compact">
                    <div className="quiz-q-head">
                      <button className="quiz-jump" onClick={() => jumpTo(q.questionNo, q.pageNo)}>
                        第 {q.questionNo} 题 ↗
                      </button>
                      {r && (
                        <span className={r.isCorrect ? 'quiz-right' : 'quiz-wrong'}>
                          {r.isCorrect ? '正确' : `答案 ${r.correctAnswer}`}
                        </span>
                      )}
                    </div>
                    {renderChoices(q)}
                  </div>
                )
              })}
            </section>
          )}

          {!showPdf && !activeGroup && questions.length > 0 && (
            <div className="quiz-submit-bar">
              <button className="primary-btn quiz-submit" onClick={handleSubmit} disabled={busy}>
                {busy ? '判分中…' : `提交答案（已选 ${answeredCount} 题）`}
              </button>
            </div>
          )}
        </div>
        )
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
                    <button className="quiz-jump" onClick={() => jumpTo(w.questionNo, w.pageNo)}>
                      第 {w.questionNo} 题（{w.questionType}）
                    </button>
                    <span className="quiz-wrong-count"> · 错 {w.wrongCount} 次</span>
                    {w.content && <p className="wrong-stem">{w.content}</p>}
                  </div>
                  <div>
                    {w.pdfFile && ANSWER_PDF_OF[w.pdfFile] && (
                      <button className="quiz-explain" onClick={() => showAnswerPdf(w.questionNo)}>
                        看解析
                      </button>
                    )}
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
