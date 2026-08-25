/**
 * Mix: which model, or which blend of models, comes nearest to the rivalries a reader covers.
 *
 * Explore answers "what does each model name". A reader with a beat has the opposite question —
 * "given the rivalries I cover, whose picture is closest to mine, and does pooling several beat
 * picking one". Both run on the same shares, in the browser, with nothing spent.
 *
 * The tab is built to be able to disappoint. The ideal is stated out of reach, the blend is always
 * shown against the best single subject rather than alone, and when pooling wins nothing the
 * readout says so in those words. A blending tool that always reports a clever blend has stopped
 * measuring anything.
 *
 * Navigation over what models volunteer, not a forecast: docs/LIMITATIONS.md is the ceiling, and
 * nothing here is evidence about which rivalry is objectively biggest or about what happens next.
 */
import { useMemo, useState } from 'react'
import { profiles, type Bundle, type Filter } from '../lib/data'
import { solveMix, targetProfile } from '../lib/mix'
import { LanguageTip, ModelTip, PairTip } from './labels'
import { Chip, Panel, Stat, Verdict } from './ui'

const ROWS = 22
/** How many rivalries the opening state marks, so the tab is alive before the first click. */
const OPENING = 3

export function Mix({ bundle }: { bundle: Bundle }) {
  const { meta, salience, pairs } = bundle
  const idx = salience.index

  const [facet, setFacet] = useState<'model' | 'language'>('model')
  const [picked, setPicked] = useState<Set<string> | null>(null)

  const filter: Filter = useMemo(() => {
    const coreLangs = new Set(meta.languages.filter((l) => l.role === 'core').map((l) => l.code))
    return {
      arm: Math.max(0, idx.arms.indexOf('core')),
      models: idx.models.map((_, i) => i),
      languages: idx.languages.flatMap((c, i) => (coreLangs.has(c) ? [i] : [])),
      questions: idx.questions.flatMap((q, i) => (['q1', 'q2', 'q5'].includes(q) ? [i] : [])),
    }
  }, [idx, meta])

  const prof = useMemo(() => profiles(salience, filter, facet, ROWS), [salience, filter, facet])

  /**
   * The rivalries the facet moves furthest, as the opening beat. Marking the most-named ones
   * instead would open on India–Pakistan, which every subject names at a similar rate, so every
   * weighting would look equally good and the tab would appear to do nothing.
   */
  const opening = useMemo(() => {
    const order = prof.P.map((row, r) => ({ r, range: Math.max(...row) - Math.min(...row) }))
      .sort((a, b) => b.range - a.range)
      .slice(0, OPENING)
    return new Set(order.map((o) => prof.rows[o.r]))
  }, [prof])

  const marked = picked ?? opening
  const markedRows = useMemo(
    () => new Set(prof.rows.flatMap((key, r) => (marked.has(key) ? [r] : []))),
    [prof, marked],
  )

  const target = useMemo(() => targetProfile(prof.P, markedRows), [prof, markedRows])
  const mix = useMemo(() => solveMix(prof.P, target), [prof, target])

  // Functional, and reading `opening` only as the fallback: closing over `marked` instead loses
  // every toggle but the last when a reader clicks several rivalries faster than React re-renders.
  const toggle = (key: string) =>
    setPicked((previous) => {
      const next = new Set(previous ?? opening)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })

  const plain = (c: number) =>
    facet === 'model'
      ? (idx.models[c].split('/')[1] ?? idx.models[c])
      : (meta.languages.find((l) => l.code === idx.languages[c])?.name ?? idx.languages[c])

  // Root-mean-square miss per rivalry, in percentage points. The raw Euclidean residual is in no
  // unit a reader has, and it grows with the number of rivalries on the sheet; this does not.
  const rms = (d: number) => (d / Math.sqrt(Math.max(prof.P.length, 1))) * 100
  const blendMiss = rms(mix.residual)
  const soloMiss = rms(mix.best.residual)
  const gain = soloMiss - blendMiss
  // A tenth of a point per rivalry is below anything the run's own sampling error can resolve, so
  // above that the blend is worth naming and below it the honest answer is "just use the one".
  const blendWins = gain > 0.1

  const ranked = useMemo(
    () =>
      mix.weights
        .map((w, c) => ({ w, c }))
        .filter((x) => x.w > 0.005)
        .sort((a, b) => b.w - a.w),
    [mix],
  )

  const carried = useMemo(
    () =>
      [...markedRows]
        .map((r) => ({
          key: prof.rows[r],
          ideal: target[r],
          reached: mix.reached[r],
          solo: prof.P[r][mix.best.col] ?? 0,
        }))
        .sort((a, b) => b.reached - a.reached),
    [markedRows, prof, target, mix],
  )

  const tone = facet === 'model' ? 'model' : 'language'
  const accent = facet === 'model' ? 'var(--color-model)' : 'var(--color-language)'

  return (
    <div className="space-y-6">
      <Panel
        title="Your beat"
        subtitle={`Mark the rivalries you cover. The ideal is then as much of each marked rivalry as the loudest ${facet} volunteers and as little of every other as the quietest does — which no single ${facet} attains, so the gap is always shown.`}
        right={
          <div className="flex gap-1.5">
            <Chip active={facet === 'model'} onClick={() => setFacet('model')} tone="model">
              blend models
            </Chip>
            <Chip active={facet === 'language'} onClick={() => setFacet('language')} tone="language">
              blend languages
            </Chip>
          </div>
        }
      >
        <div className="flex flex-wrap gap-1.5">
          {prof.rows.map((key) => (
            <Chip key={key} active={marked.has(key)} onClick={() => toggle(key)} tone={tone}>
              {pairs[key]?.label ?? key}
            </Chip>
          ))}
        </div>
      </Panel>

      {markedRows.size === 0 ? (
        <Panel title="Nothing marked">
          <p className="text-sm" style={{ color: 'var(--muted)' }}>
            Mark at least one rivalry above. With an empty beat the ideal is silence on everything,
            and the answer is whichever {facet} names the fewest rivalries — true, and useless.
          </p>
        </Panel>
      ) : (
        <>
          <Panel
            title="The blend"
            subtitle={`Read as odds: draw a ${facet} this way, then read one response. ${ranked.length} of ${prof.cols.length} ${facet}s carry any weight.`}
            right={
              <Verdict ok={blendWins}>{blendWins ? 'pooling helps' : 'pooling buys nothing'}</Verdict>
            }
          >
            <div className="space-y-2.5">
              {ranked.map(({ w, c }) => (
                <div key={c} className="flex items-center gap-3">
                  <span className="w-44 shrink-0 truncate text-right text-xs" style={{ color: 'var(--muted)' }}>
                    {facet === 'model' ? (
                      <ModelTip meta={meta} id={idx.models[prof.cols[c]]}>
                        <Dotted>{plain(prof.cols[c])}</Dotted>
                      </ModelTip>
                    ) : (
                      <LanguageTip meta={meta} code={idx.languages[prof.cols[c]]}>
                        <Dotted>{plain(prof.cols[c])}</Dotted>
                      </LanguageTip>
                    )}
                  </span>
                  <div className="h-2.5 flex-1 overflow-hidden rounded-full" style={{ background: 'var(--panel-2)' }}>
                    <div
                      className="h-full rounded-full"
                      style={{
                        width: `${w * 100}%`,
                        background: accent,
                        opacity: c === mix.best.col ? 1 : 0.55,
                      }}
                    />
                  </div>
                  <span className="num w-12 shrink-0 text-right text-xs" style={{ color: 'var(--text)' }}>
                    {(w * 100).toFixed(0)}%
                  </span>
                </div>
              ))}
            </div>

            {/* The best single subject frequently carries no weight at all — being closest alone and
                being useful in a blend are different jobs — so the caption has to say which case
                this is rather than point at a bar that may not be on screen. */}
            <p className="mt-4 text-xs" style={{ color: 'var(--faint)' }}>
              {ranked.some((x) => x.c === mix.best.col)
                ? `The solid bar is ${plain(prof.cols[mix.best.col])}, the best ${facet} on its own.`
                : `${plain(prof.cols[mix.best.col])} is the best ${facet} alone and takes no weight in the blend.`}
            </p>

            <div className="mt-6 grid gap-6 border-t pt-5 sm:grid-cols-3" style={{ borderColor: 'var(--line)' }}>
              <Stat
                label="miss per rivalry"
                value={`${blendMiss.toFixed(1)} pts`}
                hint="the blend"
                tone={tone}
              />
              <Stat
                label={`best ${facet} alone`}
                value={`${soloMiss.toFixed(1)} pts`}
                hint={plain(prof.cols[mix.best.col])}
              />
              <Stat
                label="closed by pooling"
                value={`${gain.toFixed(1)} pts`}
                hint={blendWins ? 'worth doing here' : 'below what the run can resolve'}
              />
            </div>

            <p className="mt-4 text-sm" style={{ color: 'var(--muted)' }}>
              {blendWins
                ? `Pooling is worth it here: it closes ${gain.toFixed(1)} points per rivalry that the best single ${facet} leaves open.`
                : `Pooling buys nothing here. Ask ${plain(prof.cols[mix.best.col])} and stop — no combination in this roster lands closer.`}
            </p>
          </Panel>

          <Panel
            title="What it carries"
            subtitle="Rivalry by rivalry: what the blend reaches, what the best single subject reaches alone, and the ideal neither attains."
          >
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-[11px] tracking-[0.14em] uppercase" style={{ color: 'var(--faint)' }}>
                    <th className="pb-2 font-medium">rivalry</th>
                    <th className="pb-2 text-right font-medium">blend</th>
                    <th className="pb-2 text-right font-medium">best alone</th>
                    <th className="pb-2 text-right font-medium">ideal</th>
                  </tr>
                </thead>
                <tbody>
                  {carried.map((row) => (
                    <tr key={row.key} className="border-t" style={{ borderColor: 'var(--line)' }}>
                      <td className="py-2 pr-4">
                        <PairTip pair={pairs[row.key]} code={row.key}>
                          <Dotted>{pairs[row.key]?.label ?? row.key}</Dotted>
                        </PairTip>
                      </td>
                      <td className="num py-2 text-right" style={{ color: accent }}>
                        {(row.reached * 100).toFixed(0)}%
                      </td>
                      <td className="num py-2 text-right" style={{ color: 'var(--muted)' }}>
                        {(row.solo * 100).toFixed(0)}%
                      </td>
                      <td className="num py-2 text-right" style={{ color: 'var(--faint)' }}>
                        {(row.ideal * 100).toFixed(0)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <p className="mt-5 text-xs leading-relaxed" style={{ color: 'var(--faint)' }}>
              A navigation aid, not a forecast. These are shares of responses in which a rivalry was
              volunteered, measured once, in August 2026 — they track what was written before the
              training cutoff, so they lag rather than lead, and one snapshot carries no time series.
              Nothing here says which rivalry is objectively biggest.
            </p>
          </Panel>
        </>
      )}
    </div>
  )
}

/** The site's convention for "this is hoverable": a dotted underline, never a colour change. */
function Dotted({ children }: { children: React.ReactNode }) {
  return (
    <span className="underline decoration-dotted underline-offset-4 decoration-[color:var(--line)]">
      {children}
    </span>
  )
}
