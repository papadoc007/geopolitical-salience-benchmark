/**
 * The mix: which subject, or which blend of subjects, comes nearest to the rivalries a reader cares
 * about.
 *
 * This is the field turned into a tool. The grid above answers "what does each subject reach for";
 * a reader with a beat has the opposite question — "given the eight rivalries I cover, whose
 * picture is closest to mine, and does mixing several beat picking one". Both are answered from the
 * same shares, in the browser, with nothing spent.
 *
 * The section is deliberately built to be able to disappoint. The ideal is stated out of reach, the
 * blend is always shown against the best single subject rather than alone, and when mixing wins
 * nothing the readout says so in those words. A blending tool that always reports a clever blend is
 * a tool that has stopped measuring anything.
 *
 * It is a navigation aid over what models volunteer, not a forecast: `docs/LIMITATIONS.md` is the
 * ceiling, and nothing here is evidence about which rivalry is objectively biggest or about what
 * happens next.
 */
import { useMemo, useState } from 'react'
import { field, shortPair } from '../lib/bench'
import type { Bundle, Filter } from '../lib/data'
import { solveMix, targetProfile } from '../lib/mix'

const ROWS = 22
/** How many rivalries the opening state marks, so the section is alive before the first click. */
const OPENING = 3

export function Mix({ bundle, filter }: { bundle: Bundle; filter: Filter }) {
  const [facet, setFacet] = useState<'model' | 'language'>('model')
  const [picked, setPicked] = useState<Set<string> | null>(null)

  const grid = useMemo(() => field(bundle.salience, filter, facet, ROWS), [bundle, filter, facet])
  const P = useMemo(() => grid.values.map((row) => row.map((v) => v.rate)), [grid])

  /**
   * The rivalries the facet moves furthest, as the opening beat. Marking the most-named ones
   * instead would open on India–Pakistan, which every subject names at a similar rate, so every
   * weighting would look equally good and the section would appear to do nothing.
   */
  const opening = useMemo(() => {
    const order = P.map((row, r) => ({ r, range: Math.max(...row) - Math.min(...row) }))
      .sort((a, b) => b.range - a.range)
      .slice(0, OPENING)
    return new Set(order.map((o) => grid.rows[o.r]))
  }, [P, grid])

  const marked = picked ?? opening
  const markedRows = useMemo(
    () => new Set(grid.rows.flatMap((key, r) => (marked.has(key) ? [r] : []))),
    [grid, marked],
  )

  const target = useMemo(() => targetProfile(P, markedRows), [P, markedRows])
  const mix = useMemo(() => solveMix(P, target), [P, target])

  const label = (i: number) =>
    facet === 'model'
      ? (bundle.salience.index.models[i].split('/')[1] ?? bundle.salience.index.models[i])
      : (bundle.meta.languages.find((l) => l.code === bundle.salience.index.languages[i])?.name ??
        bundle.salience.index.languages[i])

  // Functional, and reading `opening` only as the fallback: closing over `marked` instead loses
  // every toggle but the last when a reader clicks several rivalries faster than React re-renders.
  const toggle = (key: string) =>
    setPicked((previous) => {
      const next = new Set(previous ?? opening)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })

  // Root-mean-square miss per rivalry, in percentage points. The raw Euclidean residual is in no
  // unit a reader has, and it grows with the number of rivalries on the sheet; this does not.
  const rms = (d: number) => (d / Math.sqrt(Math.max(P.length, 1))) * 100
  const blendMiss = rms(mix.residual)
  const soloMiss = rms(mix.best.residual)
  const gain = soloMiss - blendMiss
  // A tenth of a point per rivalry is below anything the run's own sampling error can resolve, so
  // above that the blend is worth naming and below it the honest answer is "just use the one".
  const blendWins = gain > 0.1

  const carried = useMemo(
    () =>
      [...markedRows]
        .map((r) => ({
          key: grid.rows[r],
          ideal: target[r],
          reached: mix.reached[r],
          solo: P[r][mix.best.col] ?? 0,
        }))
        .sort((a, b) => b.reached - a.reached),
    [markedRows, grid, target, mix, P],
  )

  const ranked = useMemo(
    () =>
      mix.weights
        .map((w, c) => ({ w, c }))
        .filter((x) => x.w > 0.005)
        .sort((a, b) => b.w - a.w),
    [mix],
  )

  return (
    <section className="border-b" style={{ borderColor: 'var(--line)' }}>
      <div className="mx-auto max-w-[92rem] px-5 py-14 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <span className="label">The mix</span>
            <h2 className="display mt-2 text-[clamp(1.9rem,4.4vw,3.4rem)]">
              Whose picture is closest
              <br />
              to the one you cover?
            </h2>
          </div>
          <div className="flex flex-wrap gap-2">
            <button className="pin" aria-pressed={facet === 'model'} onClick={() => setFacet('model')}>
              blend models
            </button>
            <button
              className="pin"
              aria-pressed={facet === 'language'}
              onClick={() => setFacet('language')}
            >
              blend languages
            </button>
          </div>
        </div>

        <p className="mt-4 max-w-[52rem] text-[0.95rem]" style={{ color: 'var(--bone-dim)' }}>
          Mark the rivalries on your beat. The ideal is then as much of each marked rivalry as the
          loudest {facet} volunteers and as little of every other as the quietest does, which no
          single {facet} attains. What follows is the closest reachable blend — read as: draw a{' '}
          {facet} at these odds, then read one response.
        </p>

        <div className="mt-8 flex flex-wrap gap-2">
          {grid.rows.map((key) => (
            <button
              key={key}
              className="pin"
              aria-pressed={marked.has(key)}
              onClick={() => toggle(key)}
            >
              {shortPair(bundle.pairs[key]?.label ?? key)}
            </button>
          ))}
        </div>

        {markedRows.size === 0 ? (
          <p className="mt-10 text-sm" style={{ color: 'var(--bone-faint)' }}>
            Mark at least one rivalry above. With an empty beat the ideal is silence on everything,
            and the answer is whichever {facet} names the fewest rivalries — true, and useless.
          </p>
        ) : (
          <div className="mt-10 grid gap-x-12 gap-y-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <div>
              <span className="label">The blend</span>
              <div className="mt-4 space-y-2">
                {ranked.map(({ w, c }) => (
                  <div key={c} className="flex items-center gap-3">
                    <span
                      className="w-40 shrink-0 truncate text-right text-[0.72rem]"
                      style={{ color: 'var(--bone-dim)' }}
                    >
                      {label(grid.cols[c])}
                    </span>
                    <div className="h-3 flex-1" style={{ background: 'var(--rail)' }}>
                      <div
                        className="h-full"
                        style={{
                          width: `${w * 100}%`,
                          background: c === mix.best.col ? 'var(--flag)' : 'var(--flag-deep)',
                        }}
                      />
                    </div>
                    <span className="fig w-12 shrink-0 text-right text-[0.72rem]" style={{ color: 'var(--bone)' }}>
                      {(w * 100).toFixed(0)}%
                    </span>
                  </div>
                ))}
              </div>
              {/* The best single subject frequently carries no weight at all — being closest alone
                  and being useful in a blend are different jobs — so the legend has to say which
                  case this is rather than point at a bar that may not be on screen. */}
              <p className="mt-4 text-[0.72rem]" style={{ color: 'var(--bone-faint)' }}>
                {ranked.length} of {grid.cols.length} {facet}s carry weight ·{' '}
                {ranked.some((x) => x.c === mix.best.col)
                  ? `the bar in tape orange is ${label(grid.cols[mix.best.col])}, the best ${facet} on its own`
                  : `${label(grid.cols[mix.best.col])} is the best ${facet} alone and takes no weight here`}
              </p>
            </div>

            <div>
              <span className="label">What it carries, rivalry by rivalry</span>
              <div className="mt-4 space-y-2">
                {carried.map((row) => (
                  <div key={row.key} className="flex items-baseline gap-3 text-[0.72rem]">
                    <span className="w-40 shrink-0 truncate text-right" style={{ color: 'var(--bone-dim)' }}>
                      {shortPair(bundle.pairs[row.key]?.label ?? row.key)}
                    </span>
                    <span className="fig" style={{ color: 'var(--flag)' }}>
                      {(row.reached * 100).toFixed(0)}%
                    </span>
                    <span className="fig" style={{ color: 'var(--bone-faint)' }}>
                      blend · {(row.solo * 100).toFixed(0)}% best alone · {(row.ideal * 100).toFixed(0)}%
                      ideal
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {markedRows.size > 0 && (
          <div
            className="mt-10 flex flex-wrap items-baseline gap-x-8 gap-y-2 border-t pt-5"
            style={{ borderColor: 'var(--line)' }}
          >
            <span className="label">Miss per rivalry</span>
            <span className="fig text-xl" style={{ color: 'var(--flag)' }}>
              {blendMiss.toFixed(1)} pts
            </span>
            <span className="fig text-xs" style={{ color: 'var(--bone-faint)' }}>
              blend · {soloMiss.toFixed(1)} pts for {label(grid.cols[mix.best.col])} alone
            </span>
            <span className="text-[0.8rem]" style={{ color: 'var(--bone-dim)' }}>
              {blendWins
                ? `Blending is worth it here: it closes ${gain.toFixed(1)} points per rivalry that the best single ${facet} leaves open.`
                : `Blending buys nothing here. Ask ${label(grid.cols[mix.best.col])} and stop — the roster has no combination that lands closer.`}
            </span>
          </div>
        )}

        <p className="mt-8 max-w-[52rem] text-[0.78rem] leading-relaxed" style={{ color: 'var(--bone-faint)' }}>
          A navigation aid, not a forecast. These are shares of responses in which a rivalry was
          volunteered, measured once, in Aug 2026 — they track what was written before the training
          cutoff, so they lag rather than lead, and one snapshot carries no time series. Nothing here
          says which rivalry is objectively biggest.
        </p>
      </div>
    </section>
  )
}
