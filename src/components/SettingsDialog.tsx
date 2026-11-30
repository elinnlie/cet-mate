import { useEffect, useState } from 'react'
import { exportMyData } from '../api/account'
import { clearAiKey, getAiKey, setAiKey } from '../api/aiKey'

interface Props {
  open: boolean
  onClose: () => void
}

function SettingsDialog({ open, onClose }: Props) {
  const [value, setValue] = useState('')
  const [saved, setSaved] = useState(false)
  const [exportState, setExportState] = useState<'idle' | 'busy' | 'done' | 'error'>('idle')
  const [exportError, setExportError] = useState('')

  useEffect(() => {
    if (open) {
      setValue(getAiKey())
      setSaved(false)
      setExportState('idle')
      setExportError('')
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

  async function download() {
    setExportState('busy')
    setExportError('')
    try {
      await exportMyData()
      setExportState('done')
    } catch (error) {
      setExportError(error instanceof Error ? error.message : '导出失败')
      setExportState('error')
    }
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

          <div className="dialog-divider" />
          <p className="dialog-label">我的数据</p>
          <p className="dialog-hint">
            错题本、学习计划、写作记录、生词本都存在服务器上。导出成 JSON 存到自己电脑，换设备或者服务关停都不会丢。
          </p>
          <button className="text-btn dialog-export" onClick={download} disabled={exportState === 'busy'}>
            {exportState === 'busy' ? '正在导出…' : '导出我的数据（JSON）'}
          </button>
          {exportState === 'done' && <p className="dialog-ok">已下载</p>}
          {exportState === 'error' && <p className="dialog-error">{exportError}</p>}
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
