import { aiHeader } from './aiKey'
import { getToken } from './auth'

const API = '/api/questions'
const PAPER_API = '/api/papers'

export interface QuestionOption {
  label: string
  content: string
}

export interface Question {
  id: number
  questionNo: number
  examType: string
  year: number | null
  questionType: string | null
  pdfFile: string | null
  pageNo: number | null
  content: string | null
  materialId: number | null
  options: QuestionOption[]
}

export interface Material {
  id: number
  kind: string
  title: string
  content: string
  translation: string | null
}

export interface Paper {
  id: number
  examType: string
  year: number
  month: number
  setNo: number
  title: string
  sourcePdf: string | null
  answerPdf: string | null
  totalQuestions: number
  materials: Material[]
}

export interface AnswerResult {
  questionId: number
  questionNo: number
  userAnswer: string
  correctAnswer: string
  isCorrect: boolean
}

export interface SubmitResult {
  total: number
  correct: number
  accuracy: number
  results: AnswerResult[]
}

export interface WrongQuestion {
  id: number
  questionId: number
  questionNo: number
  questionType: string | null
  content: string | null
  pdfFile: string | null
  pageNo: number | null
  wrongCount: number
  status: string
}

export interface Explanation {
  questionId: number
  explanation: string
  source: string
}

export interface QuestionContext {
  questionId: number
  questionNo: number | null
  questionType: string | null
  year: number | null
  pdfFile: string | null
  pageNo: number | null
  paperId: number | null
  content: string | null
  options: QuestionOption[]
  answer: string | null
  hasExplanation: boolean
  userAnswer: string | null
  isCorrect: boolean | null
  answeredAt: number | null
}

export interface Translation {
  materialId: number
  translation: string
  source: string
}

async function request<T>(path: string, options?: RequestInit, base = API): Promise<T> {
  const token = getToken()
  const res = await fetch(`${base}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
      ...aiHeader(),
      ...options?.headers,
    },
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({}))
    throw new Error(data.detail || `请求失败 (${res.status})`)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

export async function fetchQuestions(examType?: string, questionType?: string, paperId?: number) {
  const params = new URLSearchParams()
  if (examType) params.set('exam_type', examType)
  if (questionType) params.set('question_type', questionType)
  if (paperId) params.set('paper_id', String(paperId))
  const qs = params.toString()
  const data = await request<{ questions: Question[]; total: number }>(qs ? `?${qs}` : '')
  return data.questions
}

const papersCache = new Map<string, Paper[]>()

export async function fetchPapers(examType?: string) {
  const key = examType || '__all__'
  const cached = papersCache.get(key)
  if (cached) return cached
  const params = new URLSearchParams()
  if (examType) params.set('exam_type', examType)
  const qs = params.toString()
  const list = await request<Paper[]>(qs ? `?${qs}` : '', undefined, PAPER_API)
  papersCache.set(key, list)
  return list
}

export async function fetchPaper(paperId: number) {
  return request<Paper>(`/${paperId}`, undefined, PAPER_API)
}

export function pdfUrl(filename: string) {
  return `${API}/pdf/${encodeURIComponent(filename)}?token=${encodeURIComponent(getToken() || '')}`
}

export async function submitAnswers(answers: { questionId: number; answer: string }[]) {
  return request<SubmitResult>('/submit', {
    method: 'POST',
    body: JSON.stringify({ answers }),
  })
}

export async function explainQuestion(questionId: number) {
  return request<Explanation>(`/${questionId}/explanation`, { method: 'POST' })
}

export async function fetchQuestionContext(questionId: number) {
  return request<QuestionContext>(`/${questionId}/context`)
}

export async function translateMaterial(materialId: number) {
  return request<Translation>(`/${materialId}/translation`, { method: 'POST' }, '/api/materials')
}

export async function translateMaterialStream(
  materialId: number,
  onDelta: (text: string) => void,
): Promise<Translation> {
  const res = await fetch(`/api/materials/${materialId}/translation/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${getToken()}`,
      ...aiHeader(),
    },
  })
  if (!res.ok || !res.body) throw new Error('翻译失败')
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let translation = ''
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n\n')
    buffer = parts.pop() ?? ''
    for (const part of parts) {
      const line = part.trim()
      if (!line.startsWith('data:')) continue
      const event = JSON.parse(line.slice(5)) as { delta?: string; done?: boolean; translation?: string }
      if (event.delta) {
        translation += event.delta
        onDelta(translation)
      }
      if (event.done && event.translation) translation = event.translation
    }
  }
  return { materialId, translation, source: 'ai' }
}

export async function fetchWrongQuestions() {
  return request<WrongQuestion[]>('/wrong')
}

export async function removeWrongQuestion(questionId: number) {
  return request<void>(`/wrong/${questionId}`, { method: 'DELETE' })
}
