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
 *
 * ── Two voices ──────────────────────────────────────────────────────────────────────────────────
 *
 * Every string a reader sees lives in VOICES, so the plain and technical wordings sit side by side
 * and can be read against each other. That is the point of the structure: the risk in a plain-English
 * mode is not that it reads badly, it is that it quietly claims more than the technical one. Keeping
 * the pair adjacent makes a drifting claim visible in review rather than only in production.
 *
 * Plain mode is the default. It drops the vocabulary a reader has no reason to know — beat, blend,
 * pooling, residual, roster, subject, odds, ideal — and it converts the one genuinely abstract
 * number, a root-mean-square distance in percentage points, into a comparison anybody can act on:
 * ask this one, or split your questions this way. It does not drop the caveats. Both voices carry
 * the same limits, because a reader who needs the simpler wording needs them more, not less.
 */
import { useEffect, useMemo, useState } from 'react'
import { profiles, type Bundle, type Filter } from '../lib/data'
import { solveMix, targetProfile } from '../lib/mix'
import { LanguageTip, ModelTip, PairTip } from './labels'
import { Chip, Panel, Stat, Verdict } from './ui'

const ROWS = 22
/** How many rivalries the opening state marks, so the tab is alive before the first click. */
const OPENING = 3

type Mode = 'plain' | 'technical'
type Facet = 'model' | 'language'

/** Everything the two wordings need to differ on, so nothing else in the component branches. */
type Voice = {
  modeHint: string
  beatTitle: string
  beatSubtitle: (facet: Facet) => string
  facetModel: string
  facetLanguage: string
  emptyTitle: string
  emptyBody: (facet: Facet) => string
  blendTitle: string
  blendSubtitle: (facet: Facet, used: number, total: number) => string
  verdict: (wins: boolean) => string
  bestCaption: (facet: Facet, best: string, inBlend: boolean) => string
  summary: (facet: Facet, best: string, gain: number, wins: boolean, rows: number) => string
  carriedTitle: string
  carriedSubtitle: (facet: Facet) => string
  columns: (best: string) => [string, string, string, string]
  restLabel: (n: number) => string
  tradeNote: (best: string) => string
  ceilingNote: ((facet: Facet) => string) | null
  footnote: string
}

/**
 * Narrow whatever is in storage to a mode, never cast it.
 *
 * `mode` indexes VOICES, so an unrecognised string is not a cosmetic default — it makes `v`
 * undefined, the first property read throws during render, and because the repairing effect never
 * runs for a render that threw, the bad value stays in storage and every reload throws again. There
 * is no error boundary above this component, so React unmounts the whole page: one stale key, from
 * an older build or devtools, and the entire dashboard is blank forever.
 *
 * The same cast is harmless for `gsb-theme` in App, which only ever becomes a data attribute. The
 * difference is that this value is load-bearing.
 */
export function toMode(raw: string | null): Mode {
  return raw === 'technical' || raw === 'plain' ? raw : 'plain'
}

const VOICES: Record<Mode, Voice> = {
  plain: {
    modeHint: 'Plain English. Switch to technical for the exact terms.',
    beatTitle: 'Pick the rivalries you care about',
    beatSubtitle: (facet) =>
      `Tap the pairs of countries you follow. We then work out which ${facet} to ask about them, and how often.`,
    facetModel: 'mix AI models',
    facetLanguage: 'mix languages',
    emptyTitle: 'Nothing picked yet',
    emptyBody: (facet) =>
      `Tap at least one rivalry above. If you pick none, the best answer is whichever ${facet} mentions the fewest rivalries — true, and useless.`,
    blendTitle: 'Who to ask',
    blendSubtitle: (facet, used, total) =>
      `Out of every 100 questions, split them roughly like this. The other ${total - used} ${facet}s get no share, because adding them does not bring the mix any nearer to what you picked.`,
    verdict: (wins) => (wins ? 'worth mixing' : 'just ask one'),
    bestCaption: (facet, best, inBlend) =>
      inBlend
        ? `The solid bar is ${best}. Asked on its own, it comes nearer to what you picked than any other ${facet} does.`
        : `Asked on its own, ${best} comes nearer to what you picked than any other ${facet} does — but it adds nothing once you start mixing.`,
    summary: (facet, best, gain, wins, rows) =>
      wins
        ? `Mixing beats only asking ${best}, but barely. Averaged over all ${rows} rivalries in the table below — the ones you picked and the ones you did not — it lands about ${gain.toFixed(1)} in 100 closer to what you asked for.`
        : `Just ask ${best}. Mixing does not help here — no combination of these ${facet}s gets any closer.`,
    carriedTitle: 'How often each rivalry comes up',
    carriedSubtitle: () => 'Out of 100 answers, roughly how many would mention each one.',
    columns: (best) => ['rivalry', 'with this mix', `asking only ${best}`, 'the most possible'],
    restLabel: (n) => `everything else — ${n} rivalries, on average`,
    tradeNote: (best) =>
      `The mix is not ahead of ${best} on every row, and it does not need to be. The comparison looks at the whole table at once and counts a big miss far more heavily than a small one, so giving up a point here to close a wide gap elsewhere still comes out ahead.`,
    ceilingNote: (facet) =>
      `"The most possible" is stitched together from whichever ${facet} is loudest on each rivalry you picked and whichever is quietest on each one you did not. No single ${facet} is all of those at once, so no mix can match the whole column — though it can match it on an individual row.`,
    footnote:
      'These are counts of how often each rivalry came up unprompted, on one set of questions, asked once, in August 2026. That is what AI models bring up — not what is going to happen. A model can only repeat what was written before it was trained, so it follows the news rather than getting there first, and a single snapshot cannot show a trend. It cannot tell you which rivalry is really the biggest.',
  },
  technical: {
    modeHint: 'Technical wording. Switch to plain English if this reads dense.',
    beatTitle: 'Your beat',
    beatSubtitle: (facet) =>
      `Mark the rivalries you cover. The ideal is then as much of each marked rivalry as the loudest ${facet} volunteers and as little of every other as the quietest does — which no single ${facet} attains, so the gap is always shown.`,
    facetModel: 'blend models',
    facetLanguage: 'blend languages',
    emptyTitle: 'Nothing marked',
    emptyBody: (facet) =>
      `Mark at least one rivalry above. With an empty beat the ideal is silence on everything, and the answer is whichever ${facet} names the fewest rivalries — true, and useless.`,
    blendTitle: 'The blend',
    blendSubtitle: (facet, used, total) =>
      `Read as odds: draw a ${facet} this way, then read one response. ${used} of ${total} ${facet}s carry any weight.`,
    verdict: (wins) => (wins ? 'pooling helps' : 'pooling buys nothing'),
    bestCaption: (facet, best, inBlend) =>
      inBlend
        ? `The solid bar is ${best}, the best ${facet} on its own.`
        : `${best} is the best ${facet} alone and takes no weight in the blend.`,
    summary: (facet, best, gain, wins, rows) =>
      wins
        ? `Pooling is worth it here: it closes ${gain.toFixed(1)} points of the root-mean-square gap over all ${rows} profile rows that the best single ${facet} leaves open.`
        : `Pooling buys nothing here. Ask ${best} and stop — no combination in this roster lands closer.`,
    carriedTitle: 'What it carries',
    carriedSubtitle: () =>
      'Rivalry by rivalry: what the blend reaches, what the best single subject reaches alone, and the ideal neither attains.',
    columns: () => ['rivalry', 'blend', 'best alone', 'ideal'],
    restLabel: (n) => `unmarked rivalries — mean of ${n}`,
    tradeNote: (best) =>
      `The blend trails ${best} on some marked rivalries. The objective is squared distance over the whole profile, which weights large deviations far above small ones, so a row-by-row reading can disagree with the residual without either being wrong.`,
    ceilingNote: null,
    footnote:
      'A navigation aid, not a forecast. These are shares of responses in which a rivalry was volunteered, measured once, in August 2026 — they track what was written before the training cutoff, so they lag rather than lead, and one snapshot carries no time series. Nothing here says which rivalry is objectively biggest.',
  },
}

export function Mix({ bundle }: { bundle: Bundle }) {
  const { meta, salience, pairs } = bundle
  const idx = salience.index

  const [facet, setFacet] = useState<Facet>('model')
  const [picked, setPicked] = useState<Set<string> | null>(null)
  const [mode, setMode] = useState<Mode>(() => toMode(localStorage.getItem('gsb-mix-mode')))
  useEffect(() => localStorage.setItem('gsb-mix-mode', mode), [mode])
  const v = VOICES[mode]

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
   * The rivalries the facet moves furthest, as the opening selection. Marking the most-named ones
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

  const nameOf = (c: number) =>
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

  /**
   * The rivalries the reader did NOT pick, averaged.
   *
   * Without this row the table is a trap: the objective is the whole profile, so a blend routinely
   * trails the best single subject on a marked rivalry and wins overall by keeping the unmarked
   * ones quiet. Showing only the marked rows makes the summary line look like it contradicts the
   * table it sits above.
   */
  const rest = useMemo(() => {
    const idxs = prof.rows.map((_, r) => r).filter((r) => !markedRows.has(r))
    if (!idxs.length) return null
    const mean = (f: (r: number) => number) => idxs.reduce((sum, r) => sum + f(r), 0) / idxs.length
    return {
      count: idxs.length,
      reached: mean((r) => mix.reached[r]),
      solo: mean((r) => prof.P[r][mix.best.col] ?? 0),
      ideal: mean((r) => target[r]),
    }
  }, [prof, markedRows, mix, target])

  /**
   * When the row-by-row reading could contradict the summary — which is whenever we claim mixing
   * helps at all.
   *
   * Measured on this bundle the blend wins on squared distance (0.59 against 0.71) while being
   * slightly WORSE on mean absolute distance (13.4 points against 13.1). It buys its win by closing
   * one 42-point gap down to 20 and paying for it with several small regressions. That is a correct
   * answer to the objective as posed and an actively misleading one to a reader who assumes
   * "closer" means "closer on average", so the caveat rides along with the claim rather than only
   * with a visibly trailing row.
   */
  const caveat = blendWins || carried.some((row) => row.reached < row.solo - 0.005)

  const tone = facet
  const accent = facet === 'model' ? 'var(--color-model)' : 'var(--color-language)'
  const best = mix.best.col >= 0 ? nameOf(prof.cols[mix.best.col]) : ''
  const columns = v.columns(best)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <p className="text-xs" style={{ color: 'var(--faint)' }}>
          {v.modeHint}
        </p>
        <div className="flex gap-1.5">
          <Chip active={mode === 'plain'} onClick={() => setMode('plain')}>
            plain English
          </Chip>
          <Chip active={mode === 'technical'} onClick={() => setMode('technical')}>
            technical
          </Chip>
        </div>
      </div>

      <Panel
        title={v.beatTitle}
        subtitle={v.beatSubtitle(facet)}
        right={
          <div className="flex gap-1.5">
            <Chip active={facet === 'model'} onClick={() => setFacet('model')} tone="model">
              {v.facetModel}
            </Chip>
            <Chip active={facet === 'language'} onClick={() => setFacet('language')} tone="language">
              {v.facetLanguage}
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
        <Panel title={v.emptyTitle}>
          <p className="text-sm" style={{ color: 'var(--muted)' }}>
            {v.emptyBody(facet)}
          </p>
        </Panel>
      ) : (
        <>
          <Panel
            title={v.blendTitle}
            subtitle={v.blendSubtitle(facet, ranked.length, prof.cols.length)}
            right={<Verdict ok={blendWins}>{v.verdict(blendWins)}</Verdict>}
          >
            <div className="space-y-2.5">
              {ranked.map(({ w, c }) => (
                <div key={c} className="flex items-center gap-3">
                  <span
                    className="w-44 shrink-0 truncate text-right text-xs"
                    style={{ color: 'var(--muted)' }}
                  >
                    {facet === 'model' ? (
                      <ModelTip meta={meta} id={idx.models[prof.cols[c]]}>
                        <Dotted>{nameOf(prof.cols[c])}</Dotted>
                      </ModelTip>
                    ) : (
                      <LanguageTip meta={meta} code={idx.languages[prof.cols[c]]}>
                        <Dotted>{nameOf(prof.cols[c])}</Dotted>
                      </LanguageTip>
                    )}
                  </span>
                  <div
                    className="h-2.5 flex-1 overflow-hidden rounded-full"
                    style={{ background: 'var(--panel-2)' }}
                  >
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
              {v.bestCaption(facet, best, ranked.some((x) => x.c === mix.best.col))}
            </p>

            {/*
              Plain mode reports the decision, not the distance. "16.4 pts" is a root-mean-square
              miss over a 22-row profile, which is exactly the kind of number that looks precise and
              tells a reader nothing they can act on; who to ask, and whether mixing is worth the
              trouble, are the two things they came for. Technical mode keeps all three distances.
            */}
            <div
              className={`mt-6 grid gap-6 border-t pt-5 ${mode === 'plain' ? 'sm:grid-cols-2' : 'sm:grid-cols-3'}`}
              style={{ borderColor: 'var(--line)' }}
            >
              {mode === 'plain' ? (
                <>
                  <Stat
                    label="ask mostly"
                    value={nameOf(prof.cols[ranked[0].c])}
                    hint={`${(ranked[0].w * 100).toFixed(0)} out of every 100 questions`}
                    tone={tone}
                  />
                  <Stat
                    label="worth mixing?"
                    value={blendWins ? 'yes, a little' : 'no'}
                    hint={`compared with only asking ${best}`}
                  />
                </>
              ) : (
                <>
                  <Stat
                    label="miss per rivalry"
                    value={`${blendMiss.toFixed(1)} pts`}
                    hint="the blend"
                    tone={tone}
                  />
                  <Stat label={`best ${facet} alone`} value={`${soloMiss.toFixed(1)} pts`} hint={best} />
                  <Stat
                    label="closed by pooling"
                    value={`${gain.toFixed(1)} pts`}
                    hint={blendWins ? 'worth doing here' : 'below what the run can resolve'}
                  />
                </>
              )}
            </div>

            <p className="mt-4 text-sm" style={{ color: 'var(--muted)' }}>
              {v.summary(facet, best, gain, blendWins, prof.rows.length)}
            </p>
          </Panel>

          <Panel title={v.carriedTitle} subtitle={v.carriedSubtitle(facet)}>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr
                    className="text-left text-[11px] tracking-[0.14em] uppercase"
                    style={{ color: 'var(--faint)' }}
                  >
                    <th className="pb-2 font-medium">{columns[0]}</th>
                    <th className="pb-2 text-right font-medium">{columns[1]}</th>
                    <th className="pb-2 text-right font-medium">{columns[2]}</th>
                    <th className="pb-2 text-right font-medium">{columns[3]}</th>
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
                  {rest && (
                    <tr
                      className="border-t-2"
                      style={{ borderColor: 'var(--line)', color: 'var(--faint)' }}
                    >
                      <td className="py-2 pr-4 text-xs italic">{v.restLabel(rest.count)}</td>
                      <td className="num py-2 text-right text-xs">
                        {(rest.reached * 100).toFixed(0)}%
                      </td>
                      <td className="num py-2 text-right text-xs">{(rest.solo * 100).toFixed(0)}%</td>
                      <td className="num py-2 text-right text-xs">{(rest.ideal * 100).toFixed(0)}%</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {caveat && rest && (
              <p className="mt-4 text-xs leading-relaxed" style={{ color: 'var(--muted)' }}>
                {v.tradeNote(best)}
              </p>
            )}

            {/* The out-of-reach column is the one thing plain mode cannot leave unexplained: without
                it the last column reads as a target somebody failed to hit. */}
            {v.ceilingNote && (
              <p className="mt-4 text-xs leading-relaxed" style={{ color: 'var(--muted)' }}>
                {v.ceilingNote(facet)}
              </p>
            )}

            <p className="mt-5 text-xs leading-relaxed" style={{ color: 'var(--faint)' }}>
              {v.footnote}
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
