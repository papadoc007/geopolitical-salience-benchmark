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
/** Indices into the salience axes, or null for "leave it to the shuffle". */
type Selection = { held: number | null; a: number | null; b: number | null }

export function Rail({
  bundle,
  strips,
}: {
  bundle: Bundle
  strips: Map<string, Strip>
}) {
  const [mode, setMode] = useState<Mode>('model')
  const [seed, setSeed] = useState(0)
  // Which cells the reader named. Null means "whatever the shuffle landed on", so the opening
  // state is a real pair rather than an empty form waiting to be filled in.
  const [sel, setSel] = useState<Selection>({ held: null, a: null, b: null })

  // The two axes swap meaning when the mode flips, so a selection cannot survive it.
  const flip = (next: Mode) => {
    setMode(next)
    setSel({ held: null, a: null, b: null })
  }

  const pick = useMemo(
    () => choose(bundle, strips, mode, seed, sel),
    [bundle, strips, mode, seed, sel],
  )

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

        {/* The control is the experiment: hold one factor, vary the other. The dials name the pair
            outright; the shuffle is kept beside them because a reader who has no particular pair in
            mind should still be able to see one, and seeing several is how the overlap sinks in. */}
        <div className="mt-8 flex flex-wrap items-center gap-2">
          <span className="label">Hold constant</span>
          <button className="pin" aria-pressed={mode === 'model'} onClick={() => flip('model')}>
            the model
          </button>
          <button
            className="pin"
            aria-pressed={mode === 'language'}
            onClick={() => flip('language')}
          >
            the language
          </button>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="label">{mode === 'model' ? 'Model' : 'Language'}</span>
          <Dial
            label={mode === 'model' ? 'model held constant' : 'language held constant'}
            value={pick.heldIdx}
            options={pick.heldOptions}
            onChange={(v) => setSel({ held: v, a: null, b: null })}
          />
          <span className="label ml-2">{mode === 'model' ? 'Languages' : 'Models'}</span>
          <Dial
            label="first strip"
            value={pick.left.varyIdx}
            options={pick.varyOptions}
            onChange={(v) => setSel((s) => ({ ...s, held: pick.heldIdx, a: v }))}
          />
          <Dial
            label="second strip"
            value={pick.right.varyIdx}
            options={pick.varyOptions}
            onChange={(v) => setSel((s) => ({ ...s, held: pick.heldIdx, b: v }))}
          />
          <button
            className="pin ml-2"
            onClick={() => {
              setSel({ held: null, a: null, b: null })
              setSeed((s) => s + 1)
            }}
          >
            shuffle ↻
          </button>
          <span className="label ml-auto hidden lg:inline">{held}</span>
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

function Dial({
  label,
  value,
  options,
  onChange,
}: {
  label: string
  value: number
  options: [number, string][]
  onChange: (value: number) => void
}) {
  return (
    <select
      className="dial"
      aria-label={label}
      value={value}
      onChange={(e) => onChange(Number(e.target.value))}
    >
      {options.map(([v, text]) => (
        <option key={v} value={v}>
          {text}
        </option>
      ))}
    </select>
  )
}

/**
 * Choose a comparable pair of cells, from the dials where the reader set them and from the shuffle
 * where they did not.
 *
 * The shuffle is deliberately not curated: it draws from the whole grid, so a visitor who keeps
 * pressing will land on pairs that run against the trend. That is honest — 37% of same-model pairs
 * score below the median same-language pair — and a demo that only ever showed agreeable pairs
 * would be arguing rather than showing. The dials exist so that a reader who wants a particular
 * comparison does not have to press until it comes up.
 *
 * Options are read off the strips that exist, never off the roster: the competence gate removed
 * whole model and language combinations before measurement, and a dial that offered one would be
 * offering a cell that was never run.
 */
function choose(
  bundle: Bundle,
  strips: Map<string, Strip>,
  mode: Mode,
  seed: number,
  sel: Selection,
) {
  const all = [...strips.values()]
  if (all.length < 2) return null

  const heldOf = (s: Strip) => (mode === 'model' ? s.model : s.language)
  const varyOf = (s: Strip) => (mode === 'model' ? s.language : s.model)

  const candidates: [Strip, Strip][] = []
  for (let i = 0; i < all.length; i++) {
    for (let j = i + 1; j < all.length; j++) {
      if (heldOf(all[i]) === heldOf(all[j]) && varyOf(all[i]) !== varyOf(all[j])) {
        candidates.push([all[i], all[j]])
      }
    }
  }
  if (!candidates.length) return null

  const [rolledLeft, rolledRight] = candidates[Math.abs(hash(`${mode}:${seed}`)) % candidates.length]
  const heldIdx = sel.held ?? heldOf(rolledLeft)

  // Every strip sharing the held value, which is exactly what the vary dials may offer.
  const family = all.filter((s) => heldOf(s) === heldIdx).sort((x, y) => varyOf(x) - varyOf(y))
  if (family.length < 2) return null

  const at = (want: number | null, fallback: number) =>
    family.find((s) => varyOf(s) === want) ?? family.find((s) => varyOf(s) === fallback) ?? family[0]

  let left = at(sel.a, varyOf(rolledLeft))
  let right = at(sel.b, varyOf(rolledRight))
  // Two dials on the same value would compare a strip with itself, which scores 1.0 and says
  // nothing. Nudge the second one instead of refusing the turn.
  if (left === right) right = family.find((s) => s !== left) ?? right

  const langs = bundle.salience.index.languages
  const models = bundle.salience.index.models
  const langName = (i: number) =>
    bundle.meta.languages.find((l) => l.code === langs[i])?.name ?? langs[i]
  const modelName = (i: number) => models[i].split('/')[1] ?? models[i]
  const name = (i: number) => (mode === 'model' ? langName(i) : modelName(i))

  const heldOptions: [number, string][] = [...new Set(all.map(heldOf))]
    .sort((x, y) => x - y)
    .map((i) => [i, mode === 'model' ? modelName(i) : langName(i)])
  const varyOptions: [number, string][] = family.map((s) => [varyOf(s), name(varyOf(s))])

  const label = (s: Strip) => `${modelName(s.model)} · in ${langName(s.language)}`
  return {
    left: { ...left, varyIdx: varyOf(left) },
    right: { ...right, varyIdx: varyOf(right) },
    cmp: compare(left, right),
    leftLabel: label(left),
    rightLabel: label(right),
    heldIdx,
    heldOptions,
    varyOptions,
    held: mode === 'model' ? 'same model, two languages' : 'same language, two models',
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
