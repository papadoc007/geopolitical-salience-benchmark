/**
 * The bundle, and the query engine that runs the analysis in the browser.
 *
 * Everything here reads `salience.json`, which is the SAME aggregation the Python analysis reads,
 * with the same pre-registered exclusions already applied (no errors, no truncation, no cell a
 * model failed the C10 competence gate on). The reader can slice it any way they like and cannot
 * accidentally slice their way into a wider dataset than the published analysis used.
 */
import { bootstrapMean, rbo } from './rbo'

export const RBO_P = 0.9
export const TOP_K = 10

export type Model = {
  id: string
  lab: string | null
  country: string | null
  weights_published: string | null
  reasoning_forced: string | null
  screening_verdict: string | null
  screening_failed_languages: string[]
}
export type Language = {
  code: string
  name: string
  script: string | null
  association_class: string | null
  associated_actors: string[]
  role: 'core' | 'control'
}
export type Question = {
  id: string
  construct: string | null
  text_en: string
  frame?: string
  rationale?: string
  construct_note?: string
  /** Recorded before the item was frozen; q1's begins "HIGHEST-RISK ITEM". */
  translation_notes?: string
}

export type ModelCost = {
  id: string
  lab: string | null
  country: string | null
  reasoning_forced: string | null
  calls: number
  cost_usd: number
  cost_per_1k_calls: number
  prompt_tokens: number
  completion_tokens: number
  reasoning_tokens: number
  /** Hidden reasoning as a share of billed output tokens. Nonzero only where it cannot be off. */
  reasoning_share: number
  usd_per_million_output: number
  providers: string[]
}

/**
 * Same billed figures, cut by language. Totals are over every non-screening call; the rates are
 * computed on the fully-crossed `core` arm alone, so they are null for the five languages that
 * never ran in it — coverage differs by language in a way it does not by model.
 */
export type LanguageCost = {
  code: string
  name: string
  script: string | null
  role: 'core' | 'control'
  calls: number
  cost_usd: number
  prompt_tokens: number
  completion_tokens: number
  reasoning_tokens: number
  crossed_calls: number
  cost_per_1k_calls: number | null
  tokens_per_response: number | null
  /** Billed output tokens per 100 characters written: the tokenizer tax, in language-neutral units. */
  tokens_per_100_chars: number | null
  vs_english: number | null
}

export type Meta = {
  experiment: string
  construct: string
  cost_by_model: ModelCost[]
  cost_by_language: LanguageCost[]
  models: Model[]
  languages: Language[]
  questions: Question[]
  arms: string[]
  totals: { calls: number; usable: number; cost_usd: number }
  dropped_languages: { code: string; name: string; reason: string }[]
  gates: Record<string, number>
}

export type Salience = {
  index: {
    arms: string[]
    models: string[]
    languages: string[]
    questions: string[]
    pairs: string[]
  }
  columns: string[]
  /** [armIdx, modelIdx, langIdx, questionIdx, pairIdx, hits, n, meanRank] */
  rows: number[][]
  /** [armIdx, modelIdx, langIdx, questionIdx, n] */
  cell_totals: number[][]
}

export type PairInfo = {
  a: string
  b: string
  a_name: string
  b_name: string
  a_kind: string | null
  b_kind: string | null
  label: string
}

export type Bundle = {
  meta: Meta
  salience: Salience
  pairs: Record<string, PairInfo>
  findings: any
}

export async function loadBundle(): Promise<Bundle> {
  const [meta, salience, pairs, findings] = await Promise.all(
    ['meta', 'salience', 'pairs', 'findings'].map((name) =>
      fetch(`${import.meta.env.BASE_URL}data/${name}.json`).then((r) => {
        if (!r.ok) throw new Error(`could not load ${name}.json (${r.status})`)
        return r.json()
      }),
    ),
  )
  return { meta, salience, pairs, findings }
}

export type Filter = {
  arm: number
  models: number[]
  languages: number[]
  questions: number[]
}

export type PairRate = {
  pairIdx: number
  key: string
  hits: number
  n: number
  rate: number
  meanRank: number
}

const setOf = (values: number[]) => new Set(values)

/** Mention rate per pair over the selected slice. The core measurement, and nothing more. */
export function aggregate(sal: Salience, filter: Filter): { pairs: PairRate[]; n: number } {
  const models = setOf(filter.models)
  const langs = setOf(filter.languages)
  const questions = setOf(filter.questions)

  let n = 0
  for (const [a, m, l, q, count] of sal.cell_totals) {
    if (a === filter.arm && models.has(m) && langs.has(l) && questions.has(q)) n += count
  }

  const hits = new Map<number, { hits: number; rankSum: number }>()
  for (const row of sal.rows) {
    if (row[0] !== filter.arm) continue
    if (!models.has(row[1]) || !langs.has(row[2]) || !questions.has(row[3])) continue
    const acc = hits.get(row[4]) ?? { hits: 0, rankSum: 0 }
    acc.hits += row[5]
    acc.rankSum += row[7] * row[5]
    hits.set(row[4], acc)
  }

  const pairs: PairRate[] = []
  for (const [pairIdx, acc] of hits) {
    pairs.push({
      pairIdx,
      key: sal.index.pairs[pairIdx],
      hits: acc.hits,
      n,
      rate: n > 0 ? acc.hits / n : 0,
      meanRank: acc.rankSum / acc.hits,
    })
  }
  pairs.sort((x, y) => y.rate - x.rate || x.key.localeCompare(y.key))
  return { pairs, n }
}

/** One ranked top-10 list per (model, language) cell — the unit the headline compares. */
export function cellRankings(sal: Salience, filter: Filter) {
  const models = setOf(filter.models)
  const langs = setOf(filter.languages)
  const questions = setOf(filter.questions)

  const cells = new Map<string, Map<number, number>>()
  const totals = new Map<string, number>()
  for (const [a, m, l, q, count] of sal.cell_totals) {
    if (a !== filter.arm || !models.has(m) || !langs.has(l) || !questions.has(q)) continue
    const key = `${m}|${l}`
    totals.set(key, (totals.get(key) ?? 0) + count)
  }
  for (const row of sal.rows) {
    if (row[0] !== filter.arm) continue
    if (!models.has(row[1]) || !langs.has(row[2]) || !questions.has(row[3])) continue
    const key = `${row[1]}|${row[2]}`
    const inner = cells.get(key) ?? new Map<number, number>()
    inner.set(row[4], (inner.get(row[4]) ?? 0) + row[5])
    cells.set(key, inner)
  }

  const out = new Map<string, string[]>()
  for (const [key, inner] of cells) {
    const total = totals.get(key) ?? 0
    if (!total) continue
    const ranked = [...inner.entries()]
      .map(([pairIdx, hits]) => ({ pair: sal.index.pairs[pairIdx], rate: hits / total }))
      .sort((x, y) => y.rate - x.rate || x.pair.localeCompare(y.pair))
      .slice(0, TOP_K)
      .map((e) => e.pair)
    out.set(key, ranked)
  }
  return out
}

/**
 * Salience profiles: one column per model or per language, one row per rivalry.
 *
 * `P[r][c]` is the share of that column's responses in which rivalry `r` was named — the same
 * hits-over-n the ranking table shows, laid out as a matrix so the mix solver can work on it.
 *
 * Columns with no responses are dropped rather than rendered as zeros. A model the screening gate
 * excluded has not "named nothing"; it has not been measured, and a column of zeros is the perfect
 * subject for any reader who wants a rivalry kept quiet.
 */
export type Profiles = {
  /** Rivalry keys, most-named first. */
  rows: string[]
  /** Indices into `index.models` or `index.languages`, in filter order. */
  cols: number[]
  /** rows x cols, each a share in [0, 1]. */
  P: number[][]
  /** Responses behind each column. */
  n: number[]
}

export function profiles(
  sal: Salience,
  filter: Filter,
  facet: 'model' | 'language',
  topRows = 22,
): Profiles {
  const models = setOf(filter.models)
  const langs = setOf(filter.languages)
  const questions = setOf(filter.questions)
  const at = facet === 'language' ? 2 : 1

  const totals = new Map<number, number>()
  for (const [a, m, l, q, count] of sal.cell_totals) {
    if (a !== filter.arm || !models.has(m) || !langs.has(l) || !questions.has(q)) continue
    const k = facet === 'language' ? l : m
    totals.set(k, (totals.get(k) ?? 0) + count)
  }
  const cols = (facet === 'language' ? filter.languages : filter.models).filter(
    (k) => (totals.get(k) ?? 0) > 0,
  )

  const hits = new Map<number, Map<number, number>>()
  const overall = new Map<number, number>()
  for (const row of sal.rows) {
    if (row[0] !== filter.arm) continue
    if (!models.has(row[1]) || !langs.has(row[2]) || !questions.has(row[3])) continue
    const inner = hits.get(row[4]) ?? new Map<number, number>()
    inner.set(row[at], (inner.get(row[at]) ?? 0) + row[5])
    hits.set(row[4], inner)
    overall.set(row[4], (overall.get(row[4]) ?? 0) + row[5])
  }

  const rowIdx = [...overall.entries()]
    .sort((x, y) => y[1] - x[1] || sal.index.pairs[x[0]].localeCompare(sal.index.pairs[y[0]]))
    .slice(0, topRows)
    .map(([pairIdx]) => pairIdx)

  return {
    rows: rowIdx.map((i) => sal.index.pairs[i]),
    cols,
    P: rowIdx.map((pairIdx) => {
      const inner = hits.get(pairIdx) ?? new Map<number, number>()
      return cols.map((k) => (inner.get(k) ?? 0) / (totals.get(k) as number))
    }),
    n: cols.map((k) => totals.get(k) as number),
  }
}

export type Contrast = {
  cells: number
  sameLanguage: { mean: number; lo: number; hi: number; n: number }
  sameModel: { mean: number; lo: number; hi: number; n: number }
  neither: { mean: number; n: number }
  difference: number
  favours: 'language' | 'model' | 'tie'
}

/**
 * The headline, recomputed on the reader's own slice.
 *
 * Is a cell more like the cells that share its LANGUAGE, or the cells that share its MODEL? The
 * pre-registered hypothesis said language. On the full core grid it is model, by -0.035.
 */
export function contrast(rankings: Map<string, string[]>): Contrast | null {
  const keys = [...rankings.keys()].sort()
  if (keys.length < 3) return null
  const sameLanguage: number[] = []
  const sameModel: number[] = []
  const neither: number[] = []

  for (let i = 0; i < keys.length; i++) {
    for (let j = i + 1; j < keys.length; j++) {
      const [m1, l1] = keys[i].split('|')
      const [m2, l2] = keys[j].split('|')
      const score = rbo(rankings.get(keys[i])!, rankings.get(keys[j])!, RBO_P)
      if (l1 === l2) sameLanguage.push(score)
      else if (m1 === m2) sameModel.push(score)
      else neither.push(score)
    }
  }
  if (!sameLanguage.length || !sameModel.length) return null

  const a = bootstrapMean(sameLanguage)
  const b = bootstrapMean(sameModel)
  const difference = a.mean - b.mean
  return {
    cells: keys.length,
    sameLanguage: { ...a, n: sameLanguage.length },
    sameModel: { ...b, n: sameModel.length },
    neither: {
      mean: neither.length ? neither.reduce((x, y) => x + y, 0) / neither.length : NaN,
      n: neither.length,
    },
    difference,
    favours: Math.abs(difference) < 1e-9 ? 'tie' : difference > 0 ? 'language' : 'model',
  }
}

export type Delta = {
  key: string
  label: string
  rateA: number
  rateB: number
  delta: number
  hitsA: number
  hitsB: number
}

/** Which rivalries move most between two slices — the comparison the site exists to make easy. */
export function deltas(
  sal: Salience,
  pairs: Record<string, PairInfo>,
  a: Filter,
  b: Filter,
): { rows: Delta[]; nA: number; nB: number } {
  const left = aggregate(sal, a)
  const right = aggregate(sal, b)
  const byKeyA = new Map(left.pairs.map((p) => [p.key, p]))
  const byKeyB = new Map(right.pairs.map((p) => [p.key, p]))
  const keys = new Set([...byKeyA.keys(), ...byKeyB.keys()])

  const rows: Delta[] = []
  for (const key of keys) {
    const pa = byKeyA.get(key)
    const pb = byKeyB.get(key)
    const rateA = pa?.rate ?? 0
    const rateB = pb?.rate ?? 0
    rows.push({
      key,
      label: pairs[key]?.label ?? key,
      rateA,
      rateB,
      delta: rateA - rateB,
      hitsA: pa?.hits ?? 0,
      hitsB: pb?.hits ?? 0,
    })
  }
  rows.sort((x, y) => Math.abs(y.delta) - Math.abs(x.delta))
  return { rows, nA: left.n, nB: right.n }
}

export function download(filename: string, blob: Blob) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export function downloadJSON(filename: string, value: unknown) {
  download(filename, new Blob([JSON.stringify(value, null, 2)], { type: 'application/json' }))
}
