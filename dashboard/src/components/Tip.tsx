import { useCallback, useRef, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

/**
 * A hover card that is not clipped by anything.
 *
 * Every place this is used sits inside something with `overflow` set — a narrow filter rail, a
 * horizontally scrolling heatmap, a table with its own scrollbox — so an absolutely positioned
 * tooltip would be cut off exactly where the labels are shortest and the tooltip matters most.
 * Position is read from the trigger's bounding rect and rendered fixed, into a portal.
 *
 * `title` is deliberately NOT used: it waits about a second, cannot be styled, and cannot show the
 * two or three extra facts that make an abbreviation meaningful.
 */
export function Tip({
  content,
  children,
  className = '',
}: {
  content: ReactNode
  children: ReactNode
  className?: string
}) {
  const ref = useRef<HTMLSpanElement>(null)
  const [at, setAt] = useState<{ x: number; y: number; above: boolean } | null>(null)

  const show = useCallback(() => {
    const rect = ref.current?.getBoundingClientRect()
    if (!rect) return
    const above = rect.top > 160
    setAt({
      x: Math.min(Math.max(rect.left + rect.width / 2, 140), window.innerWidth - 140),
      y: above ? rect.top - 8 : rect.bottom + 8,
      above,
    })
  }, [])

  const hide = useCallback(() => setAt(null), [])

  return (
    <>
      <span
        ref={ref}
        className={className}
        onMouseEnter={show}
        onMouseLeave={hide}
        onFocus={show}
        onBlur={hide}
      >
        {children}
      </span>
      {at &&
        createPortal(
          <div
            role="tooltip"
            className="pointer-events-none fixed z-50 max-w-[17rem] rounded-lg border px-3 py-2 text-xs leading-relaxed shadow-xl"
            style={{
              left: at.x,
              top: at.y,
              transform: `translate(-50%, ${at.above ? '-100%' : '0'})`,
              background: 'var(--panel)',
              borderColor: 'var(--line)',
              color: 'var(--text)',
            }}
          >
            {content}
          </div>,
          document.body,
        )}
    </>
  )
}

/** The two or three facts that make a code meaningful, in a consistent shape. */
export function TipBody({
  title,
  subtitle,
  rows,
  note,
}: {
  title: ReactNode
  subtitle?: ReactNode
  rows?: [string, ReactNode][]
  note?: ReactNode
}) {
  return (
    <div>
      <div className="font-medium">{title}</div>
      {subtitle && (
        <div className="mt-0.5" style={{ color: 'var(--muted)' }}>
          {subtitle}
        </div>
      )}
      {rows && rows.length > 0 && (
        <dl className="mt-1.5 grid grid-cols-[auto_1fr] gap-x-2 gap-y-0.5">
          {rows.map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="text-[10px] tracking-wider uppercase" style={{ color: 'var(--faint)' }}>
                {k}
              </dt>
              <dd className="num text-[11px]">{v}</dd>
            </div>
          ))}
        </dl>
      )}
      {note && (
        <div className="mt-1.5 text-[11px]" style={{ color: 'var(--color-warn)' }}>
          {note}
        </div>
      )}
    </div>
  )
}
