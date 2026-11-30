export interface User {
  id: number
  username: string
  email: string
  cetLevel: string | null
}

const TOKEN_KEY = 'cet_mate_token'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY)
}

export async function register(
  username: string,
  email: string,
  password: string,
): Promise<User> {
  const response = await fetch('/api/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, email, password }),
  })
  if (!response.ok) {
    const data = await response.json()
    throw new Error(data.detail || '注册失败')
  }
  return (await response.json()) as User
}

export async function login(email: string, password: string): Promise<string> {
  const response = await fetch('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  if (!response.ok) {
    const data = await response.json()
    throw new Error(data.detail || '登录失败')
  }
  const data = await response.json()
  return data.access_token as string
}

export async function getCurrentUser(): Promise<User> {
  const response = await fetch('/api/auth/me', {
    headers: { Authorization: `Bearer ${getToken()}` },
  })
  if (!response.ok) {
    throw new Error('登录已失效，请重新登录')
  }
  return (await response.json()) as User
}

export async function setCetLevel(level: string): Promise<{ cetLevel: string; wordBook: string }> {
  const response = await fetch('/api/auth/level', {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${getToken()}`,
    },
    body: JSON.stringify({ cetLevel: level }),
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(data.detail || '级别保存失败')
  }
  const data = await response.json()
  return { cetLevel: data.cet_level, wordBook: data.word_book }
}
