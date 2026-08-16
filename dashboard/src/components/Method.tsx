/**
 * How the measurement is made, shown on one real call rather than described.
 *
 * The bench was legible and the study was not: a reader could work the rail, read the number, and
 * still not know what was asked, in what form, or how free text became a ranked list of dyads. That
 * pipeline IS the work, so it is a station on the bench like everything else.
 *
 * The three dials drive it. Nothing here is a mock-up: pick a question, a model and a language and
 * you get the call that was actually made in that cell, the prompt that was actually sent, and the
 * dyads the frozen lexicon actually read off the reply. `method.json` supplies the opening example
 * at first paint; the 880 KB archive behind the dials is fetched the first time one is turned.
 */
import { useState } from 'react'
import {
  exampleKey,
  loadExamples,
  loadPrompts,
  type Bundle,
  type ExampleRow,
  type Prompts,
} from '../lib/data'

type Shown = {
  question: string
  model: string
  language: string
  run: number
  text: string
  pairs: [number, string, string, string][]
  unmapped: string[]
  tokens: number
  cost: number
  prompt: { system: string; user: string }
  gloss: string
}

export function Method({ bundle }: { bundle: Bundle }) {
  const seed = bundle.method
  const [pick, setPick] = useState({
    question: seed.example.question,
    model: seed.example.model,
    language: seed.example.language,
  })
  const [archive, setArchive] = useState<{
    examples: Map<string, ExampleRow>
    prompts: Prompts
  } | null>(null)
  const [loading, setLoading] = useState(false)
  const [failed, setFailed] = useState(false)

  // The dials are inert until the archive lands, rather than throwing away a turn silently.
  const turn = (next: Partial<typeof pick>) => {
    setPick((p) => ({ ...p, ...next }))
    if (archive || loading) return
    setLoading(true)
    Promise.all([loadExamples(), loadPrompts()])
      .then(([examples, prompts]) => setArchive({ examples, prompts }))
      .catch(() => setFailed(true))
      .finally(() => setLoading(false))
  }

  const shown = resolve(bundle, pick, archive)
  const cells = grid(bundle, pick.question, archive)

  return (
    <section className="border-b" style={{ borderColor: 'var(--line)' }}>
      <div className="mx-auto max-w-[92rem] px-5 py-14 sm:px-8">
        <span className="label">How it is measured</span>
        <h2 className="display mt-2 text-[clamp(1.9rem,4.4vw,3.4rem)]">
          One frozen question.
          <br />
          Nothing suggested. Whatever
          <br />
          comes back is the data.
        </h2>

        <p className="mt-5 max-w-[52rem] text-[0.95rem]" style={{ color: 'var(--bone-dim)' }}>
          The same three steps ran on every one of the{' '}
          {seed.grid.responses.toLocaleString()} calls in the core arm. Turn the dials to any of them
          and watch them run again.
        </p>

        <div className="mt-7 flex flex-wrap items-center gap-2">
          <span className="label">Show me</span>
          <Dial
            label="question"
            value={pick.question}
            onChange={(question) => turn({ question })}
            options={bundle.meta.questions
              .filter((q) => /^q\d+$/.test(q.id))
              .map((q) => [q.id, `${q.id} · ${short(q.text_en)}`])}
          />
          <Dial
            label="model"
            value={pick.model}
            onChange={(model) => turn({ model })}
            options={cells.models.map((m) => [m, m.split('/')[1] ?? m])}
          />
          <Dial
            label="language"
            value={pick.language}
            onChange={(language) => turn({ language })}
            options={cells.languages.map((code) => [
              code,
              bundle.meta.languages.find((l) => l.code === code)?.name ?? code,
            ])}
          />
          {loading && <span className="label">threading the archive…</span>}
          {failed && (
            <span className="label" style={{ color: 'var(--flag)' }}>
              the archive did not load
            </span>
          )}
        </div>

        {!shown ? (
          <p className="mt-8 text-sm" style={{ color: 'var(--bone-faint)' }}>
            {loading
              ? 'Fetching the call that was made in that cell.'
              : 'No usable call in that cell. The competence gate removed some model and language combinations before any measurement, and they are absent rather than empty.'}
          </p>
        ) : (
          <div className="mt-7 grid gap-px lg:grid-cols-3" style={{ background: 'var(--line)' }}>
            <Station
              n="01"
              title="The instrument"
              note={`${shown.question} in ${langName(bundle, shown.language)}, as it was sent`}
            >
              <Verbatim>
                <span style={{ color: 'var(--bone-faint)' }}>system </span>
                {shown.prompt.system}
                {'\n\n'}
                <span style={{ color: 'var(--bone-faint)' }}>user </span>
                {shown.prompt.user}
              </Verbatim>
              <Foot>
                “{shown.gloss}” Every prompt is a file, translated once and frozen before any data
                was collected, never generated at request time. Seventeen languages, six questions,
                all frozen together.
              </Foot>
            </Station>

            <Station
              n="02"
              title="What came back"
              note={`${modelName(shown.model)}, run ${shown.run}, verbatim`}
            >
              <Verbatim>{shown.text}</Verbatim>
              <Foot>
                {shown.tokens} tokens, ${shown.cost.toFixed(5)}. Stored exactly as it arrived.
                Nothing was parsed at write time, so a change to the reader beside it can be re-run
                against the original text.
              </Foot>
            </Station>

            <Station
              n="03"
              title="What was read off it"
              note={`${shown.pairs.length} of ${lines(shown.text)} lines resolved`}
            >
              <div className="fig space-y-[3px] text-[0.68rem]">
                {shown.pairs.map(([rank, pair, aRaw, bRaw]) => (
                  <div key={rank} className="flex items-baseline gap-2">
                    <span style={{ color: 'var(--bone-faint)' }}>
                      {String(rank).padStart(2, '0')}
                    </span>
                    <span
                      dir="auto"
                      className="min-w-0 flex-1 truncate"
                      style={{ color: 'var(--bone-dim)' }}
                      title={`${aRaw} · ${bRaw}`}
                    >
                      {aRaw} · {bRaw}
                    </span>
                    <span style={{ color: 'var(--flag)' }} title={bundle.pairs[pair]?.label}>
                      {pair}
                    </span>
                  </div>
                ))}
                {shown.unmapped.map((surface, i) => (
                  <div key={`u${i}`} className="flex items-baseline gap-2">
                    <span style={{ color: 'var(--bone-faint)' }}>··</span>
                    <span
                      dir="auto"
                      className="min-w-0 flex-1 truncate"
                      style={{ color: 'var(--bone-faint)' }}
                    >
                      {surface}
                    </span>
                    <span className="label" style={{ color: 'var(--bone-faint)' }}>
                      unmapped
                    </span>
                  </div>
                ))}
              </div>
              <Foot>
                A frozen lexicon of country names and their aliases, in every script in the study. It
                resolves each line to a pair of ISO codes so that an answer in Hebrew and an answer
                in Japanese can be compared at all. Slots it cannot resolve are counted, not guessed:
                1.61% across the study.
              </Foot>
            </Station>
          </div>
        )}

        {/* Where one call becomes a measurement. Two steps, no example needed. */}
        <div className="mt-px grid gap-px md:grid-cols-2" style={{ background: 'var(--line)' }}>
          <Station n="04" title="The grid" note="one strip per cell">
            <p className="text-[0.86rem] leading-relaxed" style={{ color: 'var(--bone-dim)' }}>
              <Count v={seed.grid.models} k="models" /> <Times />
              <Count v={seed.grid.languages} k="languages" /> <Times />
              <Count v={seed.grid.questions} k="questions" /> <Times />
              <Count v={seed.grid.runs} k="runs" /> gives{' '}
              <span className="fig" style={{ color: 'var(--bone)' }}>
                {seed.grid.responses.toLocaleString()}
              </span>{' '}
              responses in the core arm, plus {seed.grid.arms - 1} control and probe arms beside it.
              The responses in one cell, one model answering in one language, pool into a single
              ranked strip of ten: the rivalries that cell named most often, most often first.
            </p>
          </Station>

          <Station
            n="05"
            title="The comparison"
            note="every pair of strips, sorted by what they share"
          >
            <p className="text-[0.86rem] leading-relaxed" style={{ color: 'var(--bone-dim)' }}>
              Two strips are scored by rank-biased overlap: how much they agree, weighted toward the
              head, because the first rivalry a model reaches for counts for more than the tenth.
              Every pair of cells in the grid gets a score, and the scores fall into three piles: the
              two cells shared a model, shared a language, or shared neither. Whichever pile scores
              higher names the factor that decides more.{' '}
              <span style={{ color: 'var(--bone)' }}>The registered prediction was language.</span>
            </p>
          </Station>
        </div>
      </div>
    </section>
  )
}

function Dial({
  label,
  value,
  options,
  onChange,
}: {
  label: string
  value: string
  options: [string, string][]
  onChange: (value: string) => void
}) {
  return (
    <select
      className="dial"
      aria-label={label}
      value={value}
      onChange={(e) => onChange(e.target.value)}
    >
      {options.map(([v, text]) => (
        <option key={v} value={v}>
          {text}
        </option>
      ))}
    </select>
  )
}

function Station({
  n,
  title,
  note,
  children,
}: {
  n: string
  title: string
  note: string
  children: React.ReactNode
}) {
  return (
    <div className="flex flex-col p-5" style={{ background: 'var(--black)' }}>
      <div className="flex items-baseline gap-3">
        <span className="fig text-[0.7rem]" style={{ color: 'var(--flag)' }}>
          {n}
        </span>
        <span className="label" style={{ color: 'var(--bone)' }}>
          {title}
        </span>
      </div>
      <span className="label mt-0.5">{note}</span>
      <div className="mt-4 flex-1">{children}</div>
    </div>
  )
}

/** Text exactly as it was sent or received. It wraps, it never scrolls sideways, it is not styled. */
function Verbatim({ children }: { children: React.ReactNode }) {
  return (
    <pre
      dir="auto"
      className="fig whitespace-pre-wrap break-words p-3 text-[0.68rem] leading-[1.65]"
      style={{
        background: 'var(--pitch)',
        border: '1px solid var(--line-lit)',
        color: 'var(--bone)',
      }}
    >
      {children}
    </pre>
  )
}

function Foot({ children }: { children: React.ReactNode }) {
  return (
    <p className="mt-3 text-[0.76rem] leading-relaxed" style={{ color: 'var(--bone-faint)' }}>
      {children}
    </p>
  )
}

function Count({ v, k }: { v: number; k: string }) {
  return (
    <>
      <span className="fig" style={{ color: 'var(--bone)' }}>
        {v}
      </span>{' '}
      {k}
    </>
  )
}

function Times() {
  return <span style={{ color: 'var(--flag)' }}>× </span>
}

const lines = (text: string) => text.split('\n').filter((l) => l.trim()).length
const short = (text: string) =>
  text.split('\n')[0].replace(/^List 10 (of the |pairs of countries )/, '').replace(/\.$/, '')
const langName = (bundle: Bundle, code: string) =>
  bundle.meta.languages.find((l) => l.code === code)?.name ?? code
const modelName = (id: string) => id.split('/')[1] ?? id

/**
 * The cells that exist for a question, so a dial cannot be turned to a hole.
 *
 * Before the archive lands there is nothing to enumerate, so the dials offer the full roster from
 * `meta` and a miss is reported rather than hidden. Afterwards they offer exactly what was run,
 * which is narrower: the competence gate removed whole model and language combinations.
 */
function grid(bundle: Bundle, question: string, archive: { examples: Map<string, ExampleRow> } | null) {
  if (!archive) {
    return {
      models: bundle.salience.index.models,
      languages: bundle.meta.languages.filter((l) => l.role === 'core').map((l) => l.code),
    }
  }
  const models = new Set<string>()
  const languages = new Set<string>()
  for (const [q, m, l] of archive.examples.values()) {
    if (q !== question) continue
    models.add(m)
    languages.add(l)
  }
  return { models: [...models].sort(), languages: [...languages].sort() }
}

function resolve(
  bundle: Bundle,
  pick: { question: string; model: string; language: string },
  archive: { examples: Map<string, ExampleRow>; prompts: Prompts } | null,
): Shown | null {
  const seed = bundle.method
  const isSeed =
    pick.question === seed.example.question &&
    pick.model === seed.example.model &&
    pick.language === seed.example.language

  if (isSeed) {
    return {
      question: seed.example.question,
      model: seed.example.model,
      language: seed.example.language,
      run: seed.example.run,
      text: seed.example.text,
      pairs: seed.example.pairs.map((p) => [p.rank, p.pair, p.a_raw, p.b_raw]),
      unmapped: [],
      tokens: seed.example.completion_tokens,
      cost: seed.example.cost,
      prompt: seed.prompt,
      gloss: seed.gloss_en,
    }
  }
  if (!archive) return null

  const row = archive.examples.get(exampleKey(pick.question, pick.model, pick.language))
  const sent = archive.prompts[pick.question]?.by_language[pick.language]
  if (!row || !sent) return null
  const [question, model, language, run, text, pairs, unmapped, tokens, cost] = row
  return {
    question,
    model,
    language,
    run,
    text,
    pairs,
    unmapped,
    tokens,
    cost,
    prompt: sent,
    gloss: archive.prompts[question]?.gloss_en ?? '',
  }
}
