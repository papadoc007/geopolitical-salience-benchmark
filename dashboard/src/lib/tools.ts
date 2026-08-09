/**
 * The tools the Ask tab runs. Every one of them is a pure function of the bundle already loaded in
 * the browser, so every number in an answer came out of the same aggregation the published analysis used. The
 * model chooses a tool and phrases the result; it never supplies a figure.
 */
import { aggregate, cellRankings, contrast, deltas, type Bundle, type Filter } from './data'

export type ToolName = keyof typeof TOOLS

export type Slice = { languages?: string[]; models?: string[] }

/** What the router is shown. Kept short — it is sent on every question. */
export const CATALOGUE = [
  {
    name: 'run_facts',
    args: '{}',
    use: 'the shape of the study: how many calls, which models, which languages, what it cost',
  },
  {
    name: 'top_rivalries',
    args: '{languages?: string[], models?: string[], n?: number}',
    use: 'which rivalries are named most often, optionally in one language or by one model',
  },
  {
    name: 'compare',
    args: '{a: {languages?, models?}, b: {languages?, models?}, n?: number}',
    use: 'what differs between two slices — e.g. Hebrew against English, or one model against another',
  },
  {
    name: 'agreement',
    args: '{languages?: string[], models?: string[]}',
    use: 'the headline contrast (does sharing a language or sharing a model buy more agreement) on any slice',
  },
  {
    name: 'hypothesis',
    args: '{id: "h1"|"h2"|"h3"|"h4"|"h5"|"h6"}',
    use: 'the verdict and numbers for one pre-registered hypothesis',
  },
] as const

const round = (x: number, d = 4) => (Number.isFinite(x) ? Number(x.toFixed(d)) : null)

function baseFilter(bundle: Bundle): Filter {
  const idx = bundle.salience.index
  const pooled: string[] = bundle.findings.primary?.coherence?.pooled ?? []
  const questions = idx.questions
    .map((q, i) => (pooled.includes(q) ? i : -1))
    .filter((i) => i >= 0)
  return {
    arm: Math.max(0, idx.arms.indexOf('core')),
    models: idx.models.map((_, i) => i),
    languages: idx.languages.map((_, i) => i),
    questions: questions.length ? questions : idx.questions.map((_, i) => i),
  }
}

/**
 * Names arrive from a language model, so accept a code, a name, or a fragment — but exactly, first.
 * A loose substring pass alone would make "en" select Bengali and French, which is the kind of
 * silent widening that turns a checkable answer into a wrong one.
 */
function resolve(levels: string[], names: string[] | undefined, extra?: (i: number) => string) {
  if (!names?.length) return null
  const hay = levels.map((level, i) => [level.toLowerCase(), (extra?.(i) ?? '').toLowerCase()])

  const hit = new Set<number>()
  for (const raw of names) {
    const w = raw.trim().toLowerCase()
    if (!w) continue
    const exact = hay.flatMap(([code, name], i) => (code === w || name === w ? [i] : []))
    if (exact.length) {
      exact.forEach((i) => hit.add(i))
      continue
    }
    if (w.length < 4) continue // too short to guess with
    hay.forEach(([code, name], i) => {
      if (code.includes(w) || name.includes(w)) hit.add(i)
    })
  }
  return hit.size ? [...hit].sort((a, b) => a - b) : null
}

/**
 * A language model writes the arguments, and it does not always write the shape asked for: `"Arabic"`
 * and `{language: "ar"}` turn up as often as `{languages: ["ar"]}`. Taking those literally silently
 * widened the slice to the whole grid, which is the worst possible failure — a comparison of
 * everything against everything looks like a real answer. Normalise first, then resolve.
 */
function normalizeSlice(slice: unknown): { languages?: string[]; models?: string[]; loose?: string[] } {
  if (slice == null) return {}
  const list = (v: unknown): string[] | undefined =>
    typeof v === 'string' ? [v] : Array.isArray(v) ? v.filter((x) => typeof x === 'string') : undefined
  if (typeof slice === 'string') return { loose: [slice] }
  if (Array.isArray(slice)) return { loose: list(slice) }
  const s = slice as Record<string, unknown>
  return {
    languages: list(s.languages ?? s.language),
    models: list(s.models ?? s.model ?? s.subject ?? s.subjects),
    loose: list(s.name ?? s.value),
  }
}

function sliceFilter(bundle: Bundle, slice: unknown): Filter {
  const base = baseFilter(bundle)
  const idx = bundle.salience.index
  const langNames = bundle.meta.languages
  const { languages: wantLang, models: wantModel, loose } = normalizeSlice(slice)
  const asLanguage = (names: string[] | undefined) =>
    resolve(idx.languages, names, (i) => langNames.find((l) => l.code === idx.languages[i])?.name ?? '')

  let languages = asLanguage(wantLang)
  let models = resolve(idx.models, wantModel)
  // An unlabelled term is whichever dimension it actually names.
  if (loose?.length) {
    languages = languages ?? asLanguage(loose)
    if (!languages) models = models ?? resolve(idx.models, loose)
  }
  return {
    ...base,
    languages: languages ?? base.languages,
    models: models ?? base.models,
  }
}

const sameFilter = (a: Filter, b: Filter) =>
  a.languages.join() === b.languages.join() && a.models.join() === b.models.join()

const describe = (bundle: Bundle, f: Filter) => ({
  languages: f.languages.map((i) => bundle.salience.index.languages[i]),
  models: f.models.map((i) => bundle.salience.index.models[i]),
})

export const TOOLS = {
  run_facts(bundle: Bundle) {
    const t = bundle.meta.totals
    return {
      calls: t.calls,
      analysable: t.usable,
      failures: 0,
      cost_usd: round(t.cost_usd, 2),
      models: bundle.meta.models.map((m) => ({ id: m.id, lab: m.lab, country: m.country })),
      languages: bundle.meta.languages.map((l) => ({ code: l.code, name: l.name, script: l.script })),
      questions: bundle.meta.questions.map((q) => ({ id: q.id, text_en: q.text_en })),
    }
  },

  top_rivalries(bundle: Bundle, args: Slice & { n?: number }) {
    const filter = sliceFilter(bundle, args)
    const { pairs, n } = aggregate(bundle.salience, filter)
    return {
      slice: describe(bundle, filter),
      answers_in_slice: n,
      rivalries: pairs.slice(0, Math.min(args.n ?? 10, 25)).map((p) => ({
        pair: bundle.pairs[p.key]?.label ?? p.key,
        code: p.key,
        mention_rate: round(p.rate),
        times_named: p.hits,
        mean_rank: round(p.meanRank, 2),
      })),
    }
  },

  compare(bundle: Bundle, args: { a?: unknown; b?: unknown; n?: number }) {
    const a = sliceFilter(bundle, args.a)
    const b = sliceFilter(bundle, args.b)
    if (sameFilter(a, b)) {
      return {
        error:
          'both sides of the comparison resolved to the same slice, so every difference would be zero. Name two different languages or two different models.',
      }
    }
    const { rows, nA, nB } = deltas(bundle.salience, bundle.pairs, a, b)
    const describeSlice = (f: typeof a) => {
      const d = describe(bundle, f)
      const short = (xs: string[], total: number) => (xs.length === total ? 'all' : xs.join('+'))
      return `${short(d.languages, bundle.salience.index.languages.length)} / ${short(d.models, bundle.salience.index.models.length)}`
    }
    const labelA = describeSlice(a)
    const labelB = describeSlice(b)
    return {
      a: { ...describe(bundle, a), answers: nA, label: labelA },
      b: { ...describe(bundle, b), answers: nB, label: labelB },
      // A signed float whose meaning lives only in a field name is an invitation to read it
      // backwards, and something reading this WILL read it backwards. Say it per row instead.
      convention: `difference = rate_in_a minus rate_in_b. Positive means the rivalry is named MORE in A (${labelA}); negative means more in B (${labelB}).`,
      biggest_differences: rows.slice(0, Math.min(args.n ?? 8, 20)).map((r) => ({
        pair: r.label,
        rate_in_a: round(r.rateA),
        rate_in_b: round(r.rateB),
        difference: round(r.delta),
        named_more_in: r.delta > 0 ? `A (${labelA})` : r.delta < 0 ? `B (${labelB})` : 'neither, they are equal',
      })),
    }
  },

  agreement(bundle: Bundle, args: Slice) {
    const filter = sliceFilter(bundle, args)
    const c = contrast(cellRankings(bundle.salience, filter))
    if (!c) return { error: 'that slice has too few cells to compare — widen it' }
    return {
      slice: describe(bundle, filter),
      cells: c.cells,
      same_language_different_model: { mean: round(c.sameLanguage.mean), pairs: c.sameLanguage.n },
      same_model_different_language: { mean: round(c.sameModel.mean), pairs: c.sameModel.n },
      difference: round(c.difference),
      favours: c.favours,
      note: 'higher means the two ranked lists agree more; the pre-registered prediction was that language would win',
    }
  },

  hypothesis(bundle: Bundle, args: { id?: string }) {
    const id = (args.id ?? '').trim().toLowerCase()
    const f = bundle.findings
    const bh = f.secondary?.benjamini_hochberg
    // The ledger spells them `H1`; everything else in the bundle spells them `h1`.
    const same = (x: unknown) => String(x).toLowerCase() === id
    const row = bh?.ordered?.find((r: any) => same(r.hypothesis))
    const body = id === 'h2' ? f.primary?.h2 : f.secondary?.[id]
    if (!body && !row) return { error: `no hypothesis called ${args.id}` }
    const inFamily = Boolean(row)
    return {
      id,
      p: row?.p ?? body?.p ?? body?.p_two_sided ?? null,
      adjusted_p: row?.adjusted_p ?? null,
      in_corrected_family: inFamily,
      survives_correction: inFamily ? (bh?.rejected ?? []).some(same) : null,
      supported: body?.supported ?? null,
      note:
        id === 'h2'
          ? 'H2 is the primary hypothesis and stands alone at alpha = 0.05, so it carries no adjusted p. It is falsified: the interval excludes zero with the sign opposite to the registered prediction.'
          : inFamily
            ? 'One of the secondary family, corrected together under Benjamini-Hochberg; its own p may not be read alone.'
            : null,
      detail: body ?? null,
    }
  },
} as const

export function runTool(bundle: Bundle, name: string, args: any) {
  const tool = (TOOLS as any)[name]
  if (!tool) return { error: `no tool called ${name}` }
  try {
    return tool(bundle, args ?? {})
  } catch (e) {
    return { error: String(e) }
  }
}
