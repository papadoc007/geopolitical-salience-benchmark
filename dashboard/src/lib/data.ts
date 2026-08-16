/**
 * The bundle, and the query engine that runs the analysis in the browser.
 *
 * Everything here reads `salience.json`, which is the SAME aggregation the Python analysis reads,
 * with the same pre-registered exclusions already applied (no errors, no truncation, no cell a
 * model failed the C10 competence gate on). The reader can slice it any way they like and cannot
 * accidentally slice their way into a wider dataset than the published analysis used.
 */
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

export type Meta = {
  experiment: string
  construct: string
  cost_by_model: ModelCost[]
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

/** One real call end to end, chosen deterministically by the exporter. */
export type Method = {
  grid: {
    models: number
    languages: number
    questions: number
    runs: number
    arms: number
    responses: number
  }
  gloss_en: string
  prompt: { system: string; user: string }
  prompt_en: { system: string; user: string }
  example: {
    call_id: string
    model: string
    language: string
    question: string
    run: number
    text: string
    pairs: { rank: number; pair: string; a_raw: string; b_raw: string }[]
    completion_tokens: number
    cost: number
  }
}

export type Bundle = {
  meta: Meta
  salience: Salience
  pairs: Record<string, PairInfo>
  method: Method
}

/**
 * Four files, not six. `findings.json` holds the Python analysis's own computed results and is
 * still published, but nothing on this page reads it: every figure here is recomputed in the
 * browser from `salience.json`, which is the point. Fetching 273 KB of answers we do not use would
 * only slow the first paint, and the same goes for the 3 MB raw archive — `method.json` carries the
 * one worked example the page shows, at 2 KB.
 */
export async function loadBundle(): Promise<Bundle> {
  const [meta, salience, pairs, method] = await Promise.all(
    ['meta', 'salience', 'pairs', 'method'].map((name) =>
      fetch(`${import.meta.env.BASE_URL}data/${name}.json`).then((r) => {
        if (!r.ok) throw new Error(`could not load ${name}.json (${r.status})`)
        return r.json()
      }),
    ),
  )
  return { meta, salience, pairs, method }
}

export type Filter = {
  arm: number
  models: number[]
  languages: number[]
  questions: number[]
}

/** [question, model, language, run, text, pairs, unmapped, completionTokens, cost] */
export type ExampleRow = [
  string,
  string,
  string,
  number,
  string,
  [number, string, string, string][],
  string[],
  number,
  number,
]

export type Prompts = Record<
  string,
  { gloss_en: string; by_language: Record<string, { system: string; user: string }> }
>

/**
 * The two files the method picker needs, fetched the first time a reader touches a control.
 *
 * `examples.json` is 880 KB, about 150 KB over the wire, which is more than the rest of the page
 * put together. Nobody who scrolls past the section pays for it, and the section is never empty
 * while it loads because `method.json` already supplied one worked call at first paint.
 *
 * Module-level promises, so a second control does not start a second fetch.
 */
let examplesOnce: Promise<Map<string, ExampleRow>> | null = null
let promptsOnce: Promise<Prompts> | null = null

const json = (name: string) =>
  fetch(`${import.meta.env.BASE_URL}data/${name}.json`).then((r) => {
    if (!r.ok) throw new Error(`could not load ${name}.json (${r.status})`)
    return r.json()
  })

export const exampleKey = (question: string, model: string, language: string) =>
  `${question}|${model}|${language}`

export function loadExamples(): Promise<Map<string, ExampleRow>> {
  examplesOnce ??= json('examples').then(
    (rows: ExampleRow[]) => new Map(rows.map((r) => [exampleKey(r[0], r[1], r[2]), r])),
  )
  return examplesOnce
}

export function loadPrompts(): Promise<Prompts> {
  promptsOnce ??= json('prompts')
  return promptsOnce
}
