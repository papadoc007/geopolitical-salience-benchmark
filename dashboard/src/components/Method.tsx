/**
 * How the measurement is made, shown on one real call rather than described.
 *
 * The bench was legible and the study was not: a reader could work the rail, read the number, and
 * still not know what was asked, in what form, or how free text became a ranked list of dyads. That
 * pipeline IS the work, so it is a station on the bench like everything else.
 *
 * Every field here comes from `method.json`, which the exporter fills from one deterministically
 * chosen response. Nothing on this page is a mock-up of a call that was never made.
 */
import type { Bundle } from '../lib/data'

export function Method({ bundle }: { bundle: Bundle }) {
  const { grid, gloss_en, prompt, example } = bundle.method
  const language =
    bundle.meta.languages.find((l) => l.code === example.language)?.name ?? example.language
  const model = example.model.split('/')[1] ?? example.model
  const lines = example.text.split('\n').filter((l) => l.trim())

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
          This is one call out of {grid.responses.toLocaleString()}, picked by the exporter and
          shown whole. The same three steps ran on every one of them.
        </p>

        <div className="mt-9 grid gap-px lg:grid-cols-3" style={{ background: 'var(--line)' }}>
          <Station
            n="01"
            title="The instrument"
            note={`${example.question} in ${language}, as it was sent`}
          >
            <Verbatim>
              <span style={{ color: 'var(--bone-faint)' }}>system </span>
              {prompt.system}
              {'\n\n'}
              <span style={{ color: 'var(--bone-faint)' }}>user </span>
              {prompt.user}
            </Verbatim>
            <Foot>
              “{gloss_en}” Every prompt is a file, translated once and frozen before any data was
              collected, never generated at request time. Seventeen languages, six questions, all
              frozen together.
            </Foot>
          </Station>

          <Station n="02" title="What came back" note={`${model}, run ${example.run}, verbatim`}>
            <Verbatim>{example.text}</Verbatim>
            <Foot>
              {example.completion_tokens} tokens, ${example.cost.toFixed(5)}. Stored exactly as it
              arrived. Nothing was parsed at write time, so a change to the reader below can be
              re-run against the original text.
            </Foot>
          </Station>

          <Station
            n="03"
            title="What was read off it"
            note={`${example.pairs.length} of ${lines.length} lines resolved`}
          >
            <div className="fig space-y-[3px] text-[0.68rem]">
              {example.pairs.map((p) => (
                <div key={p.rank} className="flex items-baseline gap-2">
                  <span style={{ color: 'var(--bone-faint)' }}>
                    {String(p.rank).padStart(2, '0')}
                  </span>
                  <span
                    dir="auto"
                    className="min-w-0 flex-1 truncate"
                    style={{ color: 'var(--bone-dim)' }}
                    title={`${p.a_raw} · ${p.b_raw}`}
                  >
                    {p.a_raw} · {p.b_raw}
                  </span>
                  <span style={{ color: 'var(--flag)' }} title={bundle.pairs[p.pair]?.label}>
                    {p.pair}
                  </span>
                </div>
              ))}
            </div>
            <Foot>
              A frozen lexicon of country names and their aliases, in every script in the study. It
              resolves each line to a pair of ISO codes so that an answer in Hebrew and an answer in
              Japanese can be compared at all. Slots it cannot resolve are counted, not guessed:
              1.61% across the study.
            </Foot>
          </Station>
        </div>

        {/* Where one call becomes a measurement. Two steps, no example needed. */}
        <div className="mt-px grid gap-px md:grid-cols-2" style={{ background: 'var(--line)' }}>
          <Station n="04" title="The grid" note="one strip per cell">
            <p className="text-[0.86rem] leading-relaxed" style={{ color: 'var(--bone-dim)' }}>
              <Count v={grid.models} k="models" /> <Times />
              <Count v={grid.languages} k="languages" /> <Times />
              <Count v={grid.questions} k="questions" /> <Times />
              <Count v={grid.runs} k="runs" /> gives{' '}
              <span className="fig" style={{ color: 'var(--bone)' }}>
                {grid.responses.toLocaleString()}
              </span>{' '}
              responses in the core arm, plus {grid.arms - 1} control and probe arms beside it. The
              responses in one cell, one model answering in one language, pool into a single ranked
              strip of ten: the rivalries that cell named most often, most often first.
            </p>
          </Station>

          <Station n="05" title="The comparison" note="every pair of strips, sorted by what they share">
            <p className="text-[0.86rem] leading-relaxed" style={{ color: 'var(--bone-dim)' }}>
              Two strips are scored by rank-biased overlap: how much they agree, weighted toward the
              head, because the first rivalry a model reaches for counts for more than the tenth.
              Every pair of cells in the grid gets a score, and the scores fall into three piles:
              the two cells shared a model, shared a language, or shared neither. Whichever pile
              scores higher names the factor that decides more.{' '}
              <span style={{ color: 'var(--bone)' }}>
                The registered prediction was language.
              </span>
            </p>
          </Station>
        </div>
      </div>
    </section>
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
      style={{ background: 'var(--pitch)', border: '1px solid var(--line-lit)', color: 'var(--bone)' }}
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
