import { useEffect, useState } from 'react'
import { fetchOverview } from '../api/analytics'
import { fetchCurrentPlan } from '../api/plan'

interface Stats {
  learned: number
  accuracy: number
  taskDone: number
  taskTotal: number
}

function ChatContextBar() {
  const [stats, setStats] = useState<Stats | null>(null)

  useEffect(() => {
    Promise.all([fetchOverview(), fetchCurrentPlan()])
      .then(([overview, plan]) => {
        const today = new Date().toLocaleDateString('sv-SE')
        const tasks = plan?.tasks.filter((t) => t.scheduledDate === today) ?? []
        setStats({
          learned: overview.learnedWords,
          accuracy: Math.round(overview.accuracy * 100),
          taskDone: tasks.filter((t) => t.status === 'done').length,
          taskTotal: tasks.length,
        })
      })
      .catch(() => {})
  }, [])

  if (!stats) return null

  return (
    <div className="chat-context">
      <span>已学 <b>{stats.learned}</b> 词</span>
      <span>正确率 <b>{stats.accuracy}%</b></span>
      <span>今日任务 <b>{stats.taskDone}/{stats.taskTotal}</b></span>
      <span className="chat-context-label">学习数据 · 实时</span>
    </div>
  )
}

export default ChatContextBar
