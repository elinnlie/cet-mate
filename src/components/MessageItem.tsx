import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import type { Message } from '../types/chat'

interface Props {
  message: Message
}

function MessageItem(props: Props) {
  const isUser = props.message.role === 'user'
  const waiting = !isUser && props.message.status === 'streaming' && !props.message.content
  return (
    <div className={`message ${isUser ? 'user' : 'assistant'}`}>
      {isUser ? (
        <div className="content">{props.message.content}</div>
      ) : (
        <div className="content markdown-body">
          {waiting ? (
            <span className="typing-indicator">AI 正在生成…</span>
          ) : (
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {props.message.content}
            </ReactMarkdown>
          )}
        </div>
      )}
    </div>
  )
}

export default MessageItem
