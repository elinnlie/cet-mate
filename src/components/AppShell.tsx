import type { ReactNode } from 'react'
import type { Conversation } from '../types/chat'

export type View = 'analytics' | 'study' | 'quiz' | 'listening' | 'writing' | 'chat' | 'plan'

const NAV: { key: View; label: string; hint?: string }[] = [
  { key: 'analytics', label: '学习总览' },
  { key: 'study', label: '单词学习' },
  { key: 'quiz', label: '真题练习' },
  { key: 'listening', label: '听力训练', hint: '即将上线' },
  { key: 'writing', label: '写作翻译', hint: '即将上线' },
]

interface Props {
  view: View
  onNavigate: (view: View) => void
  username: string
  onLogout: () => void
  conversations: Conversation[]
  activeId: number | null
  onSelectConversation: (id: number) => void
  onCreateConversation: () => void
  children: ReactNode
}

function AppShell({
  view,
  onNavigate,
  username,
  onLogout,
  conversations,
  activeId,
  onSelectConversation,
  onCreateConversation,
  children,
}: Props) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">CET Mate</div>

        <nav className="sidebar-nav">
          {NAV.map((item) => (
            <button
              key={item.key}
              className={`nav-item${view === item.key || (view === 'plan' && item.key === 'analytics') ? ' active' : ''}`}
              onClick={() => onNavigate(item.key)}
            >
              <span>{item.label}</span>
              {item.hint && <em>{item.hint}</em>}
            </button>
          ))}
        </nav>

        <div className="sidebar-conversations">
          <div className="side-label">AI 学习助手</div>
          <button className="side-new" onClick={onCreateConversation}>
            + 新建对话
          </button>
          <div className="side-conv-list">
            {conversations.map((item) => (
              <button
                key={item.id}
                className={`side-conv${view === 'chat' && item.id === activeId ? ' active' : ''}`}
                onClick={() => onSelectConversation(item.id)}
              >
                {item.title}
              </button>
            ))}
          </div>
        </div>

        <div className="sidebar-foot">
          <span className="sidebar-user">{username}</span>
          <button onClick={onLogout}>退出</button>
        </div>
      </aside>

      <main className="main-area">{children}</main>
    </div>
  )
}

export default AppShell
