import { getToken } from './auth'

const API = '/api/feedback'

export type FeedbackKind = 'suggestion' | 'bug' | 'other'
export type FeedbackStatus = 'pending' | 'processing' | 'done'

export interface PublicFeedback {
  id: number
  kind: FeedbackKind
  content: string
  status: FeedbackStatus
  resolution: string | null
  createdAt: string
}

export interface AdminFeedback extends PublicFeedback {
  userId: number
  username: string
  contact: string | null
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
  if (res.status === 204) return undefined as T
  return res.json()
}

export function listPublicFeedback() {
  return request<PublicFeedback[]>('/public')
}

export function listAdminFeedback() {
  return request<AdminFeedback[]>('/admin')
}

export function checkAdmin() {
  return request<{ isAdmin: boolean }>('/admin/check')
}

export function submitFeedback(data: { kind: FeedbackKind; content: string; contact: string }) {
  return request<AdminFeedback>('', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function updateFeedbackStatus(id: number, status: FeedbackStatus, resolution: string) {
  return request<AdminFeedback>(`/${id}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status, resolution }),
  })
}

export function deleteFeedback(id: number) {
  return request<void>(`/${id}`, { method: 'DELETE' })
}
