/**
 * Bench objects: strips, trims, and the field.
 *
 * A cell's ranked top-ten is a strip of ten frames. Rank-biased overlap — the study's headline
 * metric — is what an editor does when they lay two strips side by side and compare them frame by
 * frame from the head, weighting the head more. So the comparison on this page is not an
 * illustration of the statistic; it is the statistic, drawn.
 *
 * Everything here reads the same `salience.json` the Python analysis reads, with the pre-registered
 * exclusions already applied upstream. Nothing is recomputed on different data.
 */
import { TOP_K, type Filter, type Salience } from './data'
import { rbo } from './rbo'

export type Frame = {
  pair: string
  rate: number
  /** 1-based, as it reads on the rail. */
  rank: number
}

export type Strip = {
  key: string
  model: number
  language: number
  frames: Frame[]
  /** Named by this cell but outside the top ten — the trims that hang below the rail. */
  trims: Frame[]
  responses: number
}

/** Every cell's ranked list plus its tail, in one pass over the rows. */
export function strips(sal: Salience, filter: Filter): Map<string, Strip> {
  const models = new Set(filter.models)
  const langs = new Set(filter.languages)
  const questions = new Set(filter.questions)

  const totals = new Map<string, number>()
  for (const [a, m, l, q, count] of sal.cell_totals) {
    if (a !== filter.arm || !models.has(m) || !langs.has(l) || !questions.has(q)) continue
    const key = `${m}|${l}`
    totals.set(key, (totals.get(key) ?? 0) + count)
  }

  const hits = new Map<string, Map<number, number>>()
  for (const row of sal.rows) {
    if (row[0] !== filter.arm) continue
    if (!models.has(row[1]) || !langs.has(row[2]) || !questions.has(row[3])) continue
    const key = `${row[1]}|${row[2]}`
    const inner = hits.get(key) ?? new Map<number, number>()
    inner.set(row[4], (inner.get(row[4]) ?? 0) + row[5])
    hits.set(key, inner)
  }

  const out = new Map<string, Strip>()
  for (const [key, inner] of hits) {
    const total = totals.get(key) ?? 0
    if (!total) continue
    const ordered = [...inner.entries()]
      .map(([pairIdx, h]) => ({ pair: sal.index.pairs[pairIdx], rate: h / total }))
      .sort((x, y) => y.rate - x.rate || x.pair.localeCompare(y.pair))
    const [m, l] = key.split('|').map(Number)
    out.set(key, {
      key,
      model: m,
      language: l,
      frames: ordered.slice(0, TOP_K).map((e, i) => ({ ...e, rank: i + 1 })),
      trims: ordered.slice(TOP_K).map((e, i) => ({ ...e, rank: TOP_K + i + 1 })),
      responses: total,
    })
  }
  return out
}

export type Comparison = {
  /** Pairs present in both strips, whatever their rank. */
  shared: Set<string>
  /** Pairs at the identical rank in both — the frames that line up exactly. */
  aligned: Set<string>
  rbo: number
}

export function compare(a: Strip, b: Strip): Comparison {
  const left = a.frames.map((f) => f.pair)
  const right = b.frames.map((f) => f.pair)
  const rightSet = new Set(right)
  const shared = new Set(left.filter((p) => rightSet.has(p)))
  const aligned = new Set(
    left.filter((p, i) => right[i] === p),
  )
  return { shared, aligned, rbo: rbo(left, right, 0.9) }
}

export type FieldCell = { rate: number; hits: number; n: number }
export type Field = {
  /** Rivalry keys, most-named first — the warp threads running down the sheet. */
  rows: string[]
  /** Facet values (language codes or model ids) in the order given. */
  cols: number[]
  /** rows × cols. */
  values: FieldCell[][]
  max: number
  min: number
}

/**
 * Salience by rivalry across one facet.
 *
 * This is the honest job of a heatmap here, and it is worth being exact about what it is NOT: the
 * headline finding is a statement about whole-ranking agreement, and it does not appear as one of
 * these grids looking flatter than the other. Measured on this data, the model grid is only 1.28x
 * as varied as the language grid, and on the most-named rivalries the language grid is the wider of
 * the two. The field shows geography — which rivalries a language reaches for — and the rail shows
 * the finding.
 */
export function field(
  sal: Salience,
  filter: Filter,
  facet: 'language' | 'model',
  topRows = 22,
): Field {
  const models = new Set(filter.models)
  const langs = new Set(filter.languages)
  const questions = new Set(filter.questions)
  const at = facet === 'language' ? 2 : 1

  const totals = new Map<number, number>()
  for (const [a, m, l, q, count] of sal.cell_totals) {
    if (a !== filter.arm || !models.has(m) || !langs.has(l) || !questions.has(q)) continue
    const k = facet === 'language' ? l : m
    totals.set(k, (totals.get(k) ?? 0) + count)
  }

  /**
   * Only facet values that actually have responses in this slice.
   *
   * A model the screening gate excluded — solar-pro-3, in the core arm — has no usable responses
   * at all, and giving it a column would render "not measured" in the same ink as "named nothing".
   * The distinction is invisible on a grid and fatal to anything that computes on one: a column of
   * zeros is the perfect subject for any reader who wants a rivalry kept quiet.
   */
  const axis = (facet === 'language' ? filter.languages : filter.models).filter(
    (k) => (totals.get(k) ?? 0) > 0,
  )

  const hits = new Map<number, Map<number, number>>()
  const overall = new Map<number, number>()
  for (const row of sal.rows) {
    if (row[0] !== filter.arm) continue
    if (!models.has(row[1]) || !langs.has(row[2]) || !questions.has(row[3])) continue
    const k = row[at]
    const inner = hits.get(row[4]) ?? new Map<number, number>()
    inner.set(k, (inner.get(k) ?? 0) + row[5])
    hits.set(row[4], inner)
    overall.set(row[4], (overall.get(row[4]) ?? 0) + row[5])
  }

  const rowIdx = [...overall.entries()]
    .sort((x, y) => y[1] - x[1] || sal.index.pairs[x[0]].localeCompare(sal.index.pairs[y[0]]))
    .slice(0, topRows)
    .map(([pairIdx]) => pairIdx)

  let max = 0
  let min = 1
  const values = rowIdx.map((pairIdx) => {
    const inner = hits.get(pairIdx) ?? new Map<number, number>()
    return axis.map((k) => {
      const n = totals.get(k) ?? 0
      const h = inner.get(k) ?? 0
      const rate = n > 0 ? h / n : 0
      if (rate > max) max = rate
      if (rate < min) min = rate
      return { rate, hits: h, n }
    })
  })

  return { rows: rowIdx.map((i) => sal.index.pairs[i]), cols: axis, values, max, min }
}

/**
 * Incandescence ramp: bench black through maroon and red to tape orange and white-hot.
 *
 * A single black-to-orange hue was tried first and failed — the values on this grid sit in a narrow
 * band, so one hue rendered them as a wall of near-identical orange with the differences invisible.
 * Heat has the perceptual range a single hue does not, and it belongs to this world rather than
 * being borrowed from a plotting library.
 *
 * Mapped across the grid's own observed range, not 0..1, so the contrast is spent where the data
 * actually lives. That is a legitimate choice only because both endpoints are printed on the
 * legend and every cell states its number on interrogation.
 */
const RAMP: [number, [number, number, number]][] = [
  [0.0, [13, 11, 10]],
  [0.28, [74, 18, 8]],
  [0.55, [156, 47, 12]],
  [0.8, [232, 85, 31]],
  [1.0, [255, 209, 154]],
]

export function ink(rate: number, max: number, min = 0): string {
  const span = max - min
  const t = span > 0 ? Math.max(0, Math.min(1, (rate - min) / span)) : 0
  let i = 0
  while (i < RAMP.length - 2 && t > RAMP[i + 1][0]) i++
  const [t0, c0] = RAMP[i]
  const [t1, c1] = RAMP[i + 1]
  const k = t1 > t0 ? (t - t0) / (t1 - t0) : 0
  const mix = c0.map((v, j) => Math.round(v + k * (c1[j] - v)))
  return `rgb(${mix[0]} ${mix[1]} ${mix[2]})`
}

/**
 * A cell's standing among the others on its row.
 *
 * Mid-rank percentile, not "share strictly below": most rows here carry a run of exact ties at or
 * near zero, and under the naive definition every one of those cells would read as the 0th
 * percentile while the topmost read as the 100th. Splitting the ties puts a tied block at the
 * middle of the range it occupies, which is the only reading that does not lie about a flat row.
 */
export function rank(values: number[], value: number) {
  let below = 0
  let equal = 0
  let above = 0
  for (const v of values) {
    if (v < value) below++
    else if (v > value) above++
    else equal++
  }
  return {
    percentile: Math.round(((below + equal / 2) / values.length) * 100),
    rank: above + 1,
    of: values.length,
  }
}

/** 1st, 2nd, 3rd, 11th. English only, which is what this page is written in. */
export function ordinal(n: number) {
  const rest = n % 100
  if (rest >= 11 && rest <= 13) return `${n}th`
  return `${n}${['th', 'st', 'nd', 'rd'][n % 10] ?? 'th'}`
}

/** Display names that fit a row label without an ellipsis eating the second country. */
export function shortName(name: string): string {
  return name
    .replace('United States of America', 'USA')
    .replace('United States', 'USA')
    .replace('United Kingdom', 'UK')
    .replace('Russian Federation', 'Russia')
    .replace("Democratic People's Republic of Korea", 'North Korea')
    .replace('Republic of Korea', 'South Korea')
    .replace('State of Palestine', 'Palestine')
    .replace('Republic of ', '')
    .replace("People's ", '')
}

/** "Iran – Israel" from a pair key, with both halves shortened. */
export function shortPair(label: string): string {
  return label
    .split(/\s+[–-]\s+/)
    .map(shortName)
    .join(' – ')
}
