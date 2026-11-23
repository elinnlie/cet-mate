import type { Conversation } from '../types/chat'

interface Props {
  conversations: Conversation[]
  onSelect: (id: string) => void
  onCreate: () => void
  activeId: string | null
}

export default function ConversationList(props: Props) {
  return (
    <div className="conversation-list">
      <button className="new-conversation" onClick={props.onCreate}>
        创建对话
      </button>
      {props.conversations.map((item) => (
        <button
          key={item.id}
          className={
            item.id === props.activeId
              ? 'conversation active'
              : 'conversation'
          }
          onClick={() => props.onSelect(item.id)}
        >
          {item.title}
        </button>
      ))}
    </div>
  )
}
