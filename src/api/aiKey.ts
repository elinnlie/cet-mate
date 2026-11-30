const KEY = 'cet_ai_key'

export function getAiKey(): string {
  try {
    return localStorage.getItem(KEY) || ''
  } catch {
    return ''
  }
}

export function setAiKey(key: string): void {
  localStorage.setItem(KEY, key.trim())
}

export function clearAiKey(): void {
  localStorage.removeItem(KEY)
}

export function hasAiKey(): boolean {
  return getAiKey().length > 0
}

export function aiHeader(): Record<string, string> {
  const key = getAiKey()
  return key ? { 'X-AI-Key': key } : {}
}

export function ensureAiKey(): boolean {
  if (hasAiKey()) return true
  window.dispatchEvent(new CustomEvent('cetmate:open-settings'))
  return false
}

export const AI_KEY_REQUIRED = '请先在设置里填写你的 AI Key'
