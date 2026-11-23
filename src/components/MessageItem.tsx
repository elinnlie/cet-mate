import type { Message } from '../types/chat'

interface Props {
  message: Message
}

function MessageItem(props: Props) {
  return (
    <div
      className={`message ${props.message.role === 'user' ? 'user' : 'assistant'}`}
    >
      <div className="role">
        {props.message.role === 'user' ? '我' : '助手'}
      </div>
      <div className="content">{props.message.content}</div>
    </div>
  )
}

export default MessageItem
