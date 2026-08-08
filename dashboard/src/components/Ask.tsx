import { useState } from 'react'
import { EXAMPLES } from '../content/plain'
import type { Bundle } from '../lib/data'
import { CATALOGUE, runTool } from '../lib/tools'
import { fmtP } from './Headline'
import { DivergingBar, Panel, Stat, Verdict } from './ui'

type Turn = { question: string; tool: string; result: any; answer: string | null; note?: string }

const catalogueText = CATALOGUE.map((t) => `- ${t.name} ${t.args} — ${t.use}`).join('\n')

/** How wide the whole grid is, so a slice that spans it can say "all" instead of listing 22 codes. */
export type Grid = { languages: number; models: number }

export function Ask({ bundle }: { bundle: Bundle }) {
  const grid: Grid = {
    languages: bundle.salience.index.languages.length,
    models: bundle.salience.index.models.length,
  }
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const [turns, setTurns] = useState<Turn[]>([])
  const [offline, setOffline] = useState<string | null>(null)

  const post = async (payload: object) => {
    const r = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(payload),
    })
    // 503 is the declared off switch, 429 and 402 are the assistant being unavailable rather than
    // broken, and anything that is not JSON means there is no function here at all — which is what
    // a plain static deploy or `vite dev` looks like. All of them fall back to the same place: the
    // tools, which never needed the model.
    const json = r.headers.get('content-type')?.includes('json')
      ? await r.json().catch(() => ({}))
      : null
    if (json === null || [503, 429, 402].includes(r.status)) {
      setOffline(json?.error ?? 'The assistant is off right now, but the queries below still run locally.')
      return null
    }
    if (!r.ok) throw new Error(json.error ?? `request failed (${r.status})`)
    return String(json.text ?? '')
  }

  /** Run a known tool directly — the path that needs no model at all. */
  const runDirect = (q: string, tool: string, args: unknown) =>
    setTurns((prev) => [{ question: q, tool, result: runTool(bundle, tool, args), answer: null }, ...prev])

  const ask = async (q: string) => {
    if (!q.trim() || busy) return
    setBusy(true)
    setQuestion('')
    try {
      const routed = await post({ phase: 'route', question: q, catalogue: catalogueText })
      if (routed === null) return
      const picked = parseRoute(routed)
      if (!picked?.tool) {
        setTurns((prev) => [
          { question: q, tool: '—', result: null, answer: null, note: picked?.why ?? routed },
          ...prev,
        ])
        return
      }
      const result = runTool(bundle, picked.tool, picked.args)
      // The table is already computed. If the phrasing call fails, show the table anyway — losing
      // the answer because the prose was unavailable would be exactly backwards.
      let answer: string | null = null
      try {
        answer = await post({ phase: 'narrate', question: q, tool: picked.tool, result })
      } catch {
        answer = null
      }
      setTurns((prev) => [{ question: q, tool: picked.tool!, result, answer }, ...prev])
    } catch (e) {
      setTurns((prev) => [{ question: q, tool: '—', result: null, answer: null, note: String(e) }, ...prev])
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6">
      <Panel
        title="Ask the data"
        subtitle="Ask in your own words. A model picks one query and phrases the result — but every figure below it is computed in your browser from the published bundle, and shown as the table it came from."
      >
        <form
          onSubmit={(e) => {
            e.preventDefault()
            void ask(question)
          }}
          className="flex flex-wrap gap-2"
        >
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            maxLength={300}
            placeholder="e.g. what changes between Hebrew and English?"
            className="min-w-0 flex-1 rounded-lg border px-3 py-2 text-sm"
            style={{ borderColor: 'var(--line)', background: 'var(--panel-2)', color: 'var(--text)' }}
          />
          <button
            type="submit"
            disabled={busy}
            className="rounded-lg px-4 py-2 text-sm font-medium"
            style={{ background: 'var(--color-language)', color: '#04100f', opacity: busy ? 0.6 : 1 }}
          >
            {busy ? 'working…' : 'Ask'}
          </button>
        </form>

        {offline && (
          <p className="mt-3 text-sm" style={{ color: 'var(--color-warn)' }}>
            {offline}
          </p>
        )}

        <div className="mt-5">
          <div className="text-[11px] tracking-[0.14em] uppercase" style={{ color: 'var(--faint)' }}>
            Or start here
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {EXAMPLES.map((ex) => (
              <button
                key={ex.q}
                onClick={() => (offline ? runDirect(ex.q, ex.tool, ex.args) : void ask(ex.q))}
                className="rounded-full border px-3 py-1 text-xs"
                style={{ borderColor: 'var(--line)', color: 'var(--muted)' }}
              >
                {ex.q}
              </button>
            ))}
          </div>
        </div>

        <p className="mt-5 text-xs" style={{ color: 'var(--faint)' }}>
          Answers describe what models said. They are not a claim about which rivalry is real, largest,
          or most legitimate.
        </p>
      </Panel>

      {turns.map((turn, i) => (
        <Panel key={i} title={turn.question} subtitle={turn.answer ?? undefined}>
          {turn.note && (
            <p className="text-sm" style={{ color: 'var(--color-warn)' }}>
              {turn.note}
            </p>
          )}
          {turn.result != null && (
            <>
              <ResultView tool={turn.tool} result={turn.result} grid={grid} />
              <details className="mt-4">
                <summary className="cursor-pointer text-xs" style={{ color: 'var(--faint)' }}>
                  the raw result, from <code className="num">{turn.tool}</code>
                </summary>
                <pre
                  className="num mt-2 max-h-96 overflow-auto rounded-lg p-3 text-[11px] leading-relaxed"
                  style={{ background: 'var(--panel-2)', color: 'var(--muted)' }}
                >
                  {JSON.stringify(turn.result, null, 2)}
                </pre>
              </details>
            </>
          )}
        </Panel>
      ))}
    </div>
  )
}

/** Every tool gets the shape its numbers deserve — a rate is a bar, a contrast is two bars. */
function ResultView({ tool, result, grid }: { tool: string; result: any; grid: Grid }) {
  if (result?.error) {
    return (
      <p className="text-sm" style={{ color: 'var(--color-warn)' }}>
        {result.error}
      </p>
    )
  }

  if (tool === 'top_rivalries') {
    const max = Math.max(...result.rivalries.map((r: any) => r.mention_rate), 0.0001)
    return (
      <>
        <Slice label="slice" slice={result.slice} n={result.answers_in_slice} grid={grid} />
        <table className="mt-4 w-full text-sm">
          <thead>
            <Head cols={['rivalry', 'named in', '', 'times', 'mean rank']} />
          </thead>
          <tbody>
            {result.rivalries.map((r: any) => (
              <tr key={r.code} className="border-t" style={{ borderColor: 'var(--line)' }}>
                <td className="py-2 pr-3">{r.pair}</td>
                <td className="num py-2 pr-3 text-right whitespace-nowrap">{pct(r.mention_rate)}</td>
                <td className="w-[38%] py-2 pr-3">
                  <Bar value={r.mention_rate} max={max} />
                </td>
                <td className="num py-2 pr-3 text-right" style={{ color: 'var(--muted)' }}>
                  {r.times_named.toLocaleString()}
                </td>
                <td className="num py-2 text-right" style={{ color: 'var(--muted)' }}>
                  {r.mean_rank}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </>
    )
  }

  if (tool === 'compare') {
    const max = Math.max(...result.biggest_differences.map((r: any) => Math.abs(r.difference)), 0.0001)
    return (
      <>
        <div className="grid gap-3 sm:grid-cols-2">
          <Slice label="A" slice={result.a} n={result.a.answers} tone="language" grid={grid} />
          <Slice label="B" slice={result.b} n={result.b.answers} tone="model" grid={grid} />
        </div>
        <table className="mt-4 w-full text-sm">
          <thead>
            <Head cols={['rivalry', 'in A', 'in B', '', 'difference']} />
          </thead>
          <tbody>
            {result.biggest_differences.map((r: any) => (
              <tr key={r.pair} className="border-t" style={{ borderColor: 'var(--line)' }}>
                <td className="py-2 pr-3">{r.pair}</td>
                <td className="num py-2 pr-3 text-right" style={{ color: 'var(--color-language)' }}>
                  {pct(r.rate_in_a)}
                </td>
                <td className="num py-2 pr-3 text-right" style={{ color: 'var(--color-model)' }}>
                  {pct(r.rate_in_b)}
                </td>
                <td className="w-[34%] py-2 pr-3">
                  <DivergingBar value={r.difference} max={max} />
                </td>
                <td className="num py-2 text-right">
                  {r.difference >= 0 ? '+' : ''}
                  {pct(r.difference)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-3 text-xs" style={{ color: 'var(--faint)' }}>
          Cyan means the rivalry is named more often in A, amber more often in B.
        </p>
      </>
    )
  }

  if (tool === 'agreement') {
    const a = result.same_language_different_model
    const b = result.same_model_different_language
    const max = Math.max(a.mean, b.mean)
    return (
      <>
        <Slice label="slice" slice={result.slice} n={result.cells} unit="cells" grid={grid} />
        <div className="mt-4 space-y-3">
          <ContrastRow label="same language, different model" v={a.mean} max={max} tone="language" />
          <ContrastRow label="same model, different language" v={b.mean} max={max} tone="model" />
        </div>
        <p className="mt-4 text-sm" style={{ color: 'var(--muted)' }}>
          Difference{' '}
          <span className="num font-semibold" style={{ color: `var(--color-${result.favours})` }}>
            {result.difference >= 0 ? '+' : ''}
            {result.difference}
          </span>{' '}
          — sharing a <strong>{result.favours}</strong> buys more agreement. Higher means the two
          ranked lists agree more; the pre-registered prediction was that language would win.
        </p>
      </>
    )
  }

  if (tool === 'hypothesis') {
    return (
      <>
        <div className="flex flex-wrap items-center gap-x-8 gap-y-4">
          <Stat label="hypothesis" value={String(result.id).toUpperCase()} />
          <Stat label="p" value={fmtP(result.p)} />
          <Stat
            label="adjusted"
            value={result.in_corrected_family ? fmtP(result.adjusted_p) : 'not in family'}
          />
          <div>
            <div className="text-[11px] tracking-[0.14em] uppercase" style={{ color: 'var(--faint)' }}>
              registered prediction
            </div>
            <div className="mt-2 flex gap-2">
              <Verdict ok={result.supported}>
                {result.supported ? 'supported' : result.supported === false ? 'not supported' : 'n/a'}
              </Verdict>
              {result.in_corrected_family && (
                <Verdict ok={result.survives_correction}>
                  {result.survives_correction ? 'survives BH' : 'retained under BH'}
                </Verdict>
              )}
            </div>
          </div>
        </div>
        {result.note && (
          <p className="mt-4 max-w-3xl text-sm" style={{ color: 'var(--muted)' }}>
            {result.note}
          </p>
        )}
      </>
    )
  }

  if (tool === 'run_facts') {
    return (
      <>
        <div className="grid gap-6 sm:grid-cols-4">
          <Stat label="API calls" value={result.calls.toLocaleString()} hint="zero failures" />
          <Stat label="analysable" value={result.analysable.toLocaleString()} hint="after exclusions" />
          <Stat label="models × languages" value={`${result.models.length} × ${result.languages.length}`} />
          <Stat label="cost" value={`$${result.cost_usd}`} />
        </div>
        <div className="mt-5 flex flex-wrap gap-1.5">
          {result.models.map((m: any) => (
            <span
              key={m.id}
              className="num rounded-full border px-2 py-0.5 text-[11px]"
              style={{ borderColor: 'var(--line)', color: 'var(--muted)' }}
            >
              {m.id}
            </span>
          ))}
        </div>
      </>
    )
  }

  return null
}

function Slice({
  label,
  slice,
  n,
  grid,
  unit = 'answers',
  tone,
}: {
  label: string
  slice: { languages: string[]; models: string[] }
  n: number
  grid: Grid
  unit?: string
  tone?: 'language' | 'model'
}) {
  const say = (xs: string[], total: number, noun: string) =>
    xs.length === total ? `all ${total} ${noun}` : xs.length > 4 ? `${xs.length} ${noun}` : xs.join(', ')
  return (
    <div className="text-xs" style={{ color: 'var(--faint)' }}>
      <span
        className="mr-2 rounded px-1.5 py-0.5 font-medium"
        style={{
          background: tone ? `var(--color-${tone}-soft)` : 'var(--panel-2)',
          color: tone ? `var(--color-${tone})` : 'var(--muted)',
        }}
      >
        {label}
      </span>
      <span className="num">
        {say(slice.languages, grid.languages, 'languages')} · {say(slice.models, grid.models, 'models')} ·{' '}
        {n.toLocaleString()} {unit}
      </span>
    </div>
  )
}

function ContrastRow({
  label,
  v,
  max,
  tone,
}: {
  label: string
  v: number
  max: number
  tone: 'language' | 'model'
}) {
  return (
    <div className="grid grid-cols-[14rem_1fr_4rem] items-center gap-3">
      <span className="text-xs font-medium" style={{ color: `var(--color-${tone})` }}>
        {label}
      </span>
      <Bar value={v} max={max} tone={tone} />
      <span className="num text-right text-sm">{v}</span>
    </div>
  )
}

function Bar({ value, max, tone = 'language' }: { value: number; max: number; tone?: 'language' | 'model' }) {
  return (
    <div className="h-2.5 w-full overflow-hidden rounded-full" style={{ background: 'var(--panel-2)' }}>
      <div
        className="h-full rounded-full"
        style={{ width: `${Math.max(1, (value / max) * 100)}%`, background: `var(--color-${tone})` }}
      />
    </div>
  )
}

function Head({ cols }: { cols: string[] }) {
  return (
    <tr className="text-[11px] tracking-wider uppercase" style={{ color: 'var(--faint)' }}>
      {cols.map((c, i) => (
        <th key={i} className={`pb-2 font-medium ${i === 0 ? 'text-left' : 'text-right'}`}>
          {c}
        </th>
      ))}
    </tr>
  )
}

const pct = (x: number) => `${(x * 100).toFixed(1)}%`

/** The router is asked for JSON; models sometimes wrap it in prose or a fence anyway. */
function parseRoute(text: string): { tool: string | null; args?: unknown; why?: string } | null {
  const match = text.match(/\{[\s\S]*\}/)
  if (!match) return null
  try {
    return JSON.parse(match[0])
  } catch {
    return null
  }
}
