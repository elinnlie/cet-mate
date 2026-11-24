import { getToken } from './auth'

export interface Goal {
  id: number
  examType: string
  targetScore: number | null
  examDate: string | null
  status: string
}

export interface PlanTask {
  id: number
  taskType: string
  title: string
  scheduledDate: string | null
  status: string
}

export interface Plan {
  id: number
  title: string
  startDate: string | null
  endDate: string | null
  status: string
  tasks: PlanTask[]
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`/api/plan${path}`, {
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

export function fetchGoals() {
  return request<Goal[]>('/goals')
}

export function createGoal(data: {
  examType: string
  targetScore: number | null
  examDate: string | null
}) {
  return request<Goal>('/goals', { method: 'POST', body: JSON.stringify(data) })
}

export function deleteGoal(id: number) {
  return request<void>(`/goals/${id}`, { method: 'DELETE' })
}

export function generatePlan(data: {
  goalId: number
  dailyWords: number
  dailyQuestions: number
}) {
  return request<Plan>('/generate', { method: 'POST', body: JSON.stringify(data) })
}

export function fetchCurrentPlan() {
  return request<Plan | null>('/current')
}

export function completeTask(id: number) {
  return request<PlanTask>(`/tasks/${id}/complete`, { method: 'PATCH' })
}
