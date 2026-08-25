/**
 * The mix: the closest a blend of these subjects gets to a profile a reader asks for.
 *
 * A reader marks the rivalries they care about. The ideal is then stated elementwise — as much of
 * each marked rivalry as the strongest subject volunteers, as little of each unmarked one as the
 * weakest does — and this solves for the non-negative blend of subjects that lands nearest to it.
 *
 * Two things it is NOT, both of which the naming has to keep straight:
 *
 * It is not interference. Shares here are non-negative, so a blend is a convex combination: nothing
 * cancels, nothing constructs, there are no fringes. Allowing signed weights would produce
 * cancellation and would also produce a vector that is no longer anybody's salience profile.
 *
 * It is not prediction. `p` is the share of responses in which a subject volunteered a rivalry —
 * a function of what was written before the training cutoff, at one frozen moment in Aug 2026. It
 * lags; it does not lead; and one snapshot cannot carry a time series.
 *
 * What it IS: `q_r(w) = Σ_c w_c · p_{r,c}` is exactly the probability that rivalry r appears in a
 * response, if you drew the subject with probability `w_c` first. That reading is exact, and it is
 * the only claim this section makes.
 */

/**
 * Euclidean projection onto the simplex {w ≥ 0, Σw = 1}.
 *
 * Wang & Carreira-Perpiñán's sort-and-threshold, which is exact rather than iterative — at a dozen
 * subjects the sort costs nothing and an approximate projection would let weights drift negative.
 */
export function projectSimplex(v: number[]): number[] {
  const u = [...v].sort((a, b) => b - a)
  let cumulative = 0
  let theta = 0
  for (let j = 0; j < u.length; j++) {
    cumulative += u[j]
    const candidate = (cumulative - 1) / (j + 1)
    if (u[j] - candidate > 0) theta = candidate
  }
  return v.map((x) => Math.max(x - theta, 0))
}

/** q = P·w, over rows × cols. */
export function blend(P: number[][], w: number[]): number[] {
  return P.map((row) => row.reduce((sum, p, c) => sum + p * w[c], 0))
}

const distance = (a: number[], b: number[]) =>
  Math.sqrt(a.reduce((sum, x, i) => sum + (x - b[i]) ** 2, 0))

export type Mix = {
  weights: number[]
  /** What the blend actually reaches, row by row. */
  reached: number[]
  residual: number
  /** The single best subject on its own, for the comparison that keeps the section honest. */
  best: { col: number; residual: number }
  /**
   * How much closer blending gets than the best subject alone, in the same units as the residual.
   * Frequently ~0, and saying so is the point: a blend that cannot beat one good subject is a
   * finding about the roster, not a failure of the solver.
   */
  gain: number
}

/**
 * Projected gradient descent on ‖P·w − t‖².
 *
 * The objective is quadratic, so unlike a linear one it has interior optima and blending can
 * genuinely beat every single subject. Step size is 1/(2‖P‖_F²): the Frobenius norm bounds the
 * spectral norm, so the step is conservative and convergence is monotone without a line search.
 * Fixed iteration count, no randomness — the same slice always yields the same weights.
 */
export function solveMix(P: number[][], t: number[], iterations = 4000): Mix {
  const cols = P[0]?.length ?? 0
  if (!cols) return { weights: [], reached: [], residual: 0, best: { col: -1, residual: 0 }, gain: 0 }

  const frobenius = P.reduce((sum, row) => sum + row.reduce((s, p) => s + p * p, 0), 0)
  const step = frobenius > 0 ? 1 / (2 * frobenius) : 0

  let w = Array.from({ length: cols }, () => 1 / cols)
  for (let i = 0; i < iterations; i++) {
    const residuals = blend(P, w).map((q, r) => q - t[r])
    const gradient = Array.from({ length: cols }, (_, c) =>
      2 * P.reduce((sum, row, r) => sum + row[c] * residuals[r], 0),
    )
    w = projectSimplex(w.map((x, c) => x - step * gradient[c]))
  }

  let best = { col: 0, residual: Infinity }
  for (let c = 0; c < cols; c++) {
    const alone = distance(P.map((row) => row[c]), t)
    if (alone < best.residual) best = { col: c, residual: alone }
  }

  const reached = blend(P, w)
  const residual = distance(reached, t)
  return { weights: w, reached, residual, best, gain: best.residual - residual }
}

/**
 * The ideal profile, stated elementwise and deliberately out of reach.
 *
 * Marked rivalries get the highest share any subject volunteers; unmarked ones get the lowest. No
 * single subject is simultaneously the loudest on everything a reader wants and the quietest on
 * everything they do not, so the residual is never zero and the reader is never told they got what
 * they asked for.
 */
export function targetProfile(P: number[][], marked: Set<number>): number[] {
  return P.map((row, r) => (marked.has(r) ? Math.max(...row) : Math.min(...row)))
}
