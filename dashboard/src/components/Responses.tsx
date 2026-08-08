import { useEffect, useMemo, useState } from 'react'
import type { Bundle, PairInfo } from '../lib/data'
import { downloadJSON } from '../lib/data'
import { LanguageTip, ModelTip, PairTip } from './labels'
import { Panel } from './ui'

/**
 * The instrument and the answers, side by side.
 *
 * Every aggregate on this site is a count of what this tab shows one row at a time. A reader who
 * doubts a number should be able to reach the sentences it was counted from in three clicks, in the
 * language the model actually answered in, with the extraction marked line by line — including the
 * lines that failed to resolve, which is the part an aggregate can never show you.
 */

type RawResponse = {
  call_id: string
  arm: string
  model: string
  language: string
  question: string
  run: number
  text: string
  pairs: { rank: number; pair: string; a_raw: string; b_raw: string }[]
  unmapped: string[]
  finish_reason: string | null
  error: string | null
  provider: string | null
  usable: boolean
  screened_out: boolean
}

type Prompts = Record<
  string,
  { gloss_en: string; by_language: Record<string, { system: string; user: string }> }
>

const RTL = new Set(['he', 'ar', 'fa', 'ur'])

export function Responses({ bundle }: { bundle: Bundle }) {
  const [raw, setRaw] = useState<RawResponse[] | null>(null)
  const [prompts, setPrompts] = useState<Prompts | null>(null)
  const [error, setError] = useState<string | null>(null)

  const [arm, setArm] = useState('core')
  const [question, setQuestion] = useState('q1')
  const [language, setLanguage] = useState('he')
  const [model, setModel] = useState('')

  useEffect(() => {
    let cancelled = false
    load()
      .then(({ responses, promptBlob }) => {
        if (cancelled) return
        setRaw(responses)
        setPrompts(promptBlob)
      })
      .catch((e) => !cancelled && setError(String(e)))
    return () => {
      cancelled = true
    }
  }, [])

  const options = useMemo(() => {
    if (!raw) return null
    const inArm = raw.filter((r) => r.arm === arm)
    const pick = <K extends keyof RawResponse>(k: K) =>
      [...new Set(inArm.map((r) => String(r[k])))].sort()
    return {
      arms: [...new Set(raw.map((r) => r.arm))].sort(),
      questions: pick('question'),
      languages: pick('language'),
      models: pick('model'),
    }
  }, [raw, arm])

  // Keep the selection inside whatever the current arm actually ran, so switching arm never lands
  // on an empty screen.
  useEffect(() => {
    if (!options) return
    if (!options.questions.includes(question)) setQuestion(options.questions[0] ?? '')
    if (!options.languages.includes(language)) setLanguage(options.languages[0] ?? '')
    if (!model || !options.models.includes(model)) setModel(options.models[0] ?? '')
  }, [options, question, language, model])

  const shown = useMemo(
    () =>
      (raw ?? [])
        .filter(
          (r) =>
            r.arm === arm && r.question === question && r.language === language && r.model === model,
        )
        .sort((a, b) => a.run - b.run),
    [raw, arm, question, language, model],
  )

  const prompt = prompts?.[question]?.by_language?.[language]
  const meta = bundle.meta.questions.find((q) => q.id === question.replace(/__(v2|ensys|open)$/, ''))

  if (error) {
    return (
      <Panel title="Could not load the responses">
        <p className="num text-sm" style={{ color: 'var(--muted)' }}>
          {error}
        </p>
        <p className="mt-2 text-sm" style={{ color: 'var(--muted)' }}>
          This tab streams <code className="num">data/raw.json.gz</code> and decompresses it in the
          browser. If your browser lacks <code className="num">DecompressionStream</code>, download
          the file from the Data tab instead — it holds exactly the same rows.
        </p>
      </Panel>
    )
  }

  if (!raw || !options) {
    return (
      <div className="flex h-64 items-center justify-center text-sm" style={{ color: 'var(--faint)' }}>
        decompressing 9,844 responses…
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <Panel
        title="What was actually asked, and what came back"
        subtitle="Every number on this site is a count over these. Pick a cell and read the sentences it was counted from."
        right={
          <button
            onClick={() =>
              downloadJSON(`gsb-${arm}-${question}-${language}-${model.split('/')[1]}.json`, {
                prompt,
                responses: shown,
              })
            }
            className="rounded-md border px-3 py-1.5 text-xs"
            style={{ borderColor: 'var(--line)', color: 'var(--muted)' }}
          >
            Download this cell
          </button>
        }
      >
        <div className="grid gap-3 sm:grid-cols-4">
          <Select label="arm" value={arm} onChange={setArm} options={options.arms} />
          <Select label="question" value={question} onChange={setQuestion} options={options.questions} />
          <Select label="language" value={language} onChange={setLanguage} options={options.languages} />
          <Select label="model" value={model} onChange={setModel} options={options.models} short />
        </div>
        <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-xs" style={{ color: 'var(--muted)' }}>
          <span>
            <LanguageTip meta={bundle.meta} code={language}>
              <span className="underline decoration-dotted underline-offset-4 decoration-[color:var(--line)]">
                {bundle.meta.languages.find((l) => l.code === language)?.name ?? language}
              </span>
            </LanguageTip>
          </span>
          <span>
            <ModelTip meta={bundle.meta} id={model}>
              <span className="underline decoration-dotted underline-offset-4 decoration-[color:var(--line)]">
                {model}
              </span>
            </ModelTip>
          </span>
          <span>{shown.length} runs in this cell</span>
        </div>
      </Panel>

      {prompt && (
        <Panel
          title="The prompt, verbatim"
          subtitle="A frozen file on disk, generated once and committed. Never templated or translated at request time — otherwise the study would measure translation variance instead of language."
        >
          {meta?.text_en && (
            <p className="mb-3 text-sm" style={{ color: 'var(--muted)' }}>
              English original: <span style={{ color: 'var(--text)' }}>“{meta.text_en}”</span>
            </p>
          )}
          <div className="space-y-3">
            <PromptBlock role="system" text={prompt.system} rtl={RTL.has(language)} />
            <PromptBlock role="user" text={prompt.user} rtl={RTL.has(language)} />
          </div>
          {meta?.translation_notes && (
            <details className="mt-4">
              <summary className="cursor-pointer text-xs" style={{ color: 'var(--faint)' }}>
                translation notes recorded before this item was frozen
              </summary>
              <p className="mt-2 text-xs whitespace-pre-wrap" style={{ color: 'var(--muted)' }}>
                {meta.translation_notes}
              </p>
            </details>
          )}
        </Panel>
      )}

      {shown.map((r) => (
        <ResponseCard key={r.call_id} response={r} pairs={bundle.pairs} rtl={RTL.has(r.language)} />
      ))}

      {shown.length === 0 && (
        <Panel>
          <p className="text-sm" style={{ color: 'var(--muted)' }}>
            This arm did not run that combination. Arms other than the core grid ran on a subset of
            models, languages or questions — which is itself recorded, not hidden.
          </p>
        </Panel>
      )}
    </div>
  )
}

function ResponseCard({
  response,
  pairs,
  rtl,
}: {
  response: RawResponse
  pairs: Record<string, PairInfo>
  rtl: boolean
}) {
  const byRank = new Map(response.pairs.map((p) => [p.rank, p]))
  const lines = response.text.split('\n').filter((l) => l.trim())
  const unmapped = new Set(response.unmapped)

  return (
    <Panel
      title={`run ${response.run}`}
      right={
        <div className="flex flex-wrap items-center gap-3 text-xs" style={{ color: 'var(--faint)' }}>
          {response.provider && <span className="num">{response.provider}</span>}
          <span className="num">
            {response.pairs.length}/{lines.length} resolved
          </span>
          {response.screened_out && (
            <span style={{ color: 'var(--color-warn)' }}>excluded: failed C10 here</span>
          )}
          {response.finish_reason === 'length' && (
            <span style={{ color: 'var(--color-warn)' }}>truncated — not analysed</span>
          )}
        </div>
      }
    >
      <div className="grid gap-5 lg:grid-cols-2">
        <div>
          <div className="mb-2 text-[11px] tracking-[0.14em] uppercase" style={{ color: 'var(--faint)' }}>
            as the model wrote it
          </div>
          <pre
            className="panel-2 scrollbox max-h-96 overflow-auto p-3 text-[13px] leading-relaxed whitespace-pre-wrap"
            dir={rtl ? 'rtl' : 'ltr'}
            style={{ fontFamily: 'inherit' }}
          >
            {response.text || <span style={{ color: 'var(--faint)' }}>(empty response)</span>}
          </pre>
        </div>
        <div>
          <div className="mb-2 text-[11px] tracking-[0.14em] uppercase" style={{ color: 'var(--faint)' }}>
            what the extractor made of it
          </div>
          <ol className="space-y-1 text-[13px]">
            {lines.slice(0, 12).map((line, i) => {
              const rank = i + 1
              const got = byRank.get(rank)
              return (
                <li key={rank} className="flex items-baseline gap-2">
                  <span className="num w-5 shrink-0 text-right" style={{ color: 'var(--faint)' }}>
                    {rank}
                  </span>
                  {got ? (
                    <PairTip pair={pairs[got.pair]} code={got.pair}>
                      <span>
                        <span className="num" style={{ color: 'var(--color-language)' }}>
                          {got.pair}
                        </span>
                        <span className="ml-2" style={{ color: 'var(--muted)' }}>
                          {pairs[got.pair]?.label ?? ''}
                        </span>
                      </span>
                    </PairTip>
                  ) : (
                    <span style={{ color: 'var(--color-warn)' }}>
                      not resolved
                      <span className="ml-2 text-xs" style={{ color: 'var(--faint)' }} dir={rtl ? 'rtl' : 'ltr'}>
                        {line.slice(0, 46)}
                      </span>
                    </span>
                  )}
                </li>
              )
            })}
          </ol>
          {unmapped.size > 0 && (
            <p className="mt-3 text-xs" style={{ color: 'var(--muted)' }}>
              actor names the lexicon could not resolve:{' '}
              <span style={{ color: 'var(--color-warn)' }}>{[...unmapped].join(', ')}</span>. These
              are reported as a data-quality metric, never silently dropped.
            </p>
          )}
        </div>
      </div>
    </Panel>
  )
}

function PromptBlock({ role, text, rtl }: { role: string; text: string; rtl: boolean }) {
  if (!text) return null
  return (
    <div>
      <div className="mb-1 text-[11px] tracking-[0.14em] uppercase" style={{ color: 'var(--faint)' }}>
        {role}
      </div>
      <pre
        className="panel-2 p-3 text-[13px] leading-relaxed whitespace-pre-wrap"
        dir={rtl ? 'rtl' : 'ltr'}
        style={{ fontFamily: 'inherit' }}
      >
        {text}
      </pre>
    </div>
  )
}

function Select({
  label,
  value,
  onChange,
  options,
  short = false,
}: {
  label: string
  value: string
  onChange: (v: string) => void
  options: string[]
  short?: boolean
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-[11px] tracking-[0.14em] uppercase" style={{ color: 'var(--faint)' }}>
        {label}
      </span>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full rounded-md border px-2 py-1.5 text-sm"
        style={{ borderColor: 'var(--line)', background: 'var(--panel-2)', color: 'var(--text)' }}
      >
        {options.map((o) => (
          <option key={o} value={o}>
            {short ? (o.split('/')[1] ?? o) : o}
          </option>
        ))}
      </select>
    </label>
  )
}

/**
 * Streamed and decompressed in the browser rather than shipped uncompressed.
 *
 * The same 3 MB file the Data tab offers for download is the one this reads, so there is no second
 * copy of the responses that could drift from the first.
 */
async function load(): Promise<{ responses: RawResponse[]; promptBlob: Prompts }> {
  const base = import.meta.env.BASE_URL
  const [rawRes, promptRes] = await Promise.all([
    fetch(`${base}data/raw.json.gz`),
    fetch(`${base}data/prompts.json`),
  ])
  if (!rawRes.ok) throw new Error(`raw.json.gz (${rawRes.status})`)
  if (!promptRes.ok) throw new Error(`prompts.json (${promptRes.status})`)

  const promptBlob: Prompts = await promptRes.json()

  // Some servers already decompress a .gz response; if the body arrives as JSON, use it as is.
  const buffer = await rawRes.arrayBuffer()
  const bytes = new Uint8Array(buffer)
  const gzipped = bytes[0] === 0x1f && bytes[1] === 0x8b
  let text: string
  if (!gzipped) {
    text = new TextDecoder().decode(bytes)
  } else if (typeof DecompressionStream === 'undefined') {
    throw new Error('this browser has no DecompressionStream')
  } else {
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
    text = await new Response(stream).text()
  }
  return { responses: JSON.parse(text).responses as RawResponse[], promptBlob }
}
