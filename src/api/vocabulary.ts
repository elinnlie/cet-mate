import { getToken } from './auth'

function authHeaders(): Record<string, string> {
  const token = getToken()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function request<T>(url: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(url, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...authHeaders(), ...options.headers },
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(data.detail || '请求失败')
  }
  return (await response.json()) as T
}

export interface SessionItem {
  id: number
  wordId: number
  word: string
  phonetic: string | null
  meaning: string
  example: string | null
  itemType: 'new' | 'review'
  status: string
  masteryLevel: number
}

export interface StudySession {
  id: number
  studyDate: string
  newWordTarget: number
  status: string
  items: SessionItem[]
}

export interface ArticleWord {
  word: string
  appeared: boolean
  occurrenceCount: number
}

export interface Article {
  id: number
  title: string | null
  content: string | null
  status: string
  model: string | null
  words: ArticleWord[]
}

export interface WrongWord {
  id: number
  wordId: number
  word: string
  meaning: string
  note: string | null
  createdAt: number
}

export function getSettings(): Promise<{ dailyNewWordGoal: number }> {
  return request('/api/vocabulary/settings')
}

export function updateSettings(goal: number): Promise<{ dailyNewWordGoal: number }> {
  return request('/api/vocabulary/settings', {
    method: 'PUT',
    body: JSON.stringify({ dailyNewWordGoal: goal }),
  })
}

export function createTodaySession(): Promise<StudySession> {
  return request('/api/vocabulary/sessions/today', { method: 'POST' })
}

export function getTodaySession(): Promise<StudySession> {
  return request('/api/vocabulary/sessions/today')
}

export function submitReview(
  sessionItemId: number,
  isCorrect: boolean,
): Promise<{ masteryLevel: number; reviewCount: number; nextReviewAt: number }> {
  return request('/api/vocabulary/reviews', {
    method: 'POST',
    body: JSON.stringify({ sessionItemId, isCorrect }),
  })
}

export function generateArticle(): Promise<Article> {
  return request('/api/vocabulary/articles/generate', { method: 'POST' })
}

export function getArticle(id: number): Promise<Article> {
  return request(`/api/vocabulary/articles/${id}`)
}

export function listWrongWords(): Promise<WrongWord[]> {
  return request('/api/vocabulary/wrong-words')
}

export function addWrongWord(wordId: number, note?: string): Promise<WrongWord> {
  return request('/api/vocabulary/wrong-words', {
    method: 'POST',
    body: JSON.stringify({ wordId, note }),
  })
}

export function removeWrongWord(wordId: number): Promise<void> {
  return request(`/api/vocabulary/wrong-words/${wordId}`, { method: 'DELETE' })
}

export interface WordBook {
  key: string
  title: string
  description: string
  wordCount: number
}

export interface BookWord {
  id: number
  word: string
  phonetic: string | null
  meaning: string
  example: string | null
  frequency: number | null
}

export interface BookWordsPage {
  total: number
  page: number
  pageSize: number
  hasMore: boolean
  items: BookWord[]
}

export function listBooks(): Promise<WordBook[]> {
  return request('/api/vocabulary/books')
}

export function listBookWords(key: string, page: number): Promise<BookWordsPage> {
  return request(`/api/vocabulary/books/${key}/words?page=${page}`)
}
