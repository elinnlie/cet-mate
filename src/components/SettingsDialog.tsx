import { useEffect, useState } from 'react'
import { clearAiKey, getAiKey, setAiKey } from '../api/aiKey'

interface Props {
  open: boolean
  onClose: () => void
}

function SettingsDialog({ open, onClose }: Props) {
  const [value, setValue] = useState('')
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    if (open) {
      setValue(getAiKey())
      setSaved(false)
    }
  }, [open])

  if (!open) return null

  function save() {
    if (value.trim()) {
      setAiKey(value)
    } else {
      clearAiKey()
    }
    setSaved(true)
  }

  return (
    <div className="dialog-backdrop" onClick={onClose}>
      <div className="dialog" onClick={(event) => event.stopPropagation()}>
        <div className="dialog-head">
          <h2>设置</h2>
          <button className="dialog-close" onClick={onClose} aria-label="关闭">
            ×
          </button>
        </div>

        <div className="dialog-body">
          <label className="dialog-label" htmlFor="ai-key">
            AI Key
          </label>
          <input
            id="ai-key"
            className="dialog-input"
            type="password"
            placeholder="sk-..."
            value={value}
            onChange={(event) => {
              setValue(event.target.value)
              setSaved(false)
            }}
          />
          <p className="dialog-hint">
            AI 学习助手、写作批改、拍照识别、题目解析都要用它。Key 只存在当前浏览器，不会上传到服务器。
            可以在 platform.deepseek.com 创建。
          </p>
          {saved && <p className="dialog-ok">已保存</p>}
        </div>

        <div className="dialog-foot">
          <button
            className="text-btn"
            onClick={() => {
              clearAiKey()
              setValue('')
              setSaved(true)
            }}
          >
            清除
          </button>
          <button className="primary-btn" onClick={save}>
            保存
          </button>
        </div>
      </div>
    </div>
  )
}

export default SettingsDialog
