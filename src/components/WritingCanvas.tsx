import { useCallback, useEffect, useRef, useState } from 'react'
import SignaturePad, { type PointGroup } from 'signature_pad'

interface Props {
  busy: boolean
  onRecognize: (base64: string) => void
}

const COLORS = ['#141413', '#2c5f8a', '#d97757']

export default function WritingCanvas({ busy, onRecognize }: Props) {
  const wrapRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const padRef = useRef<SignaturePad | null>(null)
  const history = useRef<PointGroup[][]>([])
  const [color, setColor] = useState(COLORS[0])
  const [erasing, setErasing] = useState(false)
  const [isEmpty, setIsEmpty] = useState(true)

  const syncEmpty = useCallback(() => {
    setIsEmpty(padRef.current?.isEmpty() ?? true)
  }, [])

  useEffect(() => {
    const canvas = canvasRef.current
    const wrap = wrapRef.current
    if (!canvas || !wrap) return

    const ratio = Math.max(window.devicePixelRatio || 1, 1)
    canvas.width = Math.round(wrap.clientWidth * ratio)
    canvas.height = Math.round(wrap.clientHeight * ratio)
    canvas.style.width = `${wrap.clientWidth}px`
    canvas.style.height = `${wrap.clientHeight}px`

    const pad = new SignaturePad(canvas, {
      minWidth: 2,
      maxWidth: 4,
      penColor: color,
    })
    padRef.current = pad

    const onEnd = () => {
      history.current.push(pad.toData())
      syncEmpty()
    }
    pad.addEventListener('endStroke', onEnd)

    return () => {
      pad.removeEventListener('endStroke', onEnd)
      pad.off()
      padRef.current = null
    }
  }, [])

  useEffect(() => {
    const pad = padRef.current
    if (!pad) return
    pad.compositeOperation = erasing ? 'destination-out' : 'source-over'
    pad.penColor = erasing ? 'rgba(0,0,0,1)' : color
  }, [erasing, color])

  function undo() {
    const pad = padRef.current
    if (!pad) return
    history.current.pop()
    const prev = history.current[history.current.length - 1] ?? []
    pad.fromData(prev)
    syncEmpty()
  }

  function clear() {
    const pad = padRef.current
    if (!pad) return
    pad.clear()
    history.current = []
    syncEmpty()
  }

  function recognize() {
    const pad = padRef.current
    const canvas = canvasRef.current
    if (!pad || !canvas || pad.isEmpty()) return
    const out = document.createElement('canvas')
    out.width = canvas.width
    out.height = canvas.height
    const ctx = out.getContext('2d')
    if (!ctx) return
    ctx.fillStyle = '#fff'
    ctx.fillRect(0, 0, out.width, out.height)
    ctx.drawImage(canvas, 0, 0)
    const base64 = out.toDataURL('image/png').split(',')[1] || ''
    if (base64) onRecognize(base64)
  }

  return (
    <div className="writing-canvas-wrap" ref={wrapRef}>
      <canvas ref={canvasRef} className="writing-canvas" />
      <div className="writing-canvas-tools">
        <button
          className={`annotation-tool${erasing ? ' active' : ''}`}
          onClick={() => setErasing((v) => !v)}
          disabled={busy}
        >
          {erasing ? '橡皮擦（点此返回画笔）' : '橡皮擦'}
        </button>
        {!erasing && COLORS.map((c) => (
          <button
            key={c}
            className={`annotation-color${color === c ? ' active' : ''}`}
            style={{ backgroundColor: c }}
            onClick={() => setColor(c)}
            aria-label="切换笔色"
            disabled={busy}
          />
        ))}
        <button className="annotation-tool" onClick={undo} disabled={busy || isEmpty}>撤销</button>
        <button className="annotation-tool" onClick={clear} disabled={busy || isEmpty}>清空</button>
        <button className="primary-btn writing-canvas-ok" onClick={recognize} disabled={busy || isEmpty}>
          识别成文字
        </button>
      </div>
    </div>
  )
}
