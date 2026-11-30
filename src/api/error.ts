/** FastAPI 的错误体有两种形状：detail 是字符串，或 422 的参数校验数组。 */
export function errorMessage(data: unknown, fallback: string): string {
  const detail = (data as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { msg?: unknown }
    const msg = typeof first?.msg === 'string' ? first.msg : ''
    return msg.replace(/^Value error,\s*/, '') || fallback
  }
  return fallback
}

export async function readError(response: Response, fallback: string): Promise<string> {
  try {
    return errorMessage(await response.json(), fallback)
  } catch {
    return fallback
  }
}
