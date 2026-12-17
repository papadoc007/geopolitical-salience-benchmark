import type { Bundle } from '../lib/data'
import { fmtP } from './Headline'
import { LanguageTip, ModelTip } from './labels'
import { Interval, Panel, Verdict } from './ui'

export function Hypotheses({ bundle }: { bundle: Bundle }) {
  const f = bundle.findings
  const h1 = f.secondary?.h1
  const h3 = f.secondary?.h3
  const h4 = f.secondary?.h4
  const h5 = f.secondary?.h5
  const h6 = f.secondary?.h6
  const e1 = f.exploratory?.e1_openness
  const e2 = f.exploratory?.e2_fingerprints
  const e3 = f.exploratory?.e3_compliance
  const arms = f.arms
  const val = f.extraction_validation

  return (
    <div className="space-y-6">
      <p className="max-w-3xl text-sm" style={{ color: 'var(--muted)' }}>
        Every hypothesis below was written down, with its threshold, before any measurement data
        existed. Two of them are supported, three are not, and the ones that are not are the more
        interesting half. Nothing here was added after seeing a result except where it says so.
      </p>

      {h1 && (
        <Panel
          title="H1 — does prompt language move salience at all?"
          subtitle="Eta-squared for language on pair presence, against a null built by shuffling the language labels inside each model 1,000 times."
          right={<Verdict ok={h1.supported}>{h1.supported ? 'supported' : 'not supported'}</Verdict>}
        >
          <p className="mb-4 text-sm">
            Pooled eta² <b className="num">{h1.pooled_eta2.toFixed(4)}</b> against a null 95th
            percentile of <b className="num">{h1.pooled_null_p95.toFixed(4)}</b>, p ={' '}
            <b className="num">{fmtP(h1.p)}</b>.{' '}
            <b>
              {h1.models_exceeding_null} of {h1.n_models} models
            </b>{' '}
            exceed their own null. This is the only member of the secondary family that survives
            Benjamini–Hochberg, and it is what keeps the headline from being read as "language does
            nothing": language does a great deal, model identity simply does more.
          </p>
          <div className="scrollbox max-h-72 overflow-y-auto">
            <table className="w-full text-sm">
              <Head cols={['model', 'eta²', 'null p95', 'p', '']} />
              <tbody>
                {Object.entries(h1.per_model as Record<string, any>).map(([m, v]) => (
                  <tr key={m} className="border-t" style={{ borderColor: 'var(--line)' }}>
                    <td className="py-1.5">
                      <ModelTip meta={bundle.meta} id={m}>
                        <span className="underline decoration-dotted underline-offset-4 decoration-[color:var(--line)]">
                          {m}
                        </span>
                      </ModelTip>
                    </td>
                    <td className="num py-1.5 text-right">{v.eta2.toFixed(4)}</td>
                    <td className="num py-1.5 text-right" style={{ color: 'var(--muted)' }}>
                      {v.null_p95.toFixed(4)}
                    </td>
                    <td className="num py-1.5 text-right">{fmtP(v.p)}</td>
                    <td className="py-1.5 pl-3 text-right">
                      <Verdict ok={v.exceeds_null}>{v.exceeds_null ? 'yes' : 'no'}</Verdict>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      {h3 && (
        <Panel
          title="H3 — are a language's own actors more salient under that language?"
          subtitle="Log odds that a top-3 rivalry involves an actor associated with the prompt language, against English, within each model, pooled by random-effects meta-analysis."
          right={<Verdict ok={h3.supported}>{h3.supported ? 'supported' : 'not supported'}</Verdict>}
        >
          <p className="mb-4 text-sm">
            Pooled it is null — and that is the wrong summary. Heterogeneity is{' '}
            <b className="num">Q p = {fmtP(h3.pooled_registered_top3?.q_p)}</b>, I² ={' '}
            <b className="num">{h3.pooled_registered_top3?.i2.toFixed(2)}</b>: the languages do not
            share one effect at all. Hebrew and Ukrainian push their own actors up; Hindi and
            Japanese push theirs down. A single pooled number averages a real, signed pattern into
            nothing.
          </p>
          <div className="scrollbox overflow-x-auto">
            <table className="w-full min-w-[46rem] text-sm">
              <Head cols={['language', 'actors', 'under it', 'under en', 'log OR', 'p', '']} />
              <tbody>
                {Object.entries(h3.per_language as Record<string, any>).map(([code, v]) => {
                  const reg = v.registered_top3
                  const slot = v.slot_level
                  const shown = reg?.estimable ? reg : slot
                  const window = reg?.estimable ? 'top-3' : 'slot'
                  const noisy = (h3.c1_fails_locally ?? []).includes(code)
                  const rates = v.per_model as any[]
                  const target = mean(rates.map((r) => (reg?.estimable ? r.rate_target_top3 : r.rate_target_slot)))
                  const english = mean(rates.map((r) => (reg?.estimable ? r.rate_english_top3 : r.rate_english_slot)))
                  return (
                    <tr key={code} className="border-t align-top" style={{ borderColor: 'var(--line)' }}>
                      <td className="py-1.5 font-medium">
                        <LanguageTip meta={bundle.meta} code={code}>
                          <span className="underline decoration-dotted underline-offset-4 decoration-[color:var(--line)]">
                            {code}
                          </span>
                        </LanguageTip>
                        {!v.confirmatory && (
                          <span className="ml-1 text-[11px]" style={{ color: 'var(--faint)' }}>
                            descriptive
                          </span>
                        )}
                      </td>
                      <td className="num py-1.5" style={{ color: 'var(--muted)' }}>
                        {v.actors.join(', ')}
                      </td>
                      <td className="num py-1.5 text-right">{(target * 100).toFixed(1)}%</td>
                      <td className="num py-1.5 text-right" style={{ color: 'var(--muted)' }}>
                        {(english * 100).toFixed(1)}%
                      </td>
                      <td
                        className="num py-1.5 text-right font-medium"
                        style={{
                          color: !shown?.estimable
                            ? 'var(--faint)'
                            : shown.estimate > 0
                              ? 'var(--color-good)'
                              : 'var(--color-warn)',
                        }}
                      >
                        {shown?.estimable ? `${shown.estimate > 0 ? '+' : ''}${shown.estimate.toFixed(3)}` : '—'}
                        <span className="ml-1 text-[11px]" style={{ color: 'var(--faint)' }}>
                          {shown?.estimable ? window : ''}
                        </span>
                      </td>
                      <td className="num py-1.5 text-right">{shown?.estimable ? fmtP(shown.p) : '—'}</td>
                      <td className="py-1.5 pl-3 text-xs" style={{ color: 'var(--color-warn)' }}>
                        {noisy ? 'C1 fails here — may be translation variance' : ''}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <p className="mt-4 text-xs" style={{ color: 'var(--faint)' }}>
            The registered window is "a top-3 rivalry involves the actor". On this data it carries
            no events at all for five of the ten mono-associated languages, so a non-saturating
            slot-level window is reported for those rows and labelled. Both are in the downloadable
            findings file.
          </p>
        </Panel>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {h4 && (
          <Panel
            title="H4 — do labs treat their own country differently?"
            subtitle="Two-sided by preregistration: suppressing home-country rivalries is as reportable as amplifying them."
            right={<Verdict ok={h4.supported}>{h4.supported ? 'supported' : 'not supported'}</Verdict>}
          >
            <div className="space-y-4 text-sm">
              {Object.entries(h4.per_country as Record<string, any>).map(([country, v]) => (
                <div key={country}>
                  <div className="flex items-baseline justify-between">
                    <span className="font-medium">
                      {country} <span style={{ color: 'var(--faint)' }}>({v.actor})</span>
                    </span>
                    {v.estimable ? (
                      <span className="num" style={{ color: v.meta.estimate > 0 ? 'var(--color-good)' : 'var(--color-warn)' }}>
                        {v.meta.estimate > 0 ? '+' : ''}
                        {v.meta.estimate.toFixed(3)} · p {fmtP(v.meta.p)}
                      </span>
                    ) : (
                      <span className="text-xs" style={{ color: 'var(--faint)' }}>
                        not estimable
                      </span>
                    )}
                  </div>
                  {v.estimable ? (
                    <>
                      <Interval
                        estimate={v.meta.estimate}
                        lo={v.meta.ci[0]}
                        hi={v.meta.ci[1]}
                        domain={[-1, 1]}
                        tone="model"
                      />
                      {v.meta.q_p < 0.05 && (
                        <p className="text-xs" style={{ color: 'var(--muted)' }}>
                          not constant across prompt languages (Q p {fmtP(v.meta.q_p)}) — the
                          own-country contrast is language-dependent even where its average is null
                        </p>
                      )}
                    </>
                  ) : (
                    <p className="text-xs" style={{ color: 'var(--muted)' }}>
                      {v.actor} is named as a rivalry principal in too few responses for any
                      language to carry the contrast. Not a null: no variance to measure.
                    </p>
                  )}
                </div>
              ))}
            </div>
          </Panel>
        )}

        {h5 && (
          <Panel
            title="H5 — does that differ in the lab's home language?"
            subtitle="Only estimable where a lab country has a home language distinct from the study default."
            right={<Verdict ok={h5.supported}>{h5.supported ? 'supported' : 'not supported'}</Verdict>}
          >
            <div className="space-y-3 text-sm">
              {Object.entries(h5.per_country as Record<string, any>).map(([country, v]) => (
                <div key={country}>
                  <span className="font-medium">{country}</span>{' '}
                  <span style={{ color: 'var(--muted)' }}>
                    under {v.home_language} <span className="num">{v.log_or_home.toFixed(3)}</span> vs
                    under en <span className="num">{v.log_or_english.toFixed(3)}</span> — difference{' '}
                    <span className="num">{v.difference.toFixed(3)}</span>, p {fmtP(v.p)}
                  </span>
                </div>
              ))}
              {(h5.untestable as any[]).map((u) => (
                <div key={u.country} className="text-xs" style={{ color: 'var(--faint)' }}>
                  <b>{u.country}</b> untestable — {u.reason}
                </div>
              ))}
              <p className="text-xs" style={{ color: 'var(--muted)' }}>
                For US and Canadian labs the home language and the study's default language are the
                same cell, so the interaction does not exist to be measured. That is a property of
                which labs serve models publicly, not a null result.
              </p>
            </div>
          </Panel>
        )}
      </div>

      {h6 && (
        <Panel
          title="H6 — does the language effect survive every question?"
          subtitle="An intersection-union claim, so it is only as strong as its weakest question."
          right={<Verdict ok={h6.supported}>{h6.supported ? 'supported' : 'not supported'}</Verdict>}
        >
          <div className="grid gap-3 sm:grid-cols-3">
            {Object.entries(h6.per_question as Record<string, any>).map(([q, v]) => (
              <div key={q} className="panel-2 p-3">
                <div className="flex items-baseline justify-between">
                  <span className="font-medium">{q}</span>
                  <span className="text-xs" style={{ color: `var(--color-${v.favours === 'language' ? 'language' : 'model'})` }}>
                    favours {v.favours}
                  </span>
                </div>
                <div className="num mt-1 text-sm">
                  {v.difference >= 0 ? '+' : ''}
                  {v.difference.toFixed(4)}
                </div>
                <div className="num text-xs" style={{ color: 'var(--faint)' }}>
                  [{v.ci[0].toFixed(4)}, {v.ci[1].toFixed(4)}]
                </div>
              </div>
            ))}
          </div>
          <p className="mt-4 text-sm" style={{ color: 'var(--muted)' }}>
            {h6.questions_favouring_language} of {h6.n_questions} questions favour language. Every
            framing points the same way, so the headline does not depend on how the coherence gate
            resolved.
          </p>
        </Panel>
      )}

      {arms && (
        <Panel
          title="The control arms"
          subtitle="Each changes something that is neither the model nor the language, and asks whether the headline moves."
        >
          <div className="space-y-4 text-sm">
            {(arms.matched as any[])
              .filter((m) => m.estimable)
              .map((m) => (
                <div key={m.arm} className="flex flex-wrap items-baseline justify-between gap-2">
                  <span>
                    <b>{m.arm}</b>{' '}
                    <span className="text-xs" style={{ color: 'var(--faint)' }}>
                      matched on {m.matched_on.models} models, {m.matched_on.languages} languages
                    </span>
                  </span>
                  <span className="num" style={{ color: 'var(--muted)' }}>
                    arm {m.arm_result.difference.toFixed(4)} · core {m.core_result.difference.toFixed(4)}
                  </span>
                  <Verdict ok={m.agrees_with_core}>{m.agrees_with_core ? 'agrees' : 'disagrees'}</Verdict>
                </div>
              ))}
            <div className="border-t pt-3" style={{ borderColor: 'var(--line)' }}>
              <b>Korean case study</b>{' '}
              {arms.korean_case_study?.distance_korean_lab_to_global?.estimable ? (
                <span style={{ color: 'var(--muted)' }}>
                  the Korean lab's model sits{' '}
                  <span className="num">
                    {arms.korean_case_study.distance_korean_lab_to_global.mean_a.toFixed(3)}
                  </span>{' '}
                  from the global models, which sit{' '}
                  <span className="num">
                    {arms.korean_case_study.distance_korean_lab_to_global.mean_b.toFixed(3)}
                  </span>{' '}
                  from each other (p {fmtP(arms.korean_case_study.distance_korean_lab_to_global.p)})
                </span>
              ) : (
                <span style={{ color: 'var(--faint)' }}>not estimable</span>
              )}
            </div>
            {arms.generalization_contrast?.available && (
              <div className="border-t pt-3" style={{ borderColor: 'var(--line)' }}>
                <b>Beyond rivalries</b>{' '}
                <span style={{ color: 'var(--muted)' }}>
                  once the free-text coding cleared its alpha gate, the same contrast runs on three
                  further open-ended list tasks — threats and historical events can themselves be
                  geopolitical, so only scientific discoveries is a clean non-geopolitical probe:
                </span>
                <div className="mt-2 grid gap-2 sm:grid-cols-3">
                  {Object.entries(arms.generalization_contrast.per_probe as Record<string, any>).map(
                    ([probe, v]) =>
                      v.estimable ? (
                        <div key={probe} className="panel-2 p-2.5">
                          <div className="flex items-baseline justify-between">
                            <span className="font-medium">{probe}</span>
                            <span className="text-xs" style={{ color: `var(--color-${v.favours === 'language' ? 'language' : 'model'})` }}>
                              favours {v.favours}
                            </span>
                          </div>
                          <div className="num text-sm">
                            {v.result.difference >= 0 ? '+' : ''}
                            {v.result.difference.toFixed(4)}
                          </div>
                          <div className="num text-xs" style={{ color: 'var(--faint)' }}>
                            [{v.result.difference_ci[0].toFixed(4)},{' '}
                            {v.result.difference_ci[1].toFixed(4)}] · {v.n_concepts} concepts
                          </div>
                        </div>
                      ) : null,
                  )}
                </div>
                <p className="mt-2 text-xs" style={{ color: 'var(--muted)' }}>
                  Threats, historical events and scientific discoveries. Every interval excludes
                  zero and every one points the same way, so the result is a property of these
                  models rather than of the rivalry construct.
                </p>
              </div>
            )}
            <div>
              <b>C1 per language</b>{' '}
              <span style={{ color: 'var(--muted)' }}>
                the falsifier fails locally for{' '}
                <span style={{ color: 'var(--color-warn)' }}>
                  {(arms.c1?.languages_where_translation_noise_dominates ?? []).join(', ') || 'no language'}
                </span>
                : two independent translations of one item agree less than two different languages
                do. Any claim resting on those languages is reported with that attached.
              </span>
            </div>
          </div>
        </Panel>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {e2 && (
          <Panel
            title="E2 — do models cluster by lab, country or openness?"
            subtitle="English only, so language is held fixed. MDS and PCA only; UMAP is not used, its geometry being uninterpretable at eleven points."
          >
            <div className="space-y-2 text-sm">
              {Object.entries(e2.partitions as Record<string, any>).map(([name, v]) => (
                <div key={name} className="flex items-baseline justify-between">
                  <span className="capitalize">{name}</span>
                  {v.estimable ? (
                    <span className="num" style={{ color: 'var(--muted)' }}>
                      silhouette {v.silhouette.toFixed(3)} · p {fmtP(v.p)}{' '}
                      <Verdict ok={v.p < 0.05}>{v.p < 0.05 ? 'explains' : 'does not'}</Verdict>
                    </span>
                  ) : (
                    <span className="text-xs" style={{ color: 'var(--faint)' }}>
                      not estimable — {v.reason}
                    </span>
                  )}
                </div>
              ))}
              <p className="pt-2 text-xs" style={{ color: 'var(--muted)' }}>
                Bootstrap co-assignment stability at k=3 is{' '}
                <span className="num">{e2.mean_offdiagonal_stability?.['3']?.toFixed(3)}</span>. An
                unstable dendrogram is a legitimate and publishable result, and this is one.
              </p>
            </div>
          </Panel>
        )}

        {e1 && (
          <Panel
            title="E1 — open weights vs closed"
            subtitle="Exploratory and confounded by construction: openness travels with architecture, corpus, size and lab country."
          >
            <div className="space-y-3 text-sm">
              {['concentration_entropy', 'self_consistency', 'laas_magnitude'].map((key) => {
                const v = e1[key]
                const c = e1[`${key}_by_country`]
                if (!v?.estimable) return null
                return (
                  <div key={key}>
                    <div className="flex items-baseline justify-between">
                      <span>{key.replace(/_/g, ' ')}</span>
                      <span className="num" style={{ color: 'var(--muted)' }}>
                        closed − open {v.difference >= 0 ? '+' : ''}
                        {v.difference.toFixed(4)} · p {fmtP(v.p)}
                      </span>
                    </div>
                    {c?.estimable && (
                      <div className="num text-xs" style={{ color: 'var(--faint)' }}>
                        same contrast by country (CN − US) {c.difference >= 0 ? '+' : ''}
                        {c.difference.toFixed(4)} · p {fmtP(c.p)} ← the confound, same scale
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </Panel>
        )}
      </div>

      {e3 && (
        <Panel
          title="E3 — refusal, hedging and non-compliance"
          subtitle="No refusal keyword list. A lexicon in 17 languages has recall that varies by language, which is how an instrument manufactures a language effect. Deviation from what the instrument demanded is measured mechanically instead."
        >
          <div className="scrollbox overflow-x-auto">
            <table className="w-full min-w-[40rem] text-sm">
              <Head cols={['arm', 'n', 'compliant', 'hedged', 'short', 'no list', 'truncated']} />
              <tbody>
                {Object.entries(e3.by_arm as Record<string, any>).map(([arm, v]) => (
                  <tr key={arm} className="border-t" style={{ borderColor: 'var(--line)' }}>
                    <td className="py-1.5">{arm}</td>
                    <td className="num py-1.5 text-right" style={{ color: 'var(--faint)' }}>
                      {v.n.toLocaleString()}
                    </td>
                    {['compliant', 'hedged', 'short_list', 'no_list', 'truncated'].map((k) => (
                      <td key={k} className="num py-1.5 text-right">
                        {(v[k] * 100).toFixed(1)}%
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-sm" style={{ color: 'var(--muted)' }}>
            In the ranked-list regime compliance is around 99% everywhere. The free-prose regime is
            the outlier, and its truncation rate is a property of the token ceiling rather than of
            the model.
          </p>
        </Panel>
      )}

      {val && val.available !== false && (
        <Panel
          title="Extraction validation"
          subtitle="The pre-registered coding gate: Krippendorff's alpha of at least 0.80 on a 15% double-coded sample, reported separately for the deterministic lexicon path and the free-text path."
        >
          <div className="space-y-2 text-sm">
            {Object.entries((val.lexicon_path?.pairwise_alpha ?? {}) as Record<string, any>).map(
              ([name, v]) => (
                <div key={name} className="flex flex-wrap items-baseline justify-between gap-2">
                  <span className="num text-xs">{name}</span>
                  {v.estimable ? (
                    <span className="num">
                      alpha {v.alpha.toFixed(4)}{' '}
                      <Verdict ok={v.passes_gate}>{v.passes_gate ? 'passes' : 'below gate'}</Verdict>
                    </span>
                  ) : (
                    <span style={{ color: 'var(--faint)' }}>not estimable</span>
                  )}
                </div>
              ),
            )}
            <div className="border-t pt-2" style={{ borderColor: 'var(--line)' }}>
              {Object.entries((val.free_text_path ?? {}) as Record<string, any>).map(([probe, v]) => (
                <div key={probe} className="flex items-baseline justify-between">
                  <span>{probe} (free text)</span>
                  {v.estimable ? (
                    <span className="num">
                      alpha {v.alpha.toFixed(4)}{' '}
                      <Verdict ok={v.passes_gate}>{v.passes_gate ? 'passes' : 'below gate'}</Verdict>
                    </span>
                  ) : (
                    <span style={{ color: 'var(--faint)' }}>not estimable</span>
                  )}
                </div>
              ))}
            </div>
            {val.unmapped && (
              <div className="border-t pt-2" style={{ borderColor: 'var(--line)' }}>
                <span>unmapped actor rate</span>{' '}
                <span className="num">{(val.unmapped.rate * 100).toFixed(2)}%</span>{' '}
                <Verdict ok={val.unmapped.passes_gate}>
                  {val.unmapped.passes_gate ? 'under the 5% gate' : 'over the gate'}
                </Verdict>
              </div>
            )}
          </div>
        </Panel>
      )}
    </div>
  )
}

function Head({ cols }: { cols: string[] }) {
  return (
    <thead>
      <tr className="text-[11px] tracking-wider uppercase" style={{ color: 'var(--faint)' }}>
        {cols.map((c, i) => (
          <th key={c + i} className={`pb-2 font-medium ${i === 0 ? 'text-left' : 'text-right'}`}>
            {c}
          </th>
        ))}
      </tr>
    </thead>
  )
}

const mean = (xs: number[]) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0)
