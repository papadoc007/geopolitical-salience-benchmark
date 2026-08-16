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
