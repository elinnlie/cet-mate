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
