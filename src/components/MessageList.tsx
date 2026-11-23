import MessageItem from './MessageItem'
import type { Message } from '../types/chat'

interface Props {
  messages: Message[]
}

function MessageList(props: Props) {
  return (
    <div className="message-list">
      {props.messages.map((item) => {
        return <MessageItem key={item.id} message={item} />
      })}
    </div>
  )
}

export default MessageList
