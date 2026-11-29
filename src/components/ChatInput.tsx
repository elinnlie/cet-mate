import { useState } from 'react'

interface Props {
  onSend: (content: string) => void
}

function ChatInput(props: Props) {
  const [text, setText] = useState('')

  function handleChange(event: React.ChangeEvent<HTMLInputElement>) {
    setText(event.target.value)
  }

  function handleSend() {
    if (!text.trim()) return
    props.onSend(text)
    setText('')
  }

  return (
    <div className="chat-input">
      <input value={text} onChange={handleChange} placeholder="输入你的问题，AI 助手会结合真题资料回答" />
      <button onClick={handleSend}>发送</button>
    </div>
  )
}

export default ChatInput
