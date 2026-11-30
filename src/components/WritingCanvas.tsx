import { useCallback, useEffect, useRef, useState, type PointerEvent } from 'react'

type Stroke = { color: string; width: number; points: [number, number][] }

interface Props {
  busy: boolean
  onRecognize: (base64: string) => void
}

const COLORS = ['#141413', '#2c5f8a', '#d97757']

export default function WritingCanvas({ busy, onRecognize }: Props) {
  const wrapRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [strokes, setStrokes] = useState<Stroke[]>([])
  const [color, setColor] = useState(COLORS[0])
  const drawing = useRef(false)
  const current = useRef<Stroke | null>(null)

  const drawStroke = useCallback((ctx: CanvasRenderingContext2D, s: Stroke, w: number, h: number) => {
    ctx.beginPath()
    ctx.strokeStyle = s.color
    ctx.lineWidth = s.width
    ctx.moveTo(s.points[0][0] * w, s.points[0][1] * h)
    for (const [x, y] of s.points.slice(1)) ctx.lineTo(x * w, y * h)
    if (s.points.length === 1) ctx.lineTo(s.points[0][0] * w + 0.1, s.points[0][1] * h)
    ctx.stroke()
  }, [])

  const paint = useCallback((list: Stroke[]) => {
    const canvas = canvasRef.current
    const wrap = wrapRef.current
    if (!canvas || !wrap) return
    const dpr = window.devicePixelRatio || 1
    const w = wrap.clientWidth
    const h = wrap.clientHeight
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr)
      canvas.height = Math.round(h * dpr)
      canvas.style.width = `${w}px`
      canvas.style.height = `${h}px`
    }
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    ctx.clearRect(0, 0, w, h)
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'
    for (const s of list) {
      if (s.points.length) drawStroke(ctx, s, w, h)
    }
  }, [drawStroke])

  useEffect(() => {
    paint(strokes)
  }, [strokes, paint])

  useEffect(() => {
    const wrap = wrapRef.current
    if (!wrap) return
    const observer = new ResizeObserver(() => paint(current.current ? [...strokes, current.current] : strokes))
    observer.observe(wrap)
    return () => observer.disconnect()
  }, [strokes, paint])

  function pointOf(e: PointerEvent<HTMLCanvasElement>): [number, number] {
    const rect = e.currentTarget.getBoundingClientRect()
    const wrap = wrapRef.current
    if (!wrap) return [0, 0]
    return [(e.clientX - rect.left) / wrap.clientWidth, (e.clientY - rect.top) / wrap.clientHeight]
  }

  function drawDot(p: [number, number], s: Stroke) {
    const canvas = canvasRef.current
    const wrap = wrapRef.current
    if (!canvas || !wrap) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    const dpr = window.devicePixelRatio || 1
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    ctx.fillStyle = s.color
    ctx.beginPath()
    ctx.arc(p[0] * wrap.clientWidth, p[1] * wrap.clientHeight, s.width / 2, 0, Math.PI * 2)
    ctx.fill()
  }

  function drawSegment(from: [number, number], to: [number, number], s: Stroke) {
    const canvas = canvasRef.current
    const wrap = wrapRef.current
    if (!canvas || !wrap) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    const dpr = window.devicePixelRatio || 1
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    ctx.strokeStyle = s.color
    ctx.lineWidth = s.width
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'
    ctx.beginPath()
    ctx.moveTo(from[0] * wrap.clientWidth, from[1] * wrap.clientHeight)
    ctx.lineTo(to[0] * wrap.clientWidth, to[1] * wrap.clientHeight)
    ctx.stroke()
  }

  function onDown(e: PointerEvent<HTMLCanvasElement>) {
    if (e.pointerType === 'touch') return
    e.preventDefault()
    drawing.current = true
    e.currentTarget.setPointerCapture(e.pointerId)
    const p = pointOf(e)
    current.current = { color, width: 2.5, points: [p] }
    drawDot(p, current.current)
  }

  function onMove(e: PointerEvent<HTMLCanvasElement>) {
    if (!drawing.current || !current.current) return
    const wrap = wrapRef.current
    if (!wrap) return
    const p = pointOf(e)
    const pts = current.current.points
    const last = pts[pts.length - 1]
    const dx = (p[0] - last[0]) * wrap.clientWidth
    const dy = (p[1] - last[1]) * wrap.clientHeight
    if (dx * dx + dy * dy < 1) return
    drawSegment(last, p, current.current)
    pts.push(p)
  }

  function onUp() {
    if (!drawing.current) return
    drawing.current = false
    const done = current.current
    current.current = null
    if (done && done.points.length) setStrokes([...strokes, done])
  }

  function recognize() {
    const canvas = canvasRef.current
    if (!canvas || !strokes.length) return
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
      <canvas
        ref={canvasRef}
        className="writing-canvas"
        onPointerDown={onDown}
        onPointerMove={onMove}
        onPointerUp={onUp}
        onPointerCancel={onUp}
      />
      <div className="writing-canvas-tools">
        {COLORS.map((c) => (
          <button
            key={c}
            className={`annotation-color${color === c ? ' active' : ''}`}
            style={{ backgroundColor: c }}
            onClick={() => setColor(c)}
            aria-label="切换笔色"
            disabled={busy}
          />
        ))}
        <button className="annotation-tool" onClick={() => setStrokes(strokes.slice(0, -1))} disabled={busy}>撤销</button>
        <button className="annotation-tool" onClick={() => setStrokes([])} disabled={busy}>清空</button>
        <button className="primary-btn writing-canvas-ok" onClick={recognize} disabled={busy || !strokes.length}>
          识别成文字
        </button>
      </div>
    </div>
  )
}
