import { useEffect, useState } from 'react'
import { fetchRegisterInfo, login, register, setToken } from '../api/auth'
import type { RegisterInfo } from '../api/auth'

interface Props {
  onSuccess: () => void
}

function AuthPage({ onSuccess }: Props) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [inviteCode, setInviteCode] = useState('')
  const [info, setInfo] = useState<RegisterInfo | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    fetchRegisterInfo()
      .then(setInfo)
      .catch(() => setInfo(null))
  }, [])

  const closed = mode === 'register' && info?.slotsLeft === 0

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    setError('')
    if (closed) {
      setError('注册名额已满')
      return
    }
    setLoading(true)
    try {
      if (mode === 'register') {
        await register(username, email, password, inviteCode)
      }
      const token = await login(email, password)
      setToken(token)
      onSuccess()
    } catch (err) {
      setError(err instanceof Error ? err.message : '操作失败')
    } finally {
      setLoading(false)
    }
  }

  function switchMode() {
    setMode((prev) => (prev === 'login' ? 'register' : 'login'))
    setError('')
  }

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={handleSubmit}>
        <h1>CET Mate</h1>

        {mode === 'register' && (
          <input
            type="text"
            placeholder="用户名"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />
        )}
        {mode === 'register' && info?.requireInvite && (
          <input
            type="text"
            placeholder="邀请码"
            value={inviteCode}
            onChange={(e) => setInviteCode(e.target.value)}
            required
          />
        )}
        <input
          type="email"
          placeholder="邮箱"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
        <input
          type="password"
          placeholder="密码"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />

        {mode === 'register' && info?.slotsLeft != null && info.slotsLeft > 0 && (
          <p className="auth-hint">还剩 {info.slotsLeft} 个注册名额</p>
        )}
        {closed && <p className="auth-error">注册名额已满，暂时无法注册</p>}
        {error && <p className="auth-error">{error}</p>}

        <button type="submit" disabled={loading || closed}>
          {loading ? '请稍候…' : mode === 'login' ? '登录' : '注册并登录'}
        </button>

        <button type="button" className="auth-switch" onClick={switchMode}>
          {mode === 'login' ? '还没有账号？去注册' : '已有账号？去登录'}
        </button>
      </form>
    </div>
  )
}

export default AuthPage
