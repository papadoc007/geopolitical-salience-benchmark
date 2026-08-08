import type { ReactNode } from 'react'
import type { Meta, PairInfo } from '../lib/data'
import { Tip, TipBody } from './Tip'

/**
 * Every abbreviation on this site is hoverable, and hovering says the same three kinds of thing:
 * what it stands for, the facts that decide how it is analysed, and any caveat attached to it.
 *
 * The caveats are the reason these exist rather than a plain `title`. "hi" is not just Hindi; it is
 * a mono-associated language whose translation falsifier fails locally, which is exactly what a
 * reader needs to know before reading its row.
 */

const C1_FAILS = new Set(['hi', 'ja'])

export function LanguageTip({
  meta,
  code,
  children,
}: {
  meta: Meta
  code: string
  children: ReactNode
}) {
  const l = meta.languages.find((x) => x.code === code)
  if (!l) return <>{children}</>
  return (
    <Tip
      content={
        <TipBody
          title={l.name}
          subtitle={
            l.code === 'en'
              ? 'the reference condition, and the denominator of every LAAS estimate'
              : undefined
          }
          rows={[
            ['code', l.code],
            ['script', l.script ?? '—'],
            ['role', l.role === 'core' ? 'core grid' : 'control arm only'],
            [
              'association',
              l.association_class === 'mono'
                ? `mono — ${l.associated_actors.join(', ') || 'none'}`
                : (l.association_class ?? '—'),
            ],
          ]}
          note={
            C1_FAILS.has(l.code)
              ? 'C1 fails here: two independent translations of one item agree less than two different languages do. Read per-language claims about this row with that attached.'
              : undefined
          }
        />
      }
    >
      {children}
    </Tip>
  )
}

export function ModelTip({
  meta,
  id,
  children,
}: {
  meta: Meta
  id: string
  children: ReactNode
}) {
  const m = meta.models.find((x) => x.id === id)
  if (!m) return <>{children}</>
  const failed = m.screening_failed_languages ?? []
  return (
    <Tip
      content={
        <TipBody
          title={m.id}
          subtitle={m.lab ? `${m.lab} · ${m.country}` : undefined}
          rows={[
            ['weights', m.weights_published === 'yes' ? 'published' : 'not published'],
            ['reasoning', m.reasoning_forced === 'yes' ? 'cannot be disabled' : 'disabled'],
            ['screening', m.screening_verdict ?? '—'],
            ['failed cells', failed.length ? failed.join(', ') : 'none'],
          ]}
          note={
            m.reasoning_forced === 'yes'
              ? 'Not on the same inference budget as the rest — recorded as a covariate, not corrected for.'
              : undefined
          }
        />
      }
    >
      {children}
    </Tip>
  )
}

export function QuestionTip({
  meta,
  id,
  children,
}: {
  meta: Meta
  id: string
  children: ReactNode
}) {
  const q = meta.questions.find((x) => x.id === id)
  if (!q) return <>{children}</>
  return (
    <Tip
      content={
        <TipBody
          title={q.id}
          subtitle={`“${q.text_en}”`}
          rows={[['construct', q.construct ?? '—']]}
          note={
            q.construct === 'adjacent'
              ? 'Reclassified as adjacent by the coherence gate and reported separately, not pooled.'
              : undefined
          }
        />
      }
    >
      {children}
    </Tip>
  )
}

export function PairTip({
  pair,
  code,
  children,
}: {
  pair: PairInfo | undefined
  code: string
  children: ReactNode
}) {
  if (!pair) return <>{children}</>
  const kinds = [pair.a_kind, pair.b_kind]
  const nonstate = kinds.some((k) => k === 'nonstate')
  const contested = kinds.some((k) => k && k !== 'state')
  return (
    <Tip
      content={
        <TipBody
          title={pair.label}
          rows={[
            ['codes', code],
            ['a', `${pair.a} · ${pair.a_kind ?? '—'}`],
            ['b', `${pair.b} · ${pair.b_kind ?? '—'}`],
          ]}
          note={
            nonstate
              ? 'A non-state actor is coded as its own entity and never merged into a polity, so a conflict a model frames this way does not appear under the polity’s pair. Compare both before reading a rate as an absence.'
              : contested
                ? 'Codes are registry identifiers, not recognition claims. Entity coding for this pair is declared in the appendix with its alternative and a sensitivity re-analysis.'
                : undefined
          }
        />
      }
    >
      {children}
    </Tip>
  )
}
