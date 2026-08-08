import { useState } from 'react'
import { EXAMPLES, UI } from '../content/plain'
import type { Bundle } from '../lib/data'
import { dirOf, useLang } from '../lib/lang'
import { CATALOGUE, runTool } from '../lib/tools'
import { Panel } from './ui'

type Turn = { question: string; tool: string; result: unknown; answer: string | null; note?: string }

const catalogueText = CATALOGUE.map((t) => `- ${t.name} ${t.args} — ${t.use}`).join('\n')

export function Ask({ bundle }: { bundle: Bundle }) {
  const { lang } = useLang()
  const dir = dirOf(lang)
  const t = UI.ask
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const [turns, setTurns] = useState<Turn[]>([])
  const [offline, setOffline] = useState(false)

  const post = async (payload: object) => {
    const r = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ ...payload, lang }),
    })
    // 503 is the declared off switch; anything that is not JSON means there is no function here
    // at all, which is what a plain static deploy or `vite dev` looks like.
    if (r.status === 503 || !r.headers.get('content-type')?.includes('json')) {
      setOffline(true)
      return null
    }
    const json = await r.json().catch(() => ({}))
    if (!r.ok) throw new Error(json.error ?? `request failed (${r.status})`)
    return String(json.text ?? '')
  }

  /** Run a known tool directly — the path that needs no model at all. */
  const runDirect = (q: string, tool: string, args: unknown) => {
    const result = runTool(bundle, tool, args)
    setTurns((prev) => [{ question: q, tool, result, answer: null }, ...prev])
    return result
  }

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
      const answer = await post({ phase: 'narrate', question: q, tool: picked.tool, result })
      setTurns((prev) => [{ question: q, tool: picked.tool!, result, answer }, ...prev])
    } catch (e) {
      setTurns((prev) => [
        { question: q, tool: '—', result: null, answer: null, note: String(e) },
        ...prev,
      ])
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6" dir={dir}>
      <Panel title={t.title[lang]} subtitle={t.blurb[lang]}>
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
            placeholder={t.placeholder[lang]}
            className="min-w-0 flex-1 rounded-lg border px-3 py-2 text-sm"
            style={{ borderColor: 'var(--line)', background: 'var(--panel-2)', color: 'var(--text)' }}
          />
          <button
            type="submit"
            disabled={busy}
            className="rounded-lg px-4 py-2 text-sm font-medium"
            style={{ background: 'var(--color-language)', color: '#04100f', opacity: busy ? 0.6 : 1 }}
          >
            {busy ? t.thinking[lang] : t.send[lang]}
          </button>
        </form>

        {offline && (
          <p className="mt-3 text-sm" style={{ color: 'var(--color-warn)' }}>
            {t.offline[lang]}
          </p>
        )}

        <div className="mt-5">
          <div className="text-[11px] tracking-[0.14em] uppercase" style={{ color: 'var(--faint)' }}>
            {t.examples[lang]}
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {EXAMPLES.map((ex) => (
              <button
                key={ex.tool + ex.en}
                onClick={() => (offline ? runDirect(ex[lang], ex.tool, ex.args) : void ask(ex[lang]))}
                className="rounded-full border px-3 py-1 text-xs"
                style={{ borderColor: 'var(--line)', color: 'var(--muted)' }}
              >
                {ex[lang]}
              </button>
            ))}
          </div>
        </div>

        <p className="mt-5 text-xs" style={{ color: 'var(--faint)' }}>
          {t.caveat[lang]}
        </p>
      </Panel>

      {turns.map((turn, i) => (
        <Panel key={i} title={turn.question}>
          {turn.answer && <p className="text-[15px] leading-relaxed">{turn.answer}</p>}
          {turn.note && (
            <p className="text-sm" style={{ color: 'var(--color-warn)' }}>
              {turn.note}
            </p>
          )}
          {turn.result != null && (
            <details className="mt-4" dir="ltr">
              <summary className="cursor-pointer text-xs" style={{ color: 'var(--faint)' }}>
                {t.computed[lang]} — <code className="num">{turn.tool}</code>
              </summary>
              <pre
                className="num mt-2 max-h-96 overflow-auto rounded-lg p-3 text-[11px] leading-relaxed"
                style={{ background: 'var(--panel-2)', color: 'var(--muted)' }}
              >
                {JSON.stringify(turn.result, null, 2)}
              </pre>
            </details>
          )}
        </Panel>
      ))}
    </div>
  )
}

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
