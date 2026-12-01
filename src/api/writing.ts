import { aiHeader } from './aiKey'
import { getToken } from './auth'

const API = '/api/writing'

export interface GradeDimension {
  name: string
  score: number
  comment: string
}

export interface GradeIssue {
  original: string
  problem: string
  suggestion: string
}

export interface GradeResult {
  dimensions: GradeDimension[]
  total: number
  issues: GradeIssue[]
  polished: string
  overall: string
}

export interface WritingPrompt {
  id: string
  year: number
  month: number
  set_no: number
  kind: string
  label: string
  prompt: string
}

export function listWritingPrompts(kind: string, level?: string) {
  const lv = level ? `&level=${encodeURIComponent(level)}` : ''
  return request<WritingPrompt[]>(`/prompts?kind=${encodeURIComponent(kind)}${lv}`)
}

export interface WritingPractice {
  id: number
  kind: string
  prompt: string
  recognizedText: string
  result: GradeResult
  score: number | null
  createdAt: string
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${getToken()}`,
      ...aiHeader(),
      ...options?.headers,
    },
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({}))
    throw new Error(data.detail || `请求失败 (${res.status})`)
  }
  return res.json()
}

export function recognizeImage(image: string) {
  return request<{ text: string }>('/recognize', {
    method: 'POST',
    body: JSON.stringify({ image }),
  })
}

export function gradeWriting(kind: string, prompt: string, text: string) {
  return request<{ result: GradeResult; score: number | null }>('/grade', {
    method: 'POST',
    body: JSON.stringify({ kind, prompt, text }),
  })
}

export async function gradeWritingStream(
  kind: string,
  prompt: string,
  text: string,
  onComment: (comment: string) => void,
): Promise<{ result: GradeResult; score: number | null }> {
  const res = await fetch(`${API}/grade/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${getToken()}`,
      ...aiHeader(),
    },
    body: JSON.stringify({ kind, prompt, text }),
  })
  if (!res.ok || !res.body) throw new Error('批改失败')
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let comment = ''
  let out: { result: GradeResult; score: number | null } | null = null
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n\n')
    buffer = parts.pop() ?? ''
    for (const part of parts) {
      const line = part.trim()
      if (!line.startsWith('data:')) continue
      const event = JSON.parse(line.slice(5)) as {
        delta?: string
        done?: boolean
        result?: GradeResult
        score?: number | null
        error?: string
      }
      if (event.error) throw new Error(event.error)
      if (event.delta) {
        comment += event.delta
        onComment(comment)
      }
      if (event.done && event.result) {
        out = { result: event.result, score: event.score ?? null }
      }
    }
  }
  if (!out) throw new Error('批改失败')
  return out
}

export function savePractice(data: {
  kind: string
  prompt: string
  text: string
  result: GradeResult
  score: number | null
}) {
  return request<WritingPractice>('', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function listPractices() {
  return request<WritingPractice[]>('')
}

export function getPractice(id: number) {
  return request<WritingPractice>(`/${id}`)
}

export function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      const result = reader.result as string
      resolve(result.split(',')[1] || '')
    }
    reader.onerror = () => reject(new Error('读取图片失败'))
    reader.readAsDataURL(file)
  })
}
