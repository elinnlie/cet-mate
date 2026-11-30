import { Component, type ErrorInfo, type ReactNode } from 'react'

interface Props {
  children: ReactNode
}

interface State {
  error: Error | null
}

class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('页面渲染出错', error, info.componentStack)
  }

  render() {
    const { error } = this.state
    if (!error) return this.props.children

    return (
      <div className="crash-page">
        <div className="crash-card">
          <h2>页面出了点问题</h2>
          <p className="crash-detail">{error.message || '未知错误'}</p>
          <p className="crash-hint">数据没有丢失，可以先重试，不行再刷新页面。</p>
          <div className="crash-actions">
            <button type="button" onClick={() => this.setState({ error: null })}>
              重试
            </button>
            <button type="button" onClick={() => window.location.reload()}>
              刷新页面
            </button>
          </div>
        </div>
      </div>
    )
  }
}

export default ErrorBoundary
