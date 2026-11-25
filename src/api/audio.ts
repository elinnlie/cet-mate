import { getToken } from './auth'

export function audioUrl(year: number, month: number, setNo: number) {
  return `/api/audio/papers/${year}-${month}-${setNo}?token=${encodeURIComponent(getToken() || '')}`
}

export async function fetchAudioStatus(): Promise<Record<string, boolean>> {
  const res = await fetch('/api/audio/status', {
    headers: { Authorization: `Bearer ${getToken()}` },
  })
  if (!res.ok) return {}
  return res.json()
}
