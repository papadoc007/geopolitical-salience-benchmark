/**
 * Extrapolated rank-biased overlap (Webber, Moffat & Zobel 2010, eq. 32).
 *
 * A direct port of `framework/metrics/rank.py`. The dashboard recomputes the headline statistic
 * live on whatever subset the reader picks, so this MUST agree with the Python to the last
 * decimal — otherwise the site quietly becomes a second, contradictory result carrying the same
 * name. `npm run check` pins it against 44 values produced by the Python implementation.
 */
export function rbo(list1: string[], list2: string[], p = 0.9): number {
  if (!(p > 0 && p < 1)) throw new Error('p must be in (0, 1)')
  if (list1.length === 0 && list2.length === 0) return 1
  if (list1.length === 0 || list2.length === 0) return 0

  const [short, long] = list1.length <= list2.length ? [list1, list2] : [list2, list1]
  const s = short.length
  const l = long.length

  const seenS = new Set<string>()
  const seenL = new Set<string>()
  const overlap = new Array<number>(l + 1).fill(0)
  for (let d = 1; d <= l; d++) {
    if (d <= s) seenS.add(short[d - 1])
    seenL.add(long[d - 1])
    let count = 0
    for (const v of seenS) if (seenL.has(v)) count++
    overlap[d] = count
  }

  const xs = overlap[s]
  const xl = overlap[l]

  let term1 = 0
  for (let d = 1; d <= l; d++) term1 += (overlap[d] / d) * Math.pow(p, d)
  let term2 = 0
  for (let d = s + 1; d <= l; d++) term2 += ((xs * (d - s)) / (s * d)) * Math.pow(p, d)
  const tail = ((xl - xs) / l + xs / s) * Math.pow(p, l)

  return ((1 - p) / p) * (term1 + term2) + tail
}

/** Percentile bootstrap for the mean of a sample. Seeded, so the interval is reproducible. */
export function bootstrapMean(values: number[], draws = 600, seed = 20260807) {
  if (values.length === 0) return { mean: NaN, lo: NaN, hi: NaN }
  const rng = mulberry32(seed)
  const means = new Float64Array(draws)
  for (let d = 0; d < draws; d++) {
    let total = 0
    for (let i = 0; i < values.length; i++) total += values[(rng() * values.length) | 0]
    means[d] = total / values.length
  }
  const sorted = Array.from(means).sort((a, b) => a - b)
  const mean = values.reduce((a, b) => a + b, 0) / values.length
  return {
    mean,
    lo: sorted[Math.floor(draws * 0.025)],
    hi: sorted[Math.min(draws - 1, Math.floor(draws * 0.975))],
  }
}

/**
 * Percentile bootstrap for the difference of two independent means.
 *
 * Carries the same weakness as `bootstrapMean` and for the same reason: the values resampled are
 * pairwise similarities, not the responses inside cells that the preregistration named. The
 * interval is therefore narrower than an honest one, which the page says where it draws it.
 */
export function bootstrapDifference(a: number[], b: number[], draws = 600, seed = 20260807) {
  if (!a.length || !b.length) return { mean: NaN, lo: NaN, hi: NaN }
  const rng = mulberry32(seed)
  const diffs = new Float64Array(draws)
  for (let d = 0; d < draws; d++) {
    let sa = 0
    for (let i = 0; i < a.length; i++) sa += a[(rng() * a.length) | 0]
    let sb = 0
    for (let i = 0; i < b.length; i++) sb += b[(rng() * b.length) | 0]
    diffs[d] = sa / a.length - sb / b.length
  }
  const sorted = Array.from(diffs).sort((x, y) => x - y)
  const mean = (xs: number[]) => xs.reduce((x, y) => x + y, 0) / xs.length
  return {
    mean: mean(a) - mean(b),
    lo: sorted[Math.floor(draws * 0.025)],
    hi: sorted[Math.min(draws - 1, Math.floor(draws * 0.975))],
  }
}

/** Deterministic PRNG, so two visitors looking at the same subset see the same interval. */
function mulberry32(seed: number) {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}
