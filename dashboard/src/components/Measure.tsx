/**
 * The measurement, with its overlap shown rather than hidden.
 *
 * Every pairwise comparison in the grid, sorted into three bins. The means differ and the interval
 * excludes zero — and the distributions still overlap heavily. Both facts are the result. A page
 * that showed only the means would be arguing; the histograms are here so the reader can see how
 * much of each distribution sits inside the other.
 */
import { useMemo } from 'react'
import type { Strip } from '../lib/bench'
import { rbo } from '../lib/rbo'

const BINS = 34
const LO = 0.45
const HI = 0.95

export function Measure({ strips }: { strips: Map<string, Strip> }) {
  const stats = useMemo(() => distributions(strips), [strips])
  if (!stats) return null
  const { sameModel, sameLang, neither, overlapShare } = stats

  return (
    <section className="border-b" style={{ borderColor: 'var(--line)' }}>
      <div className="mx-auto max-w-[92rem] px-5 py-14 sm:px-8">
        <span className="label">The measurement</span>
        <h2 className="display mt-2 text-[clamp(1.9rem,4.4vw,3.4rem)]">
          Sharing a model buys about twice
          <br />
          what sharing a language buys.
        </h2>

        <div className="mt-9 grid gap-10 lg:grid-cols-[minmax(0,1.55fr)_minmax(0,1fr)]">
          <div>
            <Hist
              label="Same model, different language"
              values={sameModel.values}
              mean={sameModel.mean}
              tone="var(--flag)"
            />
            <Hist
              label="Same language, different model"
              values={sameLang.values}
              mean={sameLang.mean}
              tone="#7d8fa0"
            />
            <Hist
              label="Neither shared — the floor"
              values={neither.values}
              mean={neither.mean}
              tone="var(--bone-faint)"
            />
            <div className="mt-2 flex justify-between">
              <span className="fig text-[0.6rem]" style={{ color: 'var(--bone-faint)' }}>
                {LO.toFixed(2)}
              </span>
              <span className="label">rank-biased overlap of one pair of strips</span>
              <span className="fig text-[0.6rem]" style={{ color: 'var(--bone-faint)' }}>
                {HI.toFixed(2)}
              </span>
            </div>
          </div>

          <div className="space-y-6">
            <Lift
              label="Model held"
              lift={sameModel.mean - neither.mean}
              mean={sameModel.mean}
              n={sameModel.values.length}
              tone="var(--flag)"
            />
            <Lift
              label="Language held"
              lift={sameLang.mean - neither.mean}
              mean={sameLang.mean}
              n={sameLang.values.length}
              tone="#7d8fa0"
            />

            <p className="text-sm leading-relaxed" style={{ color: 'var(--bone-dim)' }}>
              Both lifts are measured against the floor of two strips sharing neither, at{' '}
              <span className="fig">{neither.mean.toFixed(4)}</span>. The registered prediction was
              that language would be the larger of the two. It is the smaller, and the difference
              excludes zero.
            </p>

            {/* The inconvenient number, stated at the same weight as the convenient ones. */}
            <p
              className="border-l-2 pl-4 text-sm leading-relaxed"
              style={{ borderColor: 'var(--flag-deep)', color: 'var(--bone-dim)' }}>
              It is a difference of averages over distributions that overlap almost completely.{' '}
              <span style={{ color: 'var(--bone)' }}>
                {(overlapShare * 100).toFixed(0)}% of same-model pairs score below the median
                same-language pair.
              </span>{' '}
              Keep pressing “another pair” on the rail and you will land on plenty that run the other
              way. The effect is real and it is small.
            </p>
          </div>
        </div>
      </div>
    </section>
  )
}

function Hist({
  label,
  values,
  mean,
  tone,
}: {
  label: string
  values: number[]
  mean: number
  tone: string
}) {
  const bins = new Array(BINS).fill(0)
  for (const v of values) {
    const t = (v - LO) / (HI - LO)
    const i = Math.max(0, Math.min(BINS - 1, Math.floor(t * BINS)))
    bins[i]++
  }
  const peak = Math.max(...bins, 1)
  const meanPos = ((mean - LO) / (HI - LO)) * 100

  return (
    <div className="mb-5">
      <div className="mb-1 flex items-baseline gap-3">
        <span className="label" style={{ color: 'var(--bone)' }}>
          {label}
        </span>
        <span className="fig text-sm" style={{ color: tone }}>
          {mean.toFixed(4)}
        </span>
      </div>
      <div className="relative h-16" style={{ background: 'var(--pitch)' }}>
        <div className="flex h-full items-end gap-px px-px">
          {bins.map((c, i) => (
            <div
              key={i}
              className="flex-1"
              style={{ height: `${(c / peak) * 100}%`, background: tone, opacity: 0.62 }}
            />
          ))}
        </div>
        {/* The mean as a tape mark, hard-edged. */}
        <div
          className="absolute inset-y-0 w-[2px]"
          style={{ left: `${meanPos}%`, background: tone }}
          aria-hidden
        />
      </div>
    </div>
  )
}

function Lift({
  label,
  lift,
  mean,
  n,
  tone,
}: {
  label: string
  lift: number
  mean: number
  n: number
  tone: string
}) {
  return (
    <div>
      <span className="label">{label}</span>
      <div className="mt-1 flex items-baseline gap-3">
        <span className="fig text-4xl" style={{ color: tone }}>
          +{lift.toFixed(4)}
        </span>
        <span className="text-xs" style={{ color: 'var(--bone-faint)' }}>
          over the floor
        </span>
      </div>
      <div className="fig mt-1 text-xs" style={{ color: 'var(--bone-faint)' }}>
        mean {mean.toFixed(4)} · n={n.toLocaleString()}
      </div>
    </div>
  )
}

function distributions(strips: Map<string, Strip>) {
  const all = [...strips.values()]
  if (all.length < 3) return null
  const lists = all.map((s) => s.frames.map((f) => f.pair))

  const sameModel: number[] = []
  const sameLang: number[] = []
  const neither: number[] = []
  for (let i = 0; i < all.length; i++) {
    for (let j = i + 1; j < all.length; j++) {
      const v = rbo(lists[i], lists[j], 0.9)
      if (all[i].model === all[j].model) sameModel.push(v)
      else if (all[i].language === all[j].language) sameLang.push(v)
      else neither.push(v)
    }
  }
  const mean = (xs: number[]) => xs.reduce((a, b) => a + b, 0) / xs.length
  const median = (xs: number[]) => {
    const s = [...xs].sort((a, b) => a - b)
    return s[Math.floor(s.length / 2)]
  }
  const langMedian = median(sameLang)
  return {
    sameModel: { values: sameModel, mean: mean(sameModel) },
    sameLang: { values: sameLang, mean: mean(sameLang) },
    neither: { values: neither, mean: mean(neither) },
    overlapShare: sameModel.filter((v) => v < langMedian).length / sameModel.length,
  }
}
