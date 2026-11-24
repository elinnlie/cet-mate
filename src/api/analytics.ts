import { getToken } from './auth'

export interface TypeAccuracy {
  questionType: string
  total: number
  correct: number
  accuracy: number
}

export interface Overview {
  learnedWords: number
  masteredWords: number
  activeDays: number
  totalAnswers: number
  accuracy: number
  typeAccuracy: TypeAccuracy[]
  studyTime: number | null
  levelPrediction: string | null
}

export async function fetchOverview(): Promise<Overview> {
  const res = await fetch('/api/analytics/overview', {
    headers: { Authorization: `Bearer ${getToken()}` },
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({}))
    throw new Error(data.detail || `请求失败 (${res.status})`)
  }
  return res.json()
}
