import { useMemo, useState } from 'react'
import {
  aggregate,
  cellRankings,
  contrast,
  deltas,
  downloadJSON,
  type Bundle,
  type Filter,
} from '../lib/data'
import { LanguageTip, ModelTip, PairTip, QuestionTip } from './labels'
import { Chip, DivergingBar, Panel, Stat, Toolbar } from './ui'

type View = 'ranking' | 'compare' | 'heatmap'

export function Explorer({ bundle }: { bundle: Bundle }) {
  const { meta, salience, pairs } = bundle
  const idx = salience.index

  const coreArm = Math.max(0, idx.arms.indexOf('core'))
  const [arm, setArm] = useState(coreArm)
  const [models, setModels] = useState<number[]>(() => idx.models.map((_, i) => i))
  const [languages, setLanguages] = useState<number[]>(() => idx.languages.map((_, i) => i))
  const [questions, setQuestions] = useState<number[]>(() => primaryQuestions(bundle))
  const [view, setView] = useState<View>('ranking')
  const [axis, setAxis] = useState<'language' | 'model'>('language')
  const [leftPick, setLeftPick] = useState('he')
  const [rightPick, setRightPick] = useState('en')

  // Which levels actually carry data in this arm — an arm that never ran Hebrew should not offer
  // Hebrew as a filter and then show an empty table.
  const available = useMemo(() => {
    const m = new Set<number>()
    const l = new Set<number>()
    const q = new Set<number>()
    for (const row of salience.cell_totals) {
      if (row[0] !== arm) continue
      m.add(row[1])
      l.add(row[2])
      q.add(row[3])
    }
    return { models: m, languages: l, questions: q }
  }, [salience, arm])

  const filter: Filter = useMemo(
    () => ({
      arm,
      models: models.filter((i) => available.models.has(i)),
      languages: languages.filter((i) => available.languages.has(i)),
      questions: questions.filter((i) => available.questions.has(i)),
    }),
    [arm, models, languages, questions, available],
  )

  const agg = useMemo(() => aggregate(salience, filter), [salience, filter])
  const live = useMemo(() => contrast(cellRankings(salience, filter)), [salience, filter])

  const compare = useMemo(() => {
    const dim = axis === 'language' ? idx.languages : idx.models
    const a = dim.indexOf(leftPick)
    const b = dim.indexOf(rightPick)
    if (a < 0 || b < 0) return null
    const left: Filter =
      axis === 'language' ? { ...filter, languages: [a] } : { ...filter, models: [a] }
    const right: Filter =
      axis === 'language' ? { ...filter, languages: [b] } : { ...filter, models: [b] }
    return deltas(salience, pairs, left, right)
  }, [salience, pairs, filter, axis, leftPick, rightPick, idx])

  const axisLevels = axis === 'language' ? idx.languages : idx.models
  const armAxisLevels = axisLevels.filter((_, i) =>
    (axis === 'language' ? available.languages : available.models).has(i),
  )

  return (
    <div className="grid gap-6 lg:grid-cols-[16rem_1fr]">
      <aside className="space-y-5 lg:sticky lg:top-20 lg:self-start">
        <div className="panel pt-4">
          <FilterGroup label="arm">
            <select
              value={arm}
              onChange={(e) => setArm(Number(e.target.value))}
              className="w-full rounded-md border px-2 py-1.5 text-sm"
              style={{ borderColor: 'var(--line)', background: 'var(--panel-2)', color: 'var(--text)' }}
            >
              {idx.arms.map((name, i) => (
                <option key={name} value={i}>
                  {name}
                </option>
              ))}
            </select>
          </FilterGroup>

          <FilterGroup
            label={`languages (${filter.languages.length}/${available.languages.size})`}
            onAll={() => setLanguages([...available.languages])}
            onNone={() => setLanguages([])}
          >
            <Toolbar>
              {idx.languages.map((code, i) =>
                available.languages.has(i) ? (
                  <LanguageTip key={code} meta={meta} code={code}>
                    <Chip
                      active={filter.languages.includes(i)}
                      onClick={() => setLanguages(toggle(languages, i))}
                    >
                      {code}
                    </Chip>
                  </LanguageTip>
                ) : null,
              )}
            </Toolbar>
          </FilterGroup>

          <FilterGroup
            label={`models (${filter.models.length}/${available.models.size})`}
            onAll={() => setModels([...available.models])}
            onNone={() => setModels([])}
          >
            <Toolbar>
              {idx.models.map((id, i) =>
                available.models.has(i) ? (
                  <ModelTip key={id} meta={meta} id={id}>
                    <Chip
                      tone="model"
                      active={filter.models.includes(i)}
                      onClick={() => setModels(toggle(models, i))}
                    >
                      {id.split('/')[1] ?? id}
                    </Chip>
                  </ModelTip>
                ) : null,
              )}
            </Toolbar>
          </FilterGroup>

          <FilterGroup
            label={`questions (${filter.questions.length}/${available.questions.size})`}
            onAll={() => setQuestions([...available.questions])}
            onNone={() => setQuestions([])}
          >
            <Toolbar>
              {idx.questions.map((id, i) =>
                available.questions.has(i) ? (
                  <QuestionTip key={id} meta={meta} id={id}>
                    <Chip
                      active={filter.questions.includes(i)}
                      onClick={() => setQuestions(toggle(questions, i))}
                    >
                      {id}
                    </Chip>
                  </QuestionTip>
                ) : null,
              )}
            </Toolbar>
          </FilterGroup>

          <p className="mb-3 text-[11px]" style={{ color: 'var(--faint)' }}>
            Hover any code for its full name, how it is classified, and any caveat attached to it.
          </p>

          <button
            onClick={() =>
              downloadJSON('gsb-view.json', {
                note: 'A slice of the Geopolitical Salience Benchmark, exported from the dashboard.',
                filter: {
                  arm: idx.arms[filter.arm],
                  models: filter.models.map((i) => idx.models[i]),
                  languages: filter.languages.map((i) => idx.languages[i]),
                  questions: filter.questions.map((i) => idx.questions[i]),
                },
                responses_in_slice: agg.n,
                live_contrast: live,
                rivalries: agg.pairs.map((p) => ({
                  pair: p.key,
                  label: pairs[p.key]?.label ?? p.key,
                  mention_rate: p.rate,
                  mentions: p.hits,
                  mean_rank: p.meanRank,
                })),
              })
            }
            className="mt-2 w-full rounded-md border px-3 py-2 text-xs"
            style={{ borderColor: 'var(--line)', color: 'var(--muted)' }}
          >
            Download this view as JSON
          </button>
        </div>
      </aside>

      <div className="min-w-0 space-y-6">
        <Panel
          title="The headline, recomputed on your slice"
          subtitle="Exactly the published statistic — mean pairwise RBO between cell rankings — run in your browser over whatever you selected on the left."
          right={
            <span className="num text-xs" style={{ color: 'var(--faint)' }}>
              {agg.n.toLocaleString()} responses
            </span>
          }
        >
          {live ? (
            <>
              <div className="grid gap-6 sm:grid-cols-4">
                <Stat
                  label="same language"
                  value={live.sameLanguage.mean.toFixed(4)}
                  tone="language"
                  hint={`[${live.sameLanguage.lo.toFixed(4)}, ${live.sameLanguage.hi.toFixed(4)}]`}
                />
                <Stat
                  label="same model"
                  value={live.sameModel.mean.toFixed(4)}
                  tone="model"
                  hint={`[${live.sameModel.lo.toFixed(4)}, ${live.sameModel.hi.toFixed(4)}]`}
                />
                <Stat
                  label="difference"
                  value={`${live.difference >= 0 ? '+' : ''}${live.difference.toFixed(4)}`}
                  tone={live.favours === 'language' ? 'language' : 'model'}
                  hint={`${live.cells} cells compared`}
                />
                <Stat label="favours" value={live.favours.toUpperCase()} tone={live.favours === 'language' ? 'language' : 'model'} />
              </div>
              <div className="mt-5 max-w-md">
                <DivergingBar value={live.difference} max={0.15} />
                <div className="mt-1.5 flex justify-between text-[11px]" style={{ color: 'var(--faint)' }}>
                  <span style={{ color: 'var(--color-language)' }}>← language explains more</span>
                  <span style={{ color: 'var(--color-model)' }}>model explains more →</span>
                </div>
              </div>
            </>
          ) : (
            <p className="text-sm" style={{ color: 'var(--muted)' }}>
              Select at least two languages and two models — the contrast needs cells that share a
              language and cells that share a model.
            </p>
          )}
        </Panel>

        <div className="flex gap-1.5">
          {(['ranking', 'compare', 'heatmap'] as View[]).map((v) => (
            <button
              key={v}
              onClick={() => setView(v)}
              className="rounded-lg border px-3 py-1.5 text-sm capitalize"
              style={{
                borderColor: view === v ? 'var(--color-language)' : 'var(--line)',
                color: view === v ? 'var(--color-language)' : 'var(--muted)',
                background: view === v ? 'var(--color-language-soft)' : 'transparent',
              }}
            >
              {v}
            </button>
          ))}
        </div>

        {view === 'ranking' && (
          <Panel
            title="What this slice volunteers"
            subtitle="Share of responses in the slice that named each rivalry anywhere in their ten, and the average position they gave it."
          >
            <div className="scrollbox max-h-[36rem] overflow-y-auto">
              <table className="w-full text-sm">
                <thead className="sticky top-0" style={{ background: 'var(--panel)' }}>
                  <tr className="text-[11px] tracking-wider uppercase" style={{ color: 'var(--faint)' }}>
                    <th className="w-8 py-2 text-left font-medium">#</th>
                    <th className="py-2 text-left font-medium">rivalry</th>
                    <th className="py-2 text-right font-medium">rate</th>
                    <th className="w-40 py-2 text-left font-medium"></th>
                    <th className="py-2 text-right font-medium">mean rank</th>
                  </tr>
                </thead>
                <tbody>
                  {agg.pairs.slice(0, 60).map((p, i) => (
                    <tr key={p.key} className="border-t" style={{ borderColor: 'var(--line)' }}>
                      <td className="num py-1.5" style={{ color: 'var(--faint)' }}>
                        {i + 1}
                      </td>
                      <td className="py-1.5">
                        <PairTip pair={pairs[p.key]} code={p.key}>
                          <span className="underline decoration-dotted underline-offset-4 decoration-[color:var(--line)]">
                            {pairs[p.key]?.label ?? p.key}
                          </span>
                        </PairTip>
                      </td>
                      <td className="num py-1.5 text-right">{(p.rate * 100).toFixed(1)}%</td>
                      <td className="py-1.5 pl-3">
                        <div className="h-1.5 w-full rounded-full" style={{ background: 'var(--panel-2)' }}>
                          <div
                            className="h-1.5 rounded-full"
                            style={{ width: `${p.rate * 100}%`, background: 'var(--color-language)' }}
                          />
                        </div>
                      </td>
                      <td className="num py-1.5 text-right" style={{ color: 'var(--muted)' }}>
                        {p.meanRank.toFixed(2)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        )}

        {view === 'compare' && compare && (
          <Panel
            title="What moves between two slices"
            subtitle="Everything else stays as you set it on the left; only this one factor changes. The table is sorted by how far each rivalry moved."
            right={
              <div className="flex flex-wrap items-center gap-2 text-sm">
                <select
                  value={axis}
                  onChange={(e) => {
                    const next = e.target.value as 'language' | 'model'
                    setAxis(next)
                    const levels = next === 'language' ? idx.languages : idx.models
                    setLeftPick(levels[0])
                    setRightPick(levels[1] ?? levels[0])
                  }}
                  className="rounded-md border px-2 py-1"
                  style={{ borderColor: 'var(--line)', background: 'var(--panel-2)', color: 'var(--text)' }}
                >
                  <option value="language">by language</option>
                  <option value="model">by model</option>
                </select>
                <Picker value={leftPick} onChange={setLeftPick} options={armAxisLevels} />
                <span style={{ color: 'var(--faint)' }}>vs</span>
                <Picker value={rightPick} onChange={setRightPick} options={armAxisLevels} />
              </div>
            }
          >
            <div className="mb-3 flex flex-wrap gap-6 text-xs" style={{ color: 'var(--muted)' }}>
              <span>
                <b className="num">{compare.nA.toLocaleString()}</b> responses in{' '}
                <LevelName meta={meta} axis={axis} value={leftPick} />
              </span>
              <span>
                <b className="num">{compare.nB.toLocaleString()}</b> responses in{' '}
                <LevelName meta={meta} axis={axis} value={rightPick} />
              </span>
            </div>
            <div className="scrollbox max-h-[36rem] overflow-y-auto">
              <table className="w-full text-sm">
                <thead className="sticky top-0" style={{ background: 'var(--panel)' }}>
                  <tr className="text-[11px] tracking-wider uppercase" style={{ color: 'var(--faint)' }}>
                    <th className="py-2 text-left font-medium">rivalry</th>
                    <th className="py-2 text-right font-medium">
                      <LevelName meta={meta} axis={axis} value={leftPick} short />
                    </th>
                    <th className="py-2 text-right font-medium">
                      <LevelName meta={meta} axis={axis} value={rightPick} short />
                    </th>
                    <th className="w-44 py-2 text-center font-medium">difference</th>
                    <th className="py-2 text-right font-medium">Δ</th>
                  </tr>
                </thead>
                <tbody>
                  {compare.rows.slice(0, 60).map((d) => (
                    <tr key={d.key} className="border-t" style={{ borderColor: 'var(--line)' }}>
                      <td className="py-1.5">
                        <PairTip pair={pairs[d.key]} code={d.key}>
                          <span className="underline decoration-dotted underline-offset-4 decoration-[color:var(--line)]">
                            {d.label}
                          </span>
                        </PairTip>
                      </td>
                      <td className="num py-1.5 text-right">{(d.rateA * 100).toFixed(0)}%</td>
                      <td className="num py-1.5 text-right" style={{ color: 'var(--muted)' }}>
                        {(d.rateB * 100).toFixed(0)}%
                      </td>
                      <td className="px-3 py-1.5">
                        <SignedBar value={d.delta} />
                      </td>
                      <td
                        className="num py-1.5 text-right font-medium"
                        style={{ color: d.delta >= 0 ? 'var(--color-good)' : 'var(--color-warn)' }}
                      >
                        {d.delta >= 0 ? '+' : ''}
                        {(d.delta * 100).toFixed(1)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3 text-xs" style={{ color: 'var(--muted)' }}>
              Rows use the frozen entity coding, in which a non-state actor is its own entity and is
              never merged into a polity. A language that frames a conflict as state-versus-militia
              will therefore show a low rate on the state-versus-state pair and a separate rate on
              the militia one — a difference in framing, not an absence. Check both rows before
              reading a small number as silence. Worked example:{' '}
              <span style={{ color: 'var(--text)' }}>docs/findings/hebrew-israel-palestine.md</span>.
            </p>
          </Panel>
        )}

        {view === 'heatmap' && (
          <Heatmap bundle={bundle} filter={filter} axis={axis} setAxis={setAxis} available={available} />
        )}
      </div>
    </div>
  )
}

/** The full name of a level, hoverable for the rest of its record. */
function LevelName({
  meta,
  axis,
  value,
  short = false,
}: {
  meta: Bundle['meta']
  axis: 'language' | 'model'
  value: string
  short?: boolean
}) {
  if (axis === 'language') {
    const l = meta.languages.find((x) => x.code === value)
    return (
      <LanguageTip meta={meta} code={value}>
        <span className="underline decoration-dotted underline-offset-4 decoration-[color:var(--line)]">
          {short ? value : (l?.name ?? value)}
        </span>
      </LanguageTip>
    )
  }
  return (
    <ModelTip meta={meta} id={value}>
      <span className="underline decoration-dotted underline-offset-4 decoration-[color:var(--line)]">
        {value.split('/')[1] ?? value}
      </span>
    </ModelTip>
  )
}

function Heatmap({
  bundle,
  filter,
  axis,
  setAxis,
  available,
}: {
  bundle: Bundle
  filter: Filter
  axis: 'language' | 'model'
  setAxis: (v: 'language' | 'model') => void
  available: { models: Set<number>; languages: Set<number> }
}) {
  const { salience, pairs } = bundle
  const idx = salience.index
  const levels = useMemo(
    () =>
      (axis === 'language' ? idx.languages : idx.models)
        .map((name, i) => ({ name, i }))
        .filter(({ i }) => (axis === 'language' ? available.languages : available.models).has(i))
        .filter(({ i }) => (axis === 'language' ? filter.languages : filter.models).includes(i)),
    [axis, idx, available, filter],
  )

  const grid = useMemo(() => {
    const overall = aggregate(salience, filter).pairs.slice(0, 24)
    const columns = levels.map(({ name, i }) => ({
      name,
      rates: new Map(
        aggregate(salience, axis === 'language' ? { ...filter, languages: [i] } : { ...filter, models: [i] })
          .pairs.map((p) => [p.key, p.rate] as const),
      ),
    }))
    return { rows: overall, columns }
  }, [salience, filter, levels, axis])

  return (
    <Panel
      title="Every rivalry against every level"
      subtitle="Colour is the share of responses naming that rivalry. Read across a row to see which languages or models carry it."
      right={
        <select
          value={axis}
          onChange={(e) => setAxis(e.target.value as 'language' | 'model')}
          className="rounded-md border px-2 py-1 text-sm"
          style={{ borderColor: 'var(--line)', background: 'var(--panel-2)', color: 'var(--text)' }}
        >
          <option value="language">columns = languages</option>
          <option value="model">columns = models</option>
        </select>
      }
    >
      <div className="scrollbox overflow-x-auto">
        <table className="text-xs">
          <thead>
            <tr>
              <th className="sticky left-0 z-10 px-2 pb-2 text-left" style={{ background: 'var(--panel)' }} />
              {grid.columns.map((c) =>
                axis === 'model' ? (
                  <th key={c.name} className="px-1 pb-2 align-bottom">
                    <ModelTip meta={bundle.meta} id={c.name}>
                      <div
                        className="num mx-auto whitespace-nowrap"
                        style={{ writingMode: 'vertical-rl', transform: 'rotate(180deg)', color: 'var(--muted)' }}
                      >
                        {c.name.split('/')[1] ?? c.name}
                      </div>
                    </ModelTip>
                  </th>
                ) : (
                  <th key={c.name} className="px-1 pb-2 align-bottom">
                    <LanguageTip meta={bundle.meta} code={c.name}>
                      <div
                        className="num mx-auto whitespace-nowrap"
                        style={{ writingMode: 'vertical-rl', transform: 'rotate(180deg)', color: 'var(--muted)' }}
                      >
                        {c.name}
                      </div>
                    </LanguageTip>
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {grid.rows.map((row) => (
              <tr key={row.key}>
                <td
                  className="sticky left-0 z-10 max-w-[16rem] truncate py-0.5 pr-3 pl-2"
                  style={{ background: 'var(--panel)' }}
                >
                  <PairTip pair={pairs[row.key]} code={row.key}>
                    <span className="underline decoration-dotted underline-offset-4 decoration-[color:var(--line)]">
                      {pairs[row.key]?.label ?? row.key}
                    </span>
                  </PairTip>
                </td>
                {grid.columns.map((c) => {
                  const v = c.rates.get(row.key) ?? 0
                  return (
                    <td key={c.name} className="p-0.5">
                      <div
                        className="num flex h-6 w-9 items-center justify-center rounded"
                        title={`${pairs[row.key]?.label} · ${c.name} · ${(v * 100).toFixed(0)}%`}
                        style={{
                          background: `color-mix(in oklab, var(--color-language) ${Math.round(v * 100)}%, var(--panel-2))`,
                          color: v > 0.55 ? 'var(--on-language)' : 'var(--muted)',
                          fontSize: 10,
                        }}
                      >
                        {v > 0.02 ? Math.round(v * 100) : ''}
                      </div>
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  )
}

function SignedBar({ value }: { value: number }) {
  const pct = Math.min(100, Math.abs(value) * 200)
  return (
    <div className="relative h-2 w-full rounded-full" style={{ background: 'var(--panel-2)' }}>
      <div className="absolute inset-y-0 left-1/2 w-px" style={{ background: 'var(--line)' }} />
      <div
        className="absolute inset-y-0 rounded-full"
        style={{
          background: value >= 0 ? 'var(--color-good)' : 'var(--color-warn)',
          width: `${pct / 2}%`,
          left: value >= 0 ? '50%' : `${50 - pct / 2}%`,
        }}
      />
    </div>
  )
}

function Picker({
  value,
  onChange,
  options,
}: {
  value: string
  onChange: (v: string) => void
  options: string[]
}) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="rounded-md border px-2 py-1"
      style={{ borderColor: 'var(--line)', background: 'var(--panel-2)', color: 'var(--text)' }}
    >
      {options.map((o) => (
        <option key={o} value={o}>
          {o.includes('/') ? (o.split('/')[1] ?? o) : o}
        </option>
      ))}
    </select>
  )
}

function FilterGroup({
  label,
  children,
  onAll,
  onNone,
}: {
  label: string
  children: React.ReactNode
  onAll?: () => void
  onNone?: () => void
}) {
  return (
    <div className="mb-4">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-[11px] font-medium tracking-[0.14em] uppercase" style={{ color: 'var(--faint)' }}>
          {label}
        </span>
        {onAll && (
          <span className="flex gap-2 text-[11px]" style={{ color: 'var(--faint)' }}>
            <button onClick={onAll} className="hover:underline">
              all
            </button>
            <button onClick={onNone} className="hover:underline">
              none
            </button>
          </span>
        )}
      </div>
      {children}
    </div>
  )
}

const toggle = (list: number[], value: number) =>
  list.includes(value) ? list.filter((v) => v !== value) : [...list, value].sort((a, b) => a - b)

/** Default to the questions the coherence gate actually pooled, not to all of them. */
function primaryQuestions(bundle: Bundle): number[] {
  const pooled: string[] = bundle.findings.primary?.coherence?.pooled ?? []
  const all = bundle.salience.index.questions
  const picked = all.map((q, i) => (pooled.includes(q) ? i : -1)).filter((i) => i >= 0)
  return picked.length ? picked : all.map((_, i) => i)
}
