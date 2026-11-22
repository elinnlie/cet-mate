import type { Message } from '../types/chat'

interface Props {
  message: Message
}

function MessageItem(props: Props) {
  return (
    <div>
      <span>{props.message.role === 'user' ? '我' : '助手'}</span>
      <p>{props.message.content}</p>
    </div>
  )
}

export default MessageItem
