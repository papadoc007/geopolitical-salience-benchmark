import { useState } from 'react'
import { PLAIN, UI } from '../content/plain'
import { dirOf, useLang } from '../lib/lang'

/** The narrative layer: the conclusion of a tab said without the notation, in either language. */
export function Plain({ id }: { id: string }) {
  const { lang } = useLang()
  const [open, setOpen] = useState(true)
  const block = PLAIN[id]?.[lang]
  if (!block) return null
  const dir = dirOf(lang)

  return (
    <section
      className="panel p-5 sm:p-6"
      dir={dir}
      style={{ borderColor: 'var(--color-language)', background: 'var(--color-language-soft)' }}
    >
      <header className="flex items-start justify-between gap-3">
        <h3 className="display text-base font-semibold" style={{ color: 'var(--color-language)' }}>
          {block.title}
        </h3>
        <button
          onClick={() => setOpen(!open)}
          className="rounded-lg border px-2 py-0.5 text-xs"
          style={{ borderColor: 'var(--line)', color: 'var(--faint)' }}
        >
          {open ? UI.hide[lang] : UI.show[lang]}
        </button>
      </header>
      {open && (
        <div className="mt-3 max-w-3xl space-y-2.5 text-[15px] leading-relaxed" style={{ color: 'var(--muted)' }}>
          {block.body.map((p, i) => (
            <p key={i}>{p}</p>
          ))}
        </div>
      )}
    </section>
  )
}
