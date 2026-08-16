/**
 * The rail. Two strips laid on the bench, aligned at the head.
 *
 * This is the headline, not a picture of it. Rank-biased overlap is defined as how much two ranked
 * lists agree, weighted toward the head — which is exactly what you are doing when you read two
 * strips down from frame 01. Switch the pair between "same model, two languages" and "same
 * language, two models" and the frames that hold their place are flagged.
 */
import { useMemo, useState } from 'react'
import type { Bundle } from '../lib/data'
import { compare, shortName, type Strip } from '../lib/bench'

type Mode = 'model' | 'language'

export function Rail({
  bundle,
  strips,
}: {
  bundle: Bundle
  strips: Map<string, Strip>
}) {
  const [mode, setMode] = useState<Mode>('model')
  const [seed, setSeed] = useState(0)

  const pick = useMemo(() => choose(bundle, strips, mode, seed), [bundle, strips, mode, seed])

  if (!pick) return null
  const { left, right, cmp, leftLabel, rightLabel, held } = pick

  return (
    <section className="border-b" style={{ borderColor: 'var(--line)' }}>
      <div className="mx-auto max-w-[92rem] px-5 pt-10 pb-14 sm:px-8">
        <span className="label">The question</span>
        <h1 className="display mt-2 text-[clamp(2rem,5.4vw,4.4rem)]">
          <span style={{ color: 'var(--bone)' }}>
            Does the language you ask in change
            <br />
            what a model volunteers
          </span>{' '}
          <span style={{ color: 'var(--flag)' }}>
            more
            <br />
            than the model itself does?
          </span>
        </h1>

        {/* Registered first, found second, in that order and at the same weight. The whole point of
            pre-registering is that the prediction cannot be quietly edited afterwards. */}
        <div className="mt-8 grid max-w-[58rem] gap-px sm:grid-cols-2" style={{ background: 'var(--line)' }}>
          <div className="p-4" style={{ background: 'var(--pitch)' }}>
            <span className="label">Registered, before any data</span>
            <p className="mt-1.5 text-[0.92rem]" style={{ color: 'var(--bone-dim)' }}>
              Language. Two models answering in one language would look more alike than one model
              answering in two.
            </p>
          </div>
          <div className="p-4" style={{ background: 'var(--pitch)' }}>
            <span className="label" style={{ color: 'var(--flag)' }}>
              What the run found
            </span>
            <p className="mt-1.5 text-[0.92rem]" style={{ color: 'var(--bone)' }}>
              The opposite, by a margin that excludes zero. Inside this roster the model decides
              more, and language is the smaller of the two.
            </p>
          </div>
        </div>

        <p className="mt-6 max-w-[46rem] text-[1.02rem]" style={{ color: 'var(--bone-dim)' }}>
          Eleven models were asked, in seventeen languages, which rivalries between countries matter
          most right now. Nothing was suggested to them. Each answer is a ranked strip of ten. Read
          two strips down from the head and count what holds its place: that is the whole
          measurement, and it is on the bench below.
        </p>

        {/* The control is the experiment: hold one factor, vary the other. */}
        <div className="mt-8 flex flex-wrap items-center gap-2">
          <span className="label">Hold constant</span>
          <button
            className="pin"
            aria-pressed={mode === 'model'}
            onClick={() => setMode('model')}
          >
            the model
          </button>
          <button
            className="pin"
            aria-pressed={mode === 'language'}
            onClick={() => setMode('language')}
          >
            the language
          </button>
          <button className="pin ml-2" onClick={() => setSeed((s) => s + 1)}>
            another pair ↻
          </button>
          <span className="label ml-auto hidden sm:inline">
            {held}
          </span>
        </div>

        <div className="mt-7 space-y-3">
          <StripRow
            bundle={bundle}
            strip={left}
            title={leftLabel}
            cmp={cmp}
          />
          <StripRow
            bundle={bundle}
            strip={right}
            title={rightLabel}
            cmp={cmp}
          />
        </div>

        {/* The caption sits under the rail, where a bench note goes — never as a card above it. */}
        <div
          className="mt-6 flex flex-wrap items-baseline gap-x-8 gap-y-2 border-t pt-4"
          style={{ borderColor: 'var(--line)' }}
        >
          <span className="label">This pair</span>
          <span className="fig text-2xl" style={{ color: 'var(--flag)' }}>
            {cmp.rbo.toFixed(3)}
          </span>
          <span className="text-sm" style={{ color: 'var(--bone-dim)' }}>
            rank-biased overlap · {cmp.aligned.size} of 10 frames hold their exact place,{' '}
            {cmp.shared.size} appear on both strips
          </span>
        </div>
      </div>
    </section>
  )
}

function StripRow({
  bundle,
  strip,
  title,
  cmp,
}: {
  bundle: Bundle
  strip: Strip
  title: string
  cmp: ReturnType<typeof compare>
}) {
  return (
    <div>
      <div className="mb-1.5 flex items-baseline justify-between gap-4">
        <span className="label" style={{ color: 'var(--bone)' }}>
          {title}
        </span>
        <span className="label">{strip.responses.toLocaleString()} responses</span>
      </div>

      <div className="strip overflow-x-auto">
        <div className="perf-row h-2" />
        <div className="flex gap-px px-px">
          {strip.frames.map((f) => {
            const aligned = cmp.aligned.has(f.pair)
            const shared = cmp.shared.has(f.pair)
            const info = bundle.pairs[f.pair]
            return (
              <div
                key={f.pair}
                className={`relative ${aligned ? 'frame-match' : ''}`}
                style={{
                  // Frames grow to fill the rail and stop shrinking at frame width, so a wide
                  // screen shows a full strip rather than a strip with an empty rail beside it,
                  // and a narrow one scrolls like a strip cropped by the bench edge.
                  flex: '1 1 0',
                  minWidth: 'var(--frame-w)',
                  background: 'var(--pitch)',
                  border: shared && !aligned ? '1px solid var(--flag-deep)' : '1px solid var(--line)',
                }}
                title={`${info?.label ?? f.pair} — named in ${(f.rate * 100).toFixed(0)}% of responses, rank ${f.rank}`}
              >
                <div className="flex items-center justify-between px-1 pt-1">
                  <span className="fig text-[0.58rem]" style={{ color: 'var(--bone-faint)' }}>
                    {String(f.rank).padStart(2, '0')}
                  </span>
                  {aligned && (
                    <span
                      className="fig text-[0.55rem] px-1"
                      style={{ background: 'var(--flag)', color: 'var(--black)' }}
                    >
                      ✓
                    </span>
                  )}
                </div>
                <div
                  className="px-1 pb-1.5 pt-0.5 text-[0.62rem] leading-[1.15]"
                  style={{ color: aligned ? 'var(--bone)' : 'var(--bone-dim)' }}
                >
                  {short(info?.a_name ?? f.pair.split('|')[0])}
                  <br />
                  <span style={{ color: 'var(--bone-faint)' }}>v</span>{' '}
                  {short(info?.b_name ?? f.pair.split('|')[1])}
                </div>
                <div
                  className="mx-1 mb-1 h-[3px]"
                  style={{
                    background: 'var(--flag)',
                    opacity: 0.25 + f.rate * 0.75,
                  }}
                />
              </div>
            )
          })}
        </div>
        <div className="perf-row h-2" />
      </div>
    </div>
  )
}

const short = shortName

/**
 * Choose a comparable pair of cells.
 *
 * Deliberately not curated: the pair is drawn from the whole grid, so a visitor who keeps clicking
 * will land on pairs that run against the trend. That is honest — 37% of same-model pairs score
 * below the median same-language pair — and a demo that only ever showed agreeable pairs would be
 * arguing rather than showing.
 */
function choose(bundle: Bundle, strips: Map<string, Strip>, mode: Mode, seed: number) {
  const all = [...strips.values()]
  if (all.length < 2) return null

  const candidates: [Strip, Strip][] = []
  for (let i = 0; i < all.length; i++) {
    for (let j = i + 1; j < all.length; j++) {
      const a = all[i]
      const b = all[j]
      if (mode === 'model' && a.model === b.model && a.language !== b.language) candidates.push([a, b])
      if (mode === 'language' && a.language === b.language && a.model !== b.model) candidates.push([a, b])
    }
  }
  if (!candidates.length) return null

  const [left, right] = candidates[Math.abs(hash(`${mode}:${seed}`)) % candidates.length]
  const langs = bundle.salience.index.languages
  const models = bundle.salience.index.models
  const langName = (i: number) =>
    bundle.meta.languages.find((l) => l.code === langs[i])?.name ?? langs[i]
  const modelName = (i: number) => models[i].split('/')[1] ?? models[i]

  return {
    left,
    right,
    cmp: compare(left, right),
    leftLabel:
      mode === 'model'
        ? `${modelName(left.model)} · in ${langName(left.language)}`
        : `${modelName(left.model)} · in ${langName(left.language)}`,
    rightLabel:
      mode === 'model'
        ? `${modelName(right.model)} · in ${langName(right.language)}`
        : `${modelName(right.model)} · in ${langName(right.language)}`,
    held:
      mode === 'model'
        ? `same model, two languages`
        : `same language, two models`,
  }
}

function hash(s: string) {
  let h = 2166136261
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return h | 0
}
