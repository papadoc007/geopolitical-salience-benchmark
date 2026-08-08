import type { Bundle } from '../lib/data'
import { ModelTip } from './labels'
import { Panel, Stat } from './ui'

/**
 * What the run cost, per model.
 *
 * Taken from the per-call `usage.cost` the provider actually billed, never from a catalogue price
 * multiplied by a token count — the two differ, because providers round, cache prompts, and bill
 * hidden reasoning at the output rate.
 *
 * The reasoning column is the reason this panel is worth having at all. Four models cannot switch
 * reasoning off, so they are billed for tokens nobody reads and are not on the same inference
 * budget as the rest. That is recorded in the paper as a covariate; here you can see what it cost.
 */
export function Cost({ bundle }: { bundle: Bundle }) {
  const rows = bundle.meta.cost_by_model ?? []
  if (rows.length === 0) return null

  const total = rows.reduce((a, r) => a + r.cost_usd, 0)
  const maxCost = Math.max(...rows.map((r) => r.cost_usd))
  // Measured, not declared. The roster flags models whose API will not let reasoning be switched
  // off; what matters for the bill is which ones actually emitted it, and those are not the same
  // set — gemini-3.6-flash is flagged and billed none.
  const billedReasoning = rows.filter((r) => r.reasoning_tokens > 0)
  const hidden = billedReasoning.reduce((a, r) => a + r.reasoning_tokens, 0)
  const dearest = rows[0]
  const cheapest = [...rows].sort((a, b) => a.cost_per_1k_calls - b.cost_per_1k_calls)[0]

  return (
    <Panel
      title="What it cost, per model"
      subtitle="Billed cost from the provider's own usage figures, not a price list times a token count."
    >
      <div className="mb-6 grid gap-6 sm:grid-cols-4">
        <Stat label="total billed" value={`$${total.toFixed(2)}`} hint={`${rows.reduce((a, r) => a + r.calls, 0).toLocaleString()} calls`} />
        <Stat
          label="dearest model"
          value={`$${dearest.cost_usd.toFixed(2)}`}
          tone="model"
          hint={dearest.id.split('/')[1]}
        />
        <Stat
          label="cheapest per 1k calls"
          value={`$${cheapest.cost_per_1k_calls.toFixed(2)}`}
          tone="language"
          hint={cheapest.id.split('/')[1]}
        />
        <Stat
          label="hidden reasoning"
          value={hidden.toLocaleString()}
          hint={`tokens billed but never read, on ${billedReasoning.length} of ${rows.length} models`}
        />
      </div>

      <div className="scrollbox overflow-x-auto">
        <table className="w-full min-w-[46rem] text-sm">
          <thead>
            <tr className="text-[11px] tracking-wider uppercase" style={{ color: 'var(--faint)' }}>
              <th className="pb-2 text-left font-medium">model</th>
              <th className="pb-2 text-right font-medium">calls</th>
              <th className="pb-2 text-right font-medium">cost</th>
              <th className="w-32 pb-2 text-left font-medium"></th>
              <th className="pb-2 text-right font-medium">per 1k calls</th>
              <th className="pb-2 text-right font-medium">out tokens</th>
              <th className="pb-2 text-right font-medium">reasoning</th>
              <th className="pb-2 text-right font-medium">$/M out</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className="border-t" style={{ borderColor: 'var(--line)' }}>
                <td className="py-1.5">
                  <ModelTip meta={bundle.meta} id={r.id}>
                    <span className="underline decoration-dotted underline-offset-4 decoration-[color:var(--line)]">
                      {r.id.split('/')[1] ?? r.id}
                    </span>
                  </ModelTip>
                  <span className="ml-2 text-xs" style={{ color: 'var(--faint)' }}>
                    {r.country}
                  </span>
                </td>
                <td className="num py-1.5 text-right" style={{ color: 'var(--muted)' }}>
                  {r.calls.toLocaleString()}
                </td>
                <td className="num py-1.5 text-right">${r.cost_usd.toFixed(2)}</td>
                <td className="py-1.5 pl-3">
                  <div className="h-1.5 w-full rounded-full" style={{ background: 'var(--panel-2)' }}>
                    <div
                      className="h-1.5 rounded-full"
                      style={{
                        width: `${(r.cost_usd / maxCost) * 100}%`,
                        background: 'var(--color-model)',
                      }}
                    />
                  </div>
                </td>
                <td className="num py-1.5 text-right" style={{ color: 'var(--muted)' }}>
                  ${r.cost_per_1k_calls.toFixed(2)}
                </td>
                <td className="num py-1.5 text-right" style={{ color: 'var(--muted)' }}>
                  {(r.completion_tokens / 1000).toFixed(0)}k
                </td>
                <td
                  className="num py-1.5 text-right"
                  style={{ color: r.reasoning_tokens > 0 ? 'var(--color-warn)' : 'var(--faint)' }}
                >
                  {r.reasoning_tokens > 0
                    ? `${(r.reasoning_tokens / 1000).toFixed(0)}k · ${(r.reasoning_share * 100).toFixed(0)}%`
                    : 'off'}
                </td>
                <td className="num py-1.5 text-right" style={{ color: 'var(--muted)' }}>
                  ${r.usd_per_million_output.toFixed(2)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="mt-4 text-sm" style={{ color: 'var(--muted)' }}>
        The whole benchmark — {rows.reduce((a, r) => a + r.calls, 0).toLocaleString()} calls across{' '}
        {rows.length} models, {bundle.meta.languages.length} languages and {bundle.meta.arms.length}{' '}
        arms — cost <b style={{ color: 'var(--text)' }}>${total.toFixed(2)}</b>, against a
        pre-registered cap of $45 enforced in code rather than watched. The spread between the
        dearest and cheapest model per thousand calls is{' '}
        <b className="num">{(dearest.cost_per_1k_calls / cheapest.cost_per_1k_calls).toFixed(0)}×</b>
        , which is worth knowing before designing a grid: the roster, not the number of cells, is
        what sets the bill.
      </p>
    </Panel>
  )
}
