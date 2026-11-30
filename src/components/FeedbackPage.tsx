import { useEffect, useState } from 'react'
import {
  checkAdmin,
  deleteFeedback,
  listAdminFeedback,
  listPublicFeedback,
  submitFeedback,
  updateFeedbackStatus,
  type AdminFeedback,
  type FeedbackKind,
  type FeedbackStatus,
  type PublicFeedback,
} from '../api/feedback'

const FEATURES = [
  {
    title: '学习总览',
    points: ['背词、做题、学习天数一目了然', '按周查看学习趋势', '快速续接上次练习'],
  },
  {
    title: '单词学习',
    points: ['四级/六级高频、全量四本词书', '按词书顺序背诵，次次接续', 'AI 生成阅读材料，把生词放进语境', '错词本反复巩固'],
  },
  {
    title: '真题练习',
    points: ['46 套历年真题，覆盖至 2026 年', '题干、选项、官方解析齐全', '阅读文章可用触控笔写写画画', '翻译流式输出，边生成边看'],
  },
  {
    title: '听力训练',
    points: ['按套卷播放听力音频', '配合题目练习'],
  },
  {
    title: '写作翻译',
    points: ['真题题干直接开练', '拍照或手写答卷，AI 识别成文字', '流式批改，逐维度评分与建议', '历史练习可回看'],
  },
  {
    title: 'AI 学习助手',
    points: ['随时提问，流式回答', '可带着当前题目继续追问'],
  },
  {
    title: '学习计划',
    points: ['设定目标分数与考试日期', '每日任务自动排好', '按节奏推进不落空'],
  },
]

const KIND_LABEL: Record<FeedbackKind, string> = {
  suggestion: '功能建议',
  bug: '问题反馈',
  other: '其他',
}

const STATUS_LABEL: Record<FeedbackStatus, string> = {
  pending: '待处理',
  processing: '处理中',
  done: '已处理',
}

export default function FeedbackPage() {
  const [isAdmin, setIsAdmin] = useState(false)
  const [publicItems, setPublicItems] = useState<PublicFeedback[]>([])
  const [adminItems, setAdminItems] = useState<AdminFeedback[]>([])
  const [kind, setKind] = useState<FeedbackKind>('suggestion')
  const [content, setContent] = useState('')
  const [contact, setContact] = useState('')
  const [resolutionDraft, setResolutionDraft] = useState<Record<number, string>>({})
  const [filter, setFilter] = useState<'all' | FeedbackStatus>('all')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    listPublicFeedback().then(setPublicItems).catch(() => undefined)
    checkAdmin()
      .then((res) => {
        setIsAdmin(res.isAdmin)
        if (res.isAdmin) listAdminFeedback().then(setAdminItems).catch(() => undefined)
      })
      .catch(() => undefined)
  }, [])

  async function onSubmit() {
    const text = content.trim()
    if (!text) {
      setError('请先写下你的意见')
      return
    }
    setBusy('提交中…')
    setError('')
    setNotice('')
    try {
      await submitFeedback({ kind, content: text, contact: contact.trim() })
      setContent('')
      setContact('')
      setNotice('已收到，谢谢你的反馈！')
    } catch (err) {
      setError(err instanceof Error ? err.message : '提交失败')
    } finally {
      setBusy('')
    }
  }

  async function onStatus(item: AdminFeedback, status: FeedbackStatus) {
    const resolution = (resolutionDraft[item.id] || '').trim()
    if (status === 'done' && !resolution) {
      setError('请先填写修复说明，再标记为已处理')
      return
    }
    setBusy('更新中…')
    setError('')
    try {
      const updated = await updateFeedbackStatus(item.id, status, resolution)
      setAdminItems((prev) => prev.map((x) => (x.id === updated.id ? updated : x)))
      if (status === 'done') {
        setPublicItems((prev) => [updated, ...prev.filter((x) => x.id !== updated.id)])
      } else {
        setPublicItems((prev) => prev.filter((x) => x.id !== updated.id))
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '更新失败')
    } finally {
      setBusy('')
    }
  }

  async function onDelete(id: number) {
    if (!window.confirm('确定删除这条意见吗？')) return
    setBusy('删除中…')
    setError('')
    try {
      await deleteFeedback(id)
      setAdminItems((prev) => prev.filter((x) => x.id !== id))
      setPublicItems((prev) => prev.filter((x) => x.id !== id))
    } catch (err) {
      setError(err instanceof Error ? err.message : '删除失败')
    } finally {
      setBusy('')
    }
  }

  const shown = filter === 'all' ? adminItems : adminItems.filter((x) => x.status === filter)
  const counts = {
    all: adminItems.length,
    pending: adminItems.filter((x) => x.status === 'pending').length,
    processing: adminItems.filter((x) => x.status === 'processing').length,
    done: adminItems.filter((x) => x.status === 'done').length,
  }

  return (
    <div className="page-body feedback-page">
      <section className="feedback-intro">
        <h1>关于 CET Mate</h1>
        <p className="feedback-lead">一个陪你从背单词到上考场的英语学习工具。下面这些事情，现在都能在这里完成。</p>
        <div className="feature-grid">
          {FEATURES.map((f) => (
            <div key={f.title} className="feature-card">
              <h3>{f.title}</h3>
              <ul>
                {f.points.map((p) => <li key={p}>{p}</li>)}
              </ul>
            </div>
          ))}
        </div>
      </section>

      {!!publicItems.length && (
        <section className="feedback-section">
          <h2>更新日志</h2>
          <p className="feedback-sub">你提的意见，我们处理完会写在这里。</p>
          <div className="feedback-list">
            {publicItems.map((item) => (
              <div key={item.id} className="feedback-item log-item">
                <div className="feedback-item-top">
                  <span className={`feedback-kind kind-${item.kind}`}>{KIND_LABEL[item.kind]}</span>
                  <span className="feedback-meta">{new Date(item.createdAt).toLocaleDateString('zh-CN')}</span>
                  <span className="feedback-status status-done">已修复</span>
                </div>
                <p className="feedback-content">你说：{item.content}</p>
                <p className="feedback-resolution">我们：{item.resolution}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="feedback-section">
        <h2>提点意见</h2>
        <p className="feedback-sub">用起来哪里不顺手、想要什么功能，直接说。联系方式只有开发者能看到。</p>
        <div className="feedback-form">
          <select value={kind} onChange={(e) => setKind(e.target.value as FeedbackKind)} disabled={!!busy}>
            <option value="suggestion">功能建议</option>
            <option value="bug">问题反馈</option>
            <option value="other">其他</option>
          </select>
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="具体说说你的想法或遇到的问题…"
            rows={4}
            disabled={!!busy}
          />
          <input
            value={contact}
            onChange={(e) => setContact(e.target.value)}
            placeholder="联系方式（选填，仅开发者可见）"
            disabled={!!busy}
          />
          <button className="primary-btn" onClick={onSubmit} disabled={!!busy}>提交意见</button>
        </div>
        {error && <p className="error-text">{error}</p>}
        {notice && <p className="feedback-notice">{notice}</p>}
      </section>

      {isAdmin && (
        <section className="feedback-section">
          <div className="feedback-list-head">
            <h2>意见管理</h2>
            <div className="feedback-filters">
              {(['all', 'pending', 'processing', 'done'] as const).map((key) => (
                <button
                  key={key}
                  className={`feedback-filter${filter === key ? ' active' : ''}`}
                  onClick={() => setFilter(key)}
                >
                  {key === 'all' ? '全部' : STATUS_LABEL[key]} {counts[key]}
                </button>
              ))}
            </div>
          </div>
          {!shown.length && <p className="hint">还没有意见。</p>}
          <div className="feedback-list">
            {shown.map((item) => (
              <div key={item.id} className="feedback-item">
                <div className="feedback-item-top">
                  <span className={`feedback-kind kind-${item.kind}`}>{KIND_LABEL[item.kind]}</span>
                  <span className="feedback-meta">{item.username} · {new Date(item.createdAt).toLocaleString('zh-CN')}</span>
                  <span className={`feedback-status status-${item.status}`}>{STATUS_LABEL[item.status]}</span>
                </div>
                <p className="feedback-content">{item.content}</p>
                {item.contact && <p className="feedback-contact">联系方式：{item.contact}</p>}
                <input
                  className="feedback-resolution-input"
                  value={resolutionDraft[item.id] || item.resolution || ''}
                  onChange={(e) => setResolutionDraft((prev) => ({ ...prev, [item.id]: e.target.value }))}
                  placeholder="修复说明（标记已处理时必填，会公开到更新日志）"
                  disabled={!!busy}
                />
                <div className="feedback-actions">
                  {(['pending', 'processing', 'done'] as FeedbackStatus[]).map((s) => (
                    <button
                      key={s}
                      className={`annotation-tool${item.status === s ? ' active' : ''}`}
                      onClick={() => onStatus(item, s)}
                      disabled={!!busy || item.status === s}
                    >
                      标为{STATUS_LABEL[s]}
                    </button>
                  ))}
                  <button className="annotation-tool danger" onClick={() => onDelete(item.id)} disabled={!!busy}>删除</button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
