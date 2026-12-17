import type { ReactNode } from 'react'

export function Panel({
  title,
  subtitle,
  right,
  children,
  className = '',
}: {
  title?: ReactNode
  subtitle?: ReactNode
  right?: ReactNode
  children: ReactNode
  className?: string
}) {
  return (
    <section className={`panel pt-5 pb-2 sm:pt-6 ${className}`}>
      {(title || right) && (
        <header className="mb-4 flex flex-wrap items-start justify-between gap-3">
          <div>
            {title && <h3 className="display text-2xl font-medium">{title}</h3>}
            {subtitle && (
              <p className="mt-1 max-w-2xl text-sm" style={{ color: 'var(--muted)' }}>
                {subtitle}
              </p>
            )}
          </div>
          {right}
        </header>
      )}
      {children}
    </section>
  )
}

export function Stat({
  label,
  value,
  hint,
  tone,
}: {
  label: string
  value: ReactNode
  hint?: ReactNode
  tone?: 'language' | 'model' | 'neutral'
}) {
  const color =
    tone === 'language'
      ? 'var(--color-language)'
      : tone === 'model'
        ? 'var(--color-model)'
        : 'var(--text)'
  return (
    <div>
      <div className="eyebrow">
        {label}
      </div>
      <div className="display mt-1.5 text-4xl leading-none font-medium tabular-nums" style={{ color }}>
        {value}
      </div>
      {hint && (
        <div className="num mt-1.5 text-xs" style={{ color: 'var(--muted)' }}>
          {hint}
        </div>
      )}
    </div>
  )
}

export function Chip({
  active,
  onClick,
  children,
  tone,
}: {
  active: boolean
  onClick: () => void
  children: ReactNode
  tone?: 'language' | 'model'
}) {
  // Untoned chips are plain ink: cyan and amber are reserved for language and model.
  const accent = tone === 'model' ? 'var(--color-model)' : tone === 'language' ? 'var(--color-language)' : 'var(--text)'
  const soft = tone === 'model' ? 'var(--color-model-soft)' : tone === 'language' ? 'var(--color-language-soft)' : 'var(--panel-2)'
  return (
    <button
      type="button"
      onClick={onClick}
      className="min-h-6 rounded-full border px-2.5 py-1 text-xs transition-colors"
      style={{
        borderColor: active ? accent : 'var(--line)',
        background: active ? soft : 'transparent',
        color: active ? accent : 'var(--muted)',
      }}
    >
      {children}
    </button>
  )
}

export function Verdict({ ok, children }: { ok: boolean | null; children: ReactNode }) {
  const color = ok === null ? 'var(--faint)' : ok ? 'var(--color-good)' : 'var(--color-warn)'
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-[11px] font-medium tracking-wide uppercase"
      style={{ color, borderColor: color, background: `color-mix(in oklab, ${color} 8%, transparent)` }}
    >
      {children}
    </span>
  )
}

/** A diverging bar: cyan to the left for language, amber to the right for model. */
export function DivergingBar({ value, max }: { value: number; max: number }) {
  const pct = Math.min(100, (Math.abs(value) / max) * 100)
  const toModel = value < 0
  return (
    <div className="relative h-2.5 w-full overflow-hidden rounded-full" style={{ background: 'var(--panel-2)' }}>
      <div className="absolute inset-y-0 left-1/2 w-px" style={{ background: 'var(--line)' }} />
      <div
        className="absolute inset-y-0 rounded-full"
        style={{
          background: toModel ? 'var(--color-model)' : 'var(--color-language)',
          width: `${pct / 2}%`,
          left: toModel ? '50%' : `${50 - pct / 2}%`,
        }}
      />
    </div>
  )
}

/** Forest-plot row: a point estimate with its interval, on a shared scale. */
export function Interval({
  estimate,
  lo,
  hi,
  domain,
  tone = 'neutral',
}: {
  estimate: number
  lo: number
  hi: number
  domain: [number, number]
  tone?: 'language' | 'model' | 'neutral'
}) {
  const [min, max] = domain
  const at = (v: number) => ((Math.max(min, Math.min(max, v)) - min) / (max - min)) * 100
  const color =
    tone === 'language' ? 'var(--color-language)' : tone === 'model' ? 'var(--color-model)' : 'var(--text)'
  const crossesZero = lo <= 0 && hi >= 0
  return (
    <div className="relative h-5 w-full">
      <div className="absolute inset-y-0" style={{ left: `${at(0)}%`, width: 1, background: 'var(--line)' }} />
      <div
        className="absolute top-1/2 h-0.5 -translate-y-1/2 rounded"
        style={{ left: `${at(lo)}%`, width: `${at(hi) - at(lo)}%`, background: color, opacity: 0.45 }}
      />
      <div
        className="absolute top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rotate-45"
        style={{ left: `${at(estimate)}%`, background: crossesZero ? 'transparent' : color, border: `1.5px solid ${color}` }}
      />
    </div>
  )
}

export function Toolbar({ children }: { children: ReactNode }) {
  return <div className="flex flex-wrap items-center gap-1.5">{children}</div>
}
