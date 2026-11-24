import { useEffect, useState } from 'react'
import { fetchOverview, type Overview } from '../api/analytics'

interface Props {
  onGoStudy: () => void
  onGoQuiz: () => void
  onGoPlan: () => void
  onLogout: () => void
}

function AnalyticsPage({ onGoStudy, onGoQuiz, onGoPlan, onLogout }: Props) {
  const [data, setData] = useState<Overview | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    fetchOverview()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : '加载失败'))
  }, [])

  const weakest = data?.typeAccuracy[0]

  return (
    <div className="study-app">
      <div className="study-header">
        <span className="study-brand">CET Mate · 学情</span>
        <div className="study-header-right">
          <button onClick={onGoStudy}>背单词</button>
          <button onClick={onGoQuiz}>做题</button>
          <button onClick={onGoPlan}>学习计划</button>
          <button onClick={onLogout}>退出登录</button>
        </div>
      </div>

      <div className="page-body">
        <h2>学情概览</h2>
        {error && <p className="form-error">{error}</p>}
        {!data ? (
          <p>加载中…</p>
        ) : (
          <>
            <div className="stat-grid">
              <div className="stat-card">
                <span>已学单词</span>
                <strong>{data.learnedWords}</strong>
              </div>
              <div className="stat-card">
                <span>已掌握单词</span>
                <strong>{data.masteredWords}</strong>
              </div>
              <div className="stat-card">
                <span>活跃天数</span>
                <strong>{data.activeDays}</strong>
              </div>
              <div className="stat-card">
                <span>总答题数</span>
                <strong>{data.totalAnswers}</strong>
              </div>
              <div className="stat-card">
                <span>总正确率</span>
                <strong>{(data.accuracy * 100).toFixed(0)}%</strong>
              </div>
              <div className="stat-card">
                <span>学习时长</span>
                <strong className="stat-empty">暂无数据</strong>
              </div>
              <div className="stat-card">
                <span>水平预测</span>
                <strong className="stat-empty">暂无数据</strong>
              </div>
            </div>

            <div className="panel">
              <h3>各题型正确率</h3>
              {data.typeAccuracy.length === 0 ? (
                <p className="empty">暂无答题记录，去做题页练几道就有数据了。</p>
              ) : (
                data.typeAccuracy.map((item) => (
                  <div className="bar-row" key={item.questionType}>
                    <span className="bar-label">{item.questionType}</span>
                    <div className="bar-track">
                      <div
                        className={`bar-fill${item.accuracy < 0.6 ? ' weak' : ''}`}
                        style={{ width: `${Math.round(item.accuracy * 100)}%` }}
                      />
                    </div>
                    <span className="bar-value">
                      {(item.accuracy * 100).toFixed(0)}% ({item.correct}/{item.total})
                    </span>
                  </div>
                ))
              )}
            </div>

            {weakest && (
              <p className="hint">
                当前最薄弱的题型是「{weakest.questionType}」，正确率{' '}
                {(weakest.accuracy * 100).toFixed(0)}%，建议优先练这一类。
              </p>
            )}
          </>
        )}
      </div>
    </div>
  )
}

export default AnalyticsPage
