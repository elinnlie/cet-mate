import { useCallback, useEffect, useRef, useState } from 'react'
import SignaturePad from 'signature_pad'

const COLORS = ['#141413', '#2c5f8a', '#d97757']
const PEN = { minWidth: 1.2, maxWidth: 3.2 }
const ERASER = { minWidth: 14, maxWidth: 18 }

interface Props {
  busy: boolean
  onRecognize: (base64: string) => void
}

export default function WritingCanvas({ busy, onRecognize }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const padRef = useRef<SignaturePad | null>(null)
  const dataRef = useRef<ReturnType<SignaturePad['toData']>>([])
  const colorRef = useRef(COLORS[0])
  const [color, setColor] = useState(COLORS[0])
  const [erasing, setErasing] = useState(false)
  const [empty, setEmpty] = useState(true)

  const syncEmpty = useCallback(() => {
    setEmpty(padRef.current?.isEmpty() ?? true)
  }, [])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const fit = () => {
      const rect = canvas.getBoundingClientRect()
      const w = Math.round(rect.width)
      const h = Math.round(rect.height)
      if (!w || !h || (canvas.width === w && canvas.height === h)) return false
      canvas.width = w
      canvas.height = h
      return true
    }
    fit()

    const pad = new SignaturePad(canvas, { ...PEN, minDistance: 1, penColor: colorRef.current })
    padRef.current = pad

    const onEnd = () => {
      dataRef.current = pad.toData()
      syncEmpty()
    }
    pad.addEventListener('endStroke', onEnd)

    const ro = new ResizeObserver(() => {
      const data = dataRef.current
      if (fit()) {
        pad.fromData(data, { clear: true })
        syncEmpty()
      }
    })
    ro.observe(canvas)

    return () => {
      ro.disconnect()
      pad.removeEventListener('endStroke', onEnd)
      pad.off()
      padRef.current = null
    }
  }, [syncEmpty])

  useEffect(() => {
    const pad = padRef.current
    if (!pad) return
    colorRef.current = color
    pad.minWidth = erasing ? ERASER.minWidth : PEN.minWidth
    pad.maxWidth = erasing ? ERASER.maxWidth : PEN.maxWidth
    pad.compositeOperation = erasing ? 'destination-out' : 'source-over'
    pad.penColor = color
  }, [erasing, color])

  function undo() {
    const pad = padRef.current
    if (!pad) return
    const data = pad.toData()
    data.pop()
    dataRef.current = data
    pad.fromData(data)
    syncEmpty()
  }

  function clear() {
    const pad = padRef.current
    if (!pad) return
    pad.clear()
    dataRef.current = []
    syncEmpty()
  }

  function recognize() {
    const pad = padRef.current
    const canvas = canvasRef.current
    if (!pad || !canvas || pad.isEmpty()) return
    const off = document.createElement('canvas')
    off.width = canvas.width
    off.height = canvas.height
    const ctx = off.getContext('2d')
    if (!ctx) return
    ctx.fillStyle = '#fff'
    ctx.fillRect(0, 0, off.width, off.height)
    ctx.drawImage(canvas, 0, 0)
    const base64 = off.toDataURL('image/png').split(',')[1] || ''
    if (base64) onRecognize(base64)
  }

  return (
    <div className="writing-canvas-wrap">
      <canvas ref={canvasRef} className={`writing-canvas${erasing ? ' erasing' : ''}`} />
      <div className="writing-canvas-tools">
        <button
          className={`annotation-tool${erasing ? ' active' : ''}`}
          onClick={() => setErasing((v) => !v)}
          disabled={busy}
        >
          {erasing ? '返回画笔' : '橡皮擦'}
        </button>
        {!erasing &&
          COLORS.map((c) => (
            <button
              key={c}
              className={`annotation-color${color === c ? ' active' : ''}`}
              style={{ backgroundColor: c }}
              onClick={() => setColor(c)}
              aria-label="切换笔色"
              disabled={busy}
            />
          ))}
        <button className="annotation-tool" onClick={undo} disabled={busy || empty}>
          撤销
        </button>
        <button className="annotation-tool" onClick={clear} disabled={busy || empty}>
          清空
        </button>
        <button className="primary-btn writing-canvas-ok" onClick={recognize} disabled={busy || empty}>
          识别成文字
        </button>
      </div>
    </div>
  )
}
