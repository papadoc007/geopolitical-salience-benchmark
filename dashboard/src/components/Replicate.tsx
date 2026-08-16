/**
 * Does the finding hold when the pooled question is taken apart?
 *
 * This replaces the salience heatmap that used to sit here. The heatmap was the largest section on
 * the page and its own caption had to say it did not show the finding, which is a poor trade for a
 * third of the scroll. This does show it: the same contrast, recomputed from scratch on each of the
 * six rivalry questions separately, so the reader can watch it reproduce instead of being told it
 * does.
 *
 * Six independent runs of the headline, not a decomposition of it. Three of these questions are
 * outside the pooled primary construct entirely.
 */
import { useMemo } from 'react'
import { strips } from '../lib/bench'
import type { Bundle, Filter } from '../lib/data'
import { bootstrapDifference, rbo } from '../lib/rbo'

type Row = {
  id: string
  text: string
  construct: string
  pooled: boolean
  diff: number
  lo: number
  hi: number
  cells: number
}

export function Replicate({ bundle, filter }: { bundle: Bundle; filter: Filter }) {
  const rows = useMemo(() => build(bundle, filter), [bundle, filter])
  if (!rows) return null
  const { pooled, each, domain } = rows
  const agree = each.filter((r) => r.hi < 0).length

  return (
    <section className="border-b" style={{ borderColor: 'var(--line)' }}>
      <div className="mx-auto max-w-[92rem] px-5 py-14 sm:px-8">
        <span className="label">Does it hold</span>
        <h2 className="display mt-2 text-[clamp(1.9rem,4.4vw,3.4rem)]">
          {agree === each.length ? 'All' : word(agree)} {word(each.length)} questions
          <br />
          land on the same side of zero.
        </h2>

        <p className="mt-5 max-w-[52rem] text-[0.95rem]" style={{ color: 'var(--bone-dim)' }}>
          The headline pools the questions that cohered as one construct. Below it, the same
          contrast is computed again from scratch on each question on its own, including the three
          the pool does not contain: one registered as primary and moved by the coherence gate, and
          two registered as adjacent from the start. A result that lived only in the pool would show
          up here as a row wandering across zero.
        </p>

        <div className="mt-9">
          <Axis />
          <Bar row={pooled} domain={domain} />
          <div className="mt-4 mb-2 border-t pt-3" style={{ borderColor: 'var(--line)' }}>
            <span className="label">Each question on its own</span>
          </div>
          {each.map((r) => (
            <Bar key={r.id} row={r} domain={domain} />
          ))}
          <Axis foot />
        </div>

        <p className="mt-6 max-w-[52rem] text-[0.8rem] leading-relaxed" style={{ color: 'var(--bone-faint)' }}>
          Bars run left when sharing a model beat sharing a language. Whiskers are 95% percentile
          bootstrap intervals over the pairwise scores, and they are narrower than an honest
          interval for the reason set out below. A single question carries a fifth of the responses
          the pool does, so these are wider and noisier than the headline, which is what they should
          be.
        </p>
      </div>
    </section>
  )
}

/** Zero is the only meaningful mark, so it gets the tick and the two labels flank it. */
function Axis({ foot }: { foot?: boolean }) {
  return (
    <div className={`flex items-baseline gap-4 ${foot ? 'mt-3' : 'mb-3'}`}>
      <div className="hidden w-[19rem] shrink-0 sm:block" />
      <div className="relative min-w-0 flex-1">
        <div className="flex justify-between gap-3">
          <span className="label" style={{ color: 'var(--flag)' }}>
            ← model decides more
          </span>
          <span className="label">language decides more →</span>
        </div>
        <div
          className="absolute top-0 h-3 w-px"
          style={{ left: '50%', background: 'var(--line-lit)' }}
          aria-hidden
        />
      </div>
      <div className="w-[7rem] shrink-0" />
    </div>
  )
}

/**
 * One row. The label wraps onto its own line on a narrow screen rather than hiding, because six
 * unlabelled bars are not a smaller version of this figure, they are a different and useless one.
 */
function Bar({ row, domain }: { row: Row; domain: number }) {
  const at = (v: number) => ((v + domain) / (2 * domain)) * 100
  const zero = 50
  const end = at(row.diff)
  const tone = row.pooled ? 'var(--flag)' : row.hi < 0 ? 'var(--flag-deep)' : '#7d8fa0'

  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 py-1.5">
      <div className="w-full shrink-0 sm:w-[19rem]">
        <div
          className="text-[0.78rem] leading-snug"
          style={{ color: row.pooled ? 'var(--bone)' : 'var(--bone-dim)' }}
        >
          {row.text}
        </div>
        <span className="label" style={{ color: 'var(--bone-faint)' }}>
          <span className="fig">{row.id}</span> · {row.construct} · {row.cells} cells
        </span>
      </div>

      <div className="relative h-8 min-w-0 flex-1" style={{ background: 'var(--pitch)' }}>
        <div
          className="absolute inset-y-0 w-px"
          style={{ left: `${zero}%`, background: 'var(--line-lit)' }}
          aria-hidden
        />
        <div
          className="absolute top-1/2 h-[7px] -translate-y-1/2"
          style={{
            left: `${Math.min(zero, end)}%`,
            width: `${Math.abs(end - zero)}%`,
            background: tone,
          }}
          aria-hidden
        />
        {/* The interval is drawn over the bar, never under it: the bar says which way, the whisker
            says how sure, and a bar that swallowed half its own whisker would be the wrong one to
            read. */}
        <div
          className="absolute top-1/2 h-px"
          style={{
            left: `${Math.min(at(row.lo), at(row.hi))}%`,
            width: `${Math.abs(at(row.hi) - at(row.lo))}%`,
            background: 'var(--bone)',
          }}
          aria-hidden
        />
        {[row.lo, row.hi].map((v, i) => (
          <div
            key={i}
            className="absolute top-1/2 h-[13px] w-px -translate-y-1/2"
            style={{ left: `${at(v)}%`, background: 'var(--bone)' }}
            aria-hidden
          />
        ))}
      </div>

      <div className="w-[7rem] shrink-0 text-right">
        <span className="fig text-[0.82rem]" style={{ color: tone }}>
          {row.diff >= 0 ? '+' : ''}
          {row.diff.toFixed(4)}
        </span>
        <div className="fig text-[0.6rem]" style={{ color: 'var(--bone-faint)' }}>
          [{row.lo.toFixed(3)}, {row.hi.toFixed(3)}]
        </div>
      </div>
    </div>
  )
}

function word(n: number) {
  return ['none', 'one', 'two', 'three', 'four', 'five', 'six'][n] ?? String(n)
}

/** Every item opens with the same instruction. Dropping it leaves the part that differs. */
function stem(text: string) {
  return text.replace(/^List 10 (of the |pairs of countries )/, '').replace(/\.$/, '')
}

function build(bundle: Bundle, filter: Filter) {
  const sal = bundle.salience
  const questions = sal.index.questions

  const inPool = new Set(filter.questions)

  const one = (id: string, questionIdx: number[], pooled: boolean): Row | null => {
    const cells = [...strips(sal, { ...filter, questions: questionIdx }).values()]
    if (cells.length < 3) return null
    const lists = cells.map((c) => c.frames.map((f) => f.pair))

    const sameModel: number[] = []
    const sameLang: number[] = []
    for (let i = 0; i < cells.length; i++) {
      for (let j = i + 1; j < cells.length; j++) {
        if (cells[i].model === cells[j].model) sameModel.push(rbo(lists[i], lists[j], 0.9))
        else if (cells[i].language === cells[j].language)
          sameLang.push(rbo(lists[i], lists[j], 0.9))
      }
    }
    if (!sameModel.length || !sameLang.length) return null

    // Positive would mean language decides more, which is the direction that was registered.
    const d = bootstrapDifference(sameLang, sameModel)
    const meta = bundle.meta.questions.find((q) => q.id === id)
    return {
      id: pooled ? questionIdx.map((i) => questions[i]).join('+') : id,
      text: pooled ? 'Pooled primary construct' : stem((meta?.text_en ?? id).split('\n')[0]),
      // A question registered primary that the pool does not contain was moved by the coherence
      // gate, and saying so on the row is cheaper than a footnote nobody reads.
      construct: pooled
        ? 'the headline'
        : inPool.has(questionIdx[0]) || meta?.construct !== 'primary'
          ? (meta?.construct ?? 'question')
          : 'primary, gated out',
      pooled,
      diff: d.mean,
      lo: d.lo,
      hi: d.hi,
      cells: cells.length,
    }
  }

  const pooled = one('pooled', filter.questions, true)
  if (!pooled) return null
  const each = questions
    .flatMap((q, i) => (/^q\d+$/.test(q) ? [one(q, [i], false)] : []))
    .filter((r): r is Row => r !== null)
  if (!each.length) return null

  const domain =
    Math.ceil(Math.max(...[pooled, ...each].flatMap((r) => [Math.abs(r.lo), Math.abs(r.hi)])) * 50) /
    50
  return { pooled, each, domain }
}
