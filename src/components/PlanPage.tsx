import { useEffect, useState } from 'react'
import {
  completeTask,
  createGoal,
  deleteGoal,
  fetchCurrentPlan,
  fetchGoals,
  generatePlan,
  type Goal,
  type Plan,
  type PlanTask,
} from '../api/plan'

interface Props {
  onGoStudy: () => void
  onGoQuiz: () => void
  onGoAnalytics: () => void
  onLogout: () => void
}

function PlanPage({ onGoStudy, onGoQuiz, onGoAnalytics, onLogout }: Props) {
  const [goals, setGoals] = useState<Goal[]>([])
  const [plan, setPlan] = useState<Plan | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const [examType, setExamType] = useState('CET4')
  const [targetScore, setTargetScore] = useState('500')
  const [examDate, setExamDate] = useState('')
  const [goalId, setGoalId] = useState('')
  const [dailyWords, setDailyWords] = useState('20')
  const [dailyQuestions, setDailyQuestions] = useState('10')

  async function load() {
    const [goalList, current] = await Promise.all([fetchGoals(), fetchCurrentPlan()])
    setGoals(goalList)
    setPlan(current)
    if (!goalId && goalList.length) setGoalId(String(goalList[0].id))
  }

  useEffect(() => {
    load().catch((err) => setError(err instanceof Error ? err.message : '加载失败'))
  }, [])

  async function run(action: () => Promise<unknown>) {
    setBusy(true)
    setError('')
    try {
      await action()
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : '操作失败')
    } finally {
      setBusy(false)
    }
  }

  function handleAddGoal() {
    if (!examDate) {
      setError('请选择考试日期')
      return
    }
    run(() =>
      createGoal({
        examType,
        targetScore: targetScore ? Number(targetScore) : null,
        examDate,
      }),
    )
  }

  function handleGenerate() {
    if (!goalId) {
      setError('请先新建或选择一个目标')
      return
    }
    run(() =>
      generatePlan({
        goalId: Number(goalId),
        dailyWords: Number(dailyWords) || 20,
        dailyQuestions: Number(dailyQuestions) || 10,
      }),
    )
  }

  const groups: Record<string, PlanTask[]> = {}
  for (const task of plan?.tasks ?? []) {
    const key = task.scheduledDate ?? '未排期'
    if (!groups[key]) groups[key] = []
    groups[key].push(task)
  }
  const doneCount = plan?.tasks.filter((task) => task.status === 'done').length ?? 0

  return (
    <div className="study-app">
      <div className="study-header">
        <span className="study-brand">CET Mate · 学习计划</span>
        <div className="study-header-right">
          <button onClick={onGoStudy}>背单词</button>
          <button onClick={onGoQuiz}>做题</button>
          <button onClick={onGoAnalytics}>学情</button>
          <button onClick={onLogout}>退出登录</button>
        </div>
      </div>

      <div className="page-body">
        <h2>考试目标</h2>
        {error && <p className="form-error">{error}</p>}

        <div className="panel">
          {goals.length === 0 ? (
            <p className="empty">还没有目标，先在下面加一个。</p>
          ) : (
            goals.map((goal) => (
              <div className="goal-item" key={goal.id}>
                <span>
                  {goal.examType} · 目标 {goal.targetScore ?? '—'} 分 · 考试日期{' '}
                  {goal.examDate ?? '未设置'}
                </span>
                <button
                  disabled={busy}
                  onClick={() => run(() => deleteGoal(goal.id))}
                >
                  删除
                </button>
              </div>
            ))
          )}

          <div className="inline-form">
            <select value={examType} onChange={(e) => setExamType(e.target.value)}>
              <option value="CET4">CET4</option>
              <option value="CET6">CET6</option>
            </select>
            <input
              type="number"
              placeholder="目标分"
              value={targetScore}
              onChange={(e) => setTargetScore(e.target.value)}
            />
            <input type="date" value={examDate} onChange={(e) => setExamDate(e.target.value)} />
            <button disabled={busy} onClick={handleAddGoal}>
              添加目标
            </button>
          </div>
        </div>

        <h2>每日任务</h2>
        <div className="panel">
          <div className="inline-form">
            <select value={goalId} onChange={(e) => setGoalId(e.target.value)}>
              <option value="">选择目标</option>
              {goals.map((goal) => (
                <option value={goal.id} key={goal.id}>
                  {goal.examType} · {goal.examDate}
                </option>
              ))}
            </select>
            <input
              type="number"
              placeholder="每日词数"
              value={dailyWords}
              onChange={(e) => setDailyWords(e.target.value)}
            />
            <input
              type="number"
              placeholder="每日题数"
              value={dailyQuestions}
              onChange={(e) => setDailyQuestions(e.target.value)}
            />
            <button disabled={busy} onClick={handleGenerate}>
              生成计划
            </button>
          </div>
          <p className="hint">按考试日期倒推，每天生成背词和做题两项任务；新建计划会替换旧计划。</p>
        </div>

        {plan && (
          <div className="panel">
            <h3>
              {plan.title}（{plan.startDate} ~ {plan.endDate}） · 完成 {doneCount}/
              {plan.tasks.length}
            </h3>
            {Object.entries(groups).map(([date, tasks]) => (
              <div className="task-day" key={date}>
                <div className="task-day-title">{date}</div>
                {tasks.map((task) => (
                  <div className="plan-task" key={task.id}>
                    <span className={task.status === 'done' ? 'task-done' : ''}>
                      {task.status === 'done' ? '✓ ' : '○ '}
                      {task.title}
                    </span>
                    {task.status !== 'done' && (
                      <button
                        disabled={busy}
                        onClick={() => run(() => completeTask(task.id))}
                      >
                        完成
                      </button>
                    )}
                  </div>
                ))}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default PlanPage
