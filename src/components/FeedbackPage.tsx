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
    body: '一进首页就能看到自己的学习状态：今天背了多少词、做对了多少题、连续学习了几天，都在第一屏。下方按周展示最近的学习趋势，方便你判断自己是稳步推进还是时紧时松。页面还会记住你上次练到哪里，点“继续学习”就能直接接着做，不用重新找。',
    points: ['关键数据集中在首屏，背词量、正确率、学习天数一目了然', '按周查看趋势，直观看到投入的变化', '自动记录进度，一键续接上次的练习'],
  },
  {
    title: '单词学习',
    body: '词库覆盖四级、六级高频词以及四本完整词书，你可以按自己的目标选择。背诵按词书顺序推进，今天没背完的明天接着来，不会打乱。每个单词都有音标、释义和例句，还可以用左右箭头在单词之间切换。遇到记不牢的词，可以借助 AI 生成的阅读材料把它放进真实语境里理解，并收进错词本反复巩固。',
    points: ['四级/六级高频词 + 四本完整词书，按需选择', '按词书顺序背诵，进度自动接续', '音标、释义、例句齐全，左右箭头翻词', 'AI 生成阅读材料，把生词放进语境', '错词本反复巩固，直到记牢'],
  },
  {
    title: '真题练习',
    body: '内置历年真题，覆盖四级和六级，逐年更新。每套卷的题干、选项和官方解析都齐全，做完就能对照。阅读文章支持用触控笔直接写写画画，方便你边读边标记重点。翻译题的结果边生成边显示，不用等整段输出完。做题界面还能切换查看原卷 PDF 和答案解析。',
    points: ['四级、六级历年真题，覆盖至 2026 年', '题干、选项、官方解析齐全', '阅读文章可用触控笔标注，边读边画', '翻译流式输出，边生成边看', '原卷与解析 PDF 随时对照'],
  },
  {
    title: '听力训练',
    body: '按套卷收听听力音频，配合题目练习。书架会标注每个考次是否有可用录音，并把有音频的排在前面，避免点进去发现听不了。没有开源音频的考次也可以看题自测。',
    points: ['按套卷播放听力音频', '标注有录音/无录音，有音频优先显示', '无音频考次也能看题自测'],
  },
  {
    title: '写作翻译',
    body: '提供写作与翻译真题，选中题目就能直接开练。作答有三种方式：键盘直接输入、拍照上传答卷、或在画布上手写后由 AI 识别成文字。提交后 AI 会逐维度评分并给出建议，结果边生成边显示。写完的练习会保存下来，随时回看对比自己的进步。',
    points: ['真题题干直接开练，无需手动抄题', '键盘输入、拍照上传、手写识别三种作答方式', '流式批改，逐维度评分与建议', '历史练习可回看，对比进步'],
  },
  {
    title: 'AI 学习助手',
    body: '学习过程中有任何疑问都可以直接问，回答是流式逐字出现的，像聊天一样自然。你还可以把当前正在做的题目带进对话，让 AI 结合上下文讲解，而不是泛泛而谈。',
    points: ['随时提问，流式逐字回答', '可带着当前题目追问，结合上下文讲解'],
  },
  {
    title: '学习计划',
    body: '设定目标分数和考试日期后，系统会把每天的任务自动排好，按节奏推进。计划会跟随你选择的四级/六级级别，避免备考方向跑偏。每天照着做，长期坚持就不容易落空。',
    points: ['设定目标分数与考试日期', '每日任务自动生成', '跟随四级/六级级别，方向不跑偏'],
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
        <p className="feedback-lead">一个陪你从背单词到上考场的英语学习工具。下面详细介绍每一项能力，以及它能帮你解决什么问题。</p>
        <div className="feature-doc">
          {FEATURES.map((f, idx) => (
            <section key={f.title} className="feature-doc-section">
              <h3>{idx + 1}. {f.title}</h3>
              <p>{f.body}</p>
              <ul>
                {f.points.map((p) => <li key={p}>{p}</li>)}
              </ul>
            </section>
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
