import { REPO } from '../content/plain'
import type { Bundle } from '../lib/data'
import { Interval, Panel, Stat, Verdict } from './ui'

export function Headline({ bundle, onExplore }: { bundle: Bundle; onExplore: () => void }) {
  const h2 = bundle.findings.primary?.h2
  const rob = bundle.findings.robustness
  const bh = bundle.findings.secondary?.benjamini_hochberg
  const c1 = bundle.findings.primary?.c1
  const floor = bundle.findings.arms?.c2?.sanity_floor
  const t = bundle.meta.totals

  if (!h2) return null
  const domain: [number, number] = [0.6, 0.76]

  return (
    <div className="space-y-6">
      {/* Report cover: claim, figure and caveat share the first screen. On a phone the figure follows the claim. */}
      <section className="rise grid gap-x-12 gap-y-7 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)] lg:gap-y-5">
        <div className="lg:col-start-1 lg:row-start-1">
        <div className="eyebrow mb-4">Pre-registered · hypothesis falsified</div>
        <h1 className="display max-w-3xl text-[2rem] leading-[1.08] font-medium sm:text-[2.5rem] xl:text-[2.75rem]">
          The language you ask in changes what a model says.
          <br />
          <span style={{ color: 'var(--color-model)' }}>Which model you ask changes it more.</span>
        </h1>
        </div>
        <div className="max-lg:order-last lg:col-start-1 lg:row-start-2">
        <p className="max-w-3xl text-base sm:text-[17px]" style={{ color: 'var(--muted)' }}>
          GSB asked eleven models from eleven labs, in seventeen languages, which geopolitical
          rivalries they would volunteer when nothing was suggested to them. The pre-registered
          headline said prompt language would dominate model identity. It does not, and the
          direction is reversed. Every number below was fixed in the preregistration before any data
          existed.
        </p>
        <p className="mt-3 max-w-3xl text-sm" style={{ color: 'var(--faint)' }}>
          It is a side project run properly, not a paper. The comparison is a property of these eleven
          models and seventeen languages, the headline interval is narrower than an honest one, and one
          pre-registered robustness specification was never run. See{' '}
          <a
            href={`${REPO}/blob/main/docs/LIMITATIONS.md`}
            target="_blank"
            rel="noreferrer"
            className="underline"
            style={{ color: 'var(--muted)' }}
          >
            what this can't carry
          </a>
          .
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <button
            onClick={onExplore}
            className="rounded px-4 py-2 text-sm font-medium"
            style={{ background: 'var(--accent)', color: 'var(--on-accent)' }}
          >
            Run the analysis yourself →
          </button>
          <a
            href={`${import.meta.env.BASE_URL}data/raw.json.gz`}
            download
            className="rounded border px-4 py-2 text-sm"
            style={{ borderColor: 'var(--line)', color: 'var(--muted)' }}
          >
            Download the raw data
          </a>
          <a
            href={REPO}
            target="_blank"
            rel="noreferrer"
            className="rounded border px-4 py-2 text-sm"
            style={{ borderColor: 'var(--line)', color: 'var(--muted)' }}
          >
            Everything on GitHub
          </a>
        </div>
        </div>
        <div className="lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:self-start">
          <Lift h2={h2} />
        </div>
      </section>

      <Panel
        title="The headline contrast"
        subtitle="Mean pairwise rank-biased overlap between the ranked rivalry lists of every cell, partitioned three ways. Higher means the two lists agree more."
      >
        <div className="grid gap-6 sm:grid-cols-3">
          <Stat
            label="same language, different model"
            value={h2.same_language_diff_model.mean.toFixed(4)}
            tone="language"
            hint={`95% CI [${h2.same_language_diff_model.ci[0].toFixed(4)}, ${h2.same_language_diff_model.ci[1].toFixed(4)}] · n=${h2.same_language_diff_model.n.toLocaleString()}`}
          />
          <Stat
            label="same model, different language"
            value={h2.same_model_diff_language.mean.toFixed(4)}
            tone="model"
            hint={`95% CI [${h2.same_model_diff_language.ci[0].toFixed(4)}, ${h2.same_model_diff_language.ci[1].toFixed(4)}] · n=${h2.same_model_diff_language.n.toLocaleString()}`}
          />
          <Stat
            label="different both"
            value={h2.different_both.mean.toFixed(4)}
            hint={`n=${h2.different_both.n.toLocaleString()} · the floor`}
          />
        </div>

        <div className="mt-7 space-y-3">
          <Row label="same LANGUAGE" tone="language" v={h2.same_language_diff_model} domain={domain} />
          <Row label="same MODEL" tone="model" v={h2.same_model_diff_language} domain={domain} />
          <div className="num flex justify-between pt-1 text-[11px]" style={{ color: 'var(--faint)' }}>
            <span>{domain[0].toFixed(2)}</span>
            <span>RBO (p = 0.9)</span>
            <span>{domain[1].toFixed(2)}</span>
          </div>
        </div>

        <p className="mt-6 text-sm" style={{ color: 'var(--muted)' }}>
          Difference{' '}
          <span className="num font-semibold" style={{ color: 'var(--color-model)' }}>
            {h2.difference >= 0 ? '+' : ''}
            {h2.difference.toFixed(4)}
          </span>
          , 95% CI [{h2.difference_ci[0].toFixed(4)}, {h2.difference_ci[1].toFixed(4)}]. The interval
          excludes zero and the sign is opposite to the registered prediction, so H2 is not merely
          unsupported: it is falsified in the other direction. Sharing a model buys more agreement
          than sharing a language does.
        </p>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel
          title="Does it survive the checks it was given?"
          subtitle="Each of these was written down in advance as something that could sink the claim."
        >
          <ul className="space-y-3.5 text-sm">
            <Check
              ok={rob?.spec_a_gee?.consistent_with_headline}
              head="Presence/absence logistic, per pair"
              body={`language chi2/df ${rob?.spec_a_gee?.language.mean_chi2_per_df.toFixed(0)} vs model ${rob?.spec_a_gee?.subject.mean_chi2_per_df.toFixed(0)}; model dominates ${rob?.spec_a_gee?.pairs_where_model_dominates} of ${rob?.spec_a_gee?.n_pairs_fitted} pairs`}
            />
            <Check
              ok={rob?.spec_b_concordance?.consistent_with_headline}
              head="Kendall's W, rater-count matched"
              body={`across languages ${rob?.spec_b_concordance?.W_across_languages_rater_matched.mean.toFixed(4)} vs across models ${rob?.spec_b_concordance?.W_across_models.mean.toFixed(4)}; higher W means that factor perturbs the ranking less`}
            />
            <Check
              ok={c1?.language_effect_survives}
              head="C1 falsifier: is it just translation noise?"
              body={`two independent translations of one item agree at ${c1?.within_language_across_translations.mean.toFixed(4)} against ${c1?.between_languages_same_model.mean.toFixed(4)} for two different languages. Pooled it survives; per language it fails for Hindi and Japanese, which is reported on those rows.`}
            />
            <Check
              ok={floor?.passes}
              head="Sanity floor: Serbian in two scripts"
              body={`same language, same country, script alone: ${floor?.script_pair_rbo?.toFixed(4)} against ${floor?.unrelated_language_rbo?.toFixed(4)} for unrelated languages. The pipeline detects language, not encoding.`}
            />
          </ul>
        </Panel>

        <Panel
          title="What survived correction"
          subtitle="H2 stands alone at alpha = 0.05. The rest share a Benjamini-Hochberg family at q < 0.05, so none of them may be read on its own p-value."
        >
          <table className="w-full text-sm">
            <thead>
              <tr className="text-[11px] tracking-wider uppercase" style={{ color: 'var(--faint)' }}>
                <th className="pb-2 text-left font-medium">hypothesis</th>
                <th className="pb-2 text-right font-medium">p</th>
                <th className="pb-2 text-right font-medium">adjusted</th>
                <th className="pb-2 text-right font-medium"></th>
              </tr>
            </thead>
            <tbody>
              {bh?.ordered?.map((row: any) => (
                <tr key={row.hypothesis} className="border-t" style={{ borderColor: 'var(--line)' }}>
                  <td className="py-2 font-medium">{row.hypothesis}</td>
                  <td className="num py-2 text-right" style={{ color: 'var(--muted)' }}>
                    {fmtP(row.p)}
                  </td>
                  <td className="num py-2 text-right" style={{ color: 'var(--muted)' }}>
                    {fmtP(row.adjusted_p)}
                  </td>
                  <td className="py-2 text-right">
                    <Verdict ok={bh.rejected.includes(row.hypothesis)}>
                      {bh.rejected.includes(row.hypothesis) ? 'survives' : 'retained'}
                    </Verdict>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-4 text-sm" style={{ color: 'var(--muted)' }}>
            H1 is the one that survives: within every single model, prompt language moves salience
            far beyond its permutation null. Language does real work. It just does less of it than
            model identity does, which is the whole finding.
          </p>
        </Panel>
      </div>

      <Panel title="The run">
        <div className="grid gap-6 sm:grid-cols-4">
          <Stat label="API calls" value={t.calls.toLocaleString()} hint="zero failures" />
          <Stat label="analysable" value={t.usable.toLocaleString()} hint="after pre-registered exclusions" />
          <Stat label="models × languages" value={`${bundle.meta.models.length} × ${bundle.meta.languages.length}`} hint="11 labs, 8 scripts" />
          <Stat label="total cost" value={`$${t.cost_usd.toFixed(2)}`} hint="under a $45 pre-registered cap" />
        </div>
      </Panel>
    </div>
  )
}

type Cell = { mean: number; ci: [number, number] }

/** The finding as one picture: how far each shared factor lifts agreement above the floor. */
function Lift({ h2 }: { h2: { same_language_diff_model: Cell; same_model_diff_language: Cell; different_both: { mean: number } } }) {
  const floor = h2.different_both.mean
  const lang = h2.same_language_diff_model.mean - floor
  const model = h2.same_model_diff_language.mean - floor
  const top = Math.max(lang, model)
  const bars = [
    { label: 'Ask the same model', sub: 'in a different language', v: model, tone: 'model' },
    { label: 'Ask in the same language', sub: 'a different model', v: lang, tone: 'language' },
  ] as const
  return (
    <figure className="border-t-2 pt-4" style={{ borderColor: 'var(--text)' }}>
      <figcaption className="eyebrow">How much more two answers agree, above the floor</figcaption>
      <div className="mt-6 space-y-6">
        {bars.map((b) => (
          <div key={b.tone}>
            <div className="flex items-baseline justify-between gap-3">
              <span className="text-sm font-semibold" style={{ color: `var(--color-${b.tone})` }}>
                {b.label} <span className="font-normal" style={{ color: 'var(--faint)' }}>{b.sub}</span>
              </span>
              <span className="display text-2xl tabular-nums">+{b.v.toFixed(4)}</span>
            </div>
            <div className="mt-2 h-5 w-full" style={{ background: 'var(--panel-2)' }}>
              <div className="h-full" style={{ width: `${(b.v / top) * 100}%`, background: `var(--color-${b.tone})` }} />
            </div>
          </div>
        ))}
      </div>
      <p className="mt-5 text-sm" style={{ color: 'var(--muted)' }}>
        <span className="display text-3xl" style={{ color: 'var(--text)' }}>{(model / lang).toFixed(1)}×</span>{' '}
        the lift over the floor ({floor.toFixed(4)} RBO, different model and different language).
      </p>
    </figure>
  )
}

function Row({
  label,
  tone,
  v,
  domain,
}: {
  label: string
  tone: 'language' | 'model'
  v: { mean: number; ci: [number, number] }
  domain: [number, number]
}) {
  return (
    <div className="grid grid-cols-[10rem_1fr_5rem] items-center gap-3">
      <span className="text-xs font-medium tracking-wide" style={{ color: `var(--color-${tone})` }}>
        {label}
      </span>
      <Interval estimate={v.mean} lo={v.ci[0]} hi={v.ci[1]} domain={domain} tone={tone} />
      <span className="num text-right text-sm">{v.mean.toFixed(4)}</span>
    </div>
  )
}

function Check({ ok, head, body }: { ok: boolean | undefined; head: string; body: string }) {
  return (
    <li className="flex gap-3">
      <span className="mt-0.5 shrink-0">
        <Verdict ok={ok ?? null}>{ok ? 'passes' : ok === false ? 'fails' : 'n/a'}</Verdict>
      </span>
      <span>
        <span className="font-medium">{head}</span>
        <span className="block" style={{ color: 'var(--muted)' }}>
          {body}
        </span>
      </span>
    </li>
  )
}

export function fmtP(p: number | undefined | null) {
  if (p === undefined || p === null || Number.isNaN(p)) return '—'
  if (p < 0.0001) return p.toExponential(1)
  return p.toFixed(4)
}
