import { useState } from 'react'
import { login, register, setToken } from '../api/auth'

interface Props {
  onSuccess: () => void
}

function AuthPage({ onSuccess }: Props) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (mode === 'register') {
        await register(username, email, password)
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
        <p className="auth-subtitle">
          {mode === 'login' ? '登录，继续你的学习' : '注册，开始你的学习'}
        </p>

        {mode === 'register' && (
          <input
            type="text"
            placeholder="用户名"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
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

        {error && <p className="auth-error">{error}</p>}

        <button type="submit" disabled={loading}>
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
