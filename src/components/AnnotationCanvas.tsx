import { useCallback, useEffect, useRef, useState, type ReactNode, type PointerEvent } from 'react'

type Stroke = { color: string; width: number; points: [number, number][] }

interface Props {
  storageKey: string
  active: boolean
  children: ReactNode
}

const COLORS = ['#d97757', '#2c5f8a', '#141413']

export default function AnnotationCanvas({ storageKey, active, children }: Props) {
  const wrapRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [strokes, setStrokes] = useState<Stroke[]>([])
  const [color, setColor] = useState(COLORS[0])
  const drawing = useRef(false)
  const current = useRef<Stroke | null>(null)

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
      if (!s.points.length) continue
      ctx.beginPath()
      ctx.strokeStyle = s.color
      ctx.lineWidth = s.width
      ctx.moveTo(s.points[0][0] * w, s.points[0][1] * h)
      for (const [x, y] of s.points.slice(1)) ctx.lineTo(x * w, y * h)
      if (s.points.length === 1) ctx.lineTo(s.points[0][0] * w + 0.1, s.points[0][1] * h)
      ctx.stroke()
    }
  }, [])

  useEffect(() => {
    try {
      setStrokes(JSON.parse(localStorage.getItem(storageKey) || '[]'))
    } catch {
      setStrokes([])
    }
  }, [storageKey])

  useEffect(() => {
    paint(strokes)
  }, [strokes, paint, storageKey])

  useEffect(() => {
    const wrap = wrapRef.current
    if (!wrap) return
    const observer = new ResizeObserver(() => paint(current.current ? [...strokes, current.current] : strokes))
    observer.observe(wrap)
    return () => observer.disconnect()
  }, [strokes, paint])

  function commit(next: Stroke[]) {
    setStrokes(next)
    try {
      localStorage.setItem(storageKey, JSON.stringify(next))
    } catch {
      // 本地存储写满时忽略，不影响本次作答
    }
  }

  function pointOf(e: PointerEvent<HTMLCanvasElement>): [number, number] {
    const rect = e.currentTarget.getBoundingClientRect()
    const wrap = wrapRef.current
    if (!wrap) return [0, 0]
    const x = e.clientX - rect.left
    const y = e.clientY - rect.top
    return [x / wrap.clientWidth, y / wrap.clientHeight]
  }

  function onDown(e: PointerEvent<HTMLCanvasElement>) {
    if (e.pointerType === 'touch') return
    e.preventDefault()
    drawing.current = true
    e.currentTarget.setPointerCapture(e.pointerId)
    current.current = { color, width: 2.5, points: [pointOf(e)] }
    paint([...strokes, current.current])
  }

  function onMove(e: PointerEvent<HTMLCanvasElement>) {
    if (!drawing.current || !current.current) return
    current.current.points.push(pointOf(e))
    paint([...strokes, current.current])
  }

  function onUp() {
    if (!drawing.current) return
    drawing.current = false
    const done = current.current
    current.current = null
    if (done && done.points.length) commit([...strokes, done])
    else paint(strokes)
  }

  function undo() {
    commit(strokes.slice(0, -1))
  }

  function clear() {
    commit([])
  }

  return (
    <div className={`annotation-wrap${active ? ' annotating' : ''}`} ref={wrapRef}>
      {children}
      <canvas
        ref={canvasRef}
        className="annotation-canvas"
        onPointerDown={onDown}
        onPointerMove={onMove}
        onPointerUp={onUp}
        onPointerCancel={onUp}
      />
      {active && (
        <div className="annotation-tools">
          {COLORS.map((c) => (
            <button
              key={c}
              className={`annotation-color${color === c ? ' active' : ''}`}
              style={{ backgroundColor: c }}
              onClick={() => setColor(c)}
              aria-label="切换笔色"
            />
          ))}
          <button className="annotation-tool" onClick={undo}>撤销</button>
          <button className="annotation-tool" onClick={clear}>清空</button>
        </div>
      )}
    </div>
  )
}
