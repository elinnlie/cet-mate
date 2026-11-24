import { getToken } from './auth'

const API = '/api/questions'

export interface Question {
  id: number
  questionNo: number
  examType: string
  year: number | null
  questionType: string | null
  pdfFile: string | null
  pageNo: number | null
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
  pdfFile: string | null
  pageNo: number | null
  wrongCount: number
  status: string
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getToken()
  const res = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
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

export async function fetchQuestions(examType?: string, questionType?: string) {
  const params = new URLSearchParams()
  if (examType) params.set('exam_type', examType)
  if (questionType) params.set('question_type', questionType)
  const qs = params.toString()
  const data = await request<{ questions: Question[]; total: number }>(qs ? `?${qs}` : '')
  return data.questions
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

export async function fetchWrongQuestions() {
  return request<WrongQuestion[]>('/wrong')
}

export async function removeWrongQuestion(questionId: number) {
  return request<void>(`/wrong/${questionId}`, { method: 'DELETE' })
}
