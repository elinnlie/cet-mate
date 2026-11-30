import { useEffect, useState, type ReactNode } from 'react'
import type { Conversation } from '../types/chat'
import SettingsDialog from './SettingsDialog'

export type View = 'analytics' | 'study' | 'quiz' | 'listening' | 'writing' | 'chat' | 'plan' | 'feedback'

const NAV: { key: View; label: string; hint?: string }[] = [
  { key: 'analytics', label: '学习总览' },
  { key: 'study', label: '单词学习' },
  { key: 'quiz', label: '真题练习' },
  { key: 'listening', label: '听力训练' },
  { key: 'writing', label: '写作翻译' },
  { key: 'feedback', label: '产品与反馈' },
]

interface Props {
  view: View
  topbarTools: ReactNode
  onNavigate: (view: View) => void
  username: string
  onLogout: () => void
  conversations: Conversation[]
  activeId: number | null
  onSelectConversation: (id: number) => void
  onCreateConversation: () => void
  children: ReactNode
}

function MenuIcon() {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
      <path d="M4 7h16M4 12h16M4 17h16" />
    </svg>
  )
}

function AppShell({
  view,
  topbarTools,
  onNavigate,
  username,
  onLogout,
  conversations,
  activeId,
  onSelectConversation,
  onCreateConversation,
  children,
}: Props) {
  const [sidebarOpen, setSidebarOpen] = useState(() => window.innerWidth > 1100)
  const [settingsOpen, setSettingsOpen] = useState(false)

  useEffect(() => {
    const close = () => setSidebarOpen(false)
    window.addEventListener('cetmate:close-sidebar', close)
    return () => window.removeEventListener('cetmate:close-sidebar', close)
  }, [])

  useEffect(() => {
    const openSettings = () => setSettingsOpen(true)
    window.addEventListener('cetmate:open-settings', openSettings)
    return () => window.removeEventListener('cetmate:open-settings', openSettings)
  }, [])

  function navigate(target: View) {
    onNavigate(target)
    setSidebarOpen(false)
  }

  function selectConversation(id: number) {
    onSelectConversation(id)
    setSidebarOpen(false)
  }

  function createConversation() {
    onCreateConversation()
    setSidebarOpen(false)
  }

  return (
    <div className={`app-shell${sidebarOpen ? '' : ' sidebar-closed'}`}>
      <aside className="sidebar">
        <div className="drawer-head">
          <button
            className="topbar-icon"
            onClick={() => setSidebarOpen(false)}
            aria-label="收起导航"
            title="收起导航"
          >
            <MenuIcon />
          </button>
          <span className="sidebar-title">CET Mate</span>
        </div>

        <nav className="sidebar-nav">
          {NAV.map((item) => (
            <button
              key={item.key}
              className={`nav-item${view === item.key || (view === 'plan' && item.key === 'analytics') ? ' active' : ''}`}
              onClick={() => navigate(item.key)}
            >
              <span>{item.label}</span>
              {item.hint && <em>{item.hint}</em>}
            </button>
          ))}
        </nav>

        <div className="sidebar-conversations">
          <div className="side-label">AI 学习助手</div>
          <button className="side-new" onClick={createConversation}>
            + 新建对话
          </button>
          <div className="side-conv-list">
            {conversations.map((item) => (
              <button
                key={item.id}
                className={`side-conv${view === 'chat' && item.id === activeId ? ' active' : ''}`}
                onClick={() => selectConversation(item.id)}
              >
                {item.title}
              </button>
            ))}
          </div>
        </div>

        <div className="sidebar-foot">
          <span className="sidebar-user">{username}</span>
          <button onClick={() => setSettingsOpen(true)}>设置</button>
          <button onClick={onLogout}>退出</button>
        </div>
      </aside>

      <div className="app-body">
        <header className="app-topbar">
          {!sidebarOpen && (
            <button
              className="topbar-icon"
              onClick={() => setSidebarOpen(true)}
              aria-label="打开导航"
              title="打开导航"
            >
              <MenuIcon />
            </button>
          )}
          {topbarTools && <div className="topbar-tools">{topbarTools}</div>}
        </header>
        <main className={view === 'quiz' ? 'main-area main-area-flush' : 'main-area'}>{children}</main>
      </div>

      <SettingsDialog open={settingsOpen} onClose={() => setSettingsOpen(false)} />
    </div>
  )
}

export default AppShell
