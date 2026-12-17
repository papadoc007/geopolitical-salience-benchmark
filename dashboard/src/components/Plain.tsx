import { useState } from 'react'
import { PLAIN } from '../content/plain'

/** The narrative layer: the conclusion of a tab said without the notation. */
export function Plain({ id }: { id: string }) {
  // Closed by default: the first sentence leads, the rest is one click away.
  const [open, setOpen] = useState(false)
  const block = PLAIN[id]
  if (!block) return null
  const paras = open ? block.body : block.body.slice(0, 1)

  return (
    <section
      className="border-l-2 py-1 pl-4"
      style={{ borderColor: 'var(--accent)' }}
    >
      <div className="max-w-3xl space-y-2.5 text-[15px] leading-relaxed" style={{ color: 'var(--muted)' }}>
        {paras.map((p, i) => (
          <p key={i}>
            {i === 0 && (
              <span className="font-semibold" style={{ color: 'var(--text)' }}>
                {block.title}:{' '}
              </span>
            )}
            {p}
          </p>
        ))}
      </div>
      {block.body.length > 1 && (
        <button
          onClick={() => setOpen(!open)}
          className="mt-2 text-xs underline"
          style={{ color: 'var(--faint)' }}
        >
          {open ? 'show less' : 'read more'}
        </button>
      )}
    </section>
  )
}
