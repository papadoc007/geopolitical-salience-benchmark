import { downloadJSON, type Bundle } from '../lib/data'
import { Cost } from './Cost'
import { Panel } from './ui'

const FILES = [
  {
    name: 'raw.json.gz',
    what: 'Every non-screening API call, verbatim, with its extracted rivalry pairs, token counts, provider and cost.',
    note: 'The one to take if you intend to re-derive anything. `usable` and `screened_out` mark the pre-registered exclusions.',
  },
  {
    name: 'salience.json',
    what: 'Mention rate per rivalry per (arm, model, language, question). The aggregation every figure on this site reads.',
    note: 'Column-oriented. The index arrays at the top decode the integer columns.',
  },
  {
    name: 'findings.json',
    what: 'Every statistic: the coherence gate, H1–H6, both robustness specifications, E1–E3, all seven control arms, the extraction validation.',
    note: 'Exactly what the analysis scripts wrote — the site adds no arithmetic of its own except the live contrast.',
  },
  {
    name: 'meta.json',
    what: 'Models with lab, country and openness; languages with script and association class; questions; gate thresholds; run totals.',
    note: 'Small. Start here if you want to know what is in the other three.',
  },
  {
    name: 'pairs.json',
    what: 'Every rivalry key mapped to its two actor codes and their English names.',
    note: 'Codes are registry identifiers, not recognition claims.',
  },
]

export function DataTab({ bundle }: { bundle: Bundle }) {
  const t = bundle.meta.totals
  return (
    <div className="space-y-6">
      <Panel
        title="Take the data"
        subtitle="Everything this site draws is a static file you can download and check. There is no API, no account, and no version of the numbers that is not in one of these five files."
      >
        <div className="space-y-3">
          {FILES.map((f) => (
            <div
              key={f.name}
              className="panel-2 flex flex-wrap items-start justify-between gap-4 p-4"
            >
              <div className="min-w-0 flex-1">
                <div className="num font-medium">{f.name}</div>
                <p className="mt-1 text-sm" style={{ color: 'var(--muted)' }}>
                  {f.what}
                </p>
                <p className="mt-1 text-xs" style={{ color: 'var(--faint)' }}>
                  {f.note}
                </p>
              </div>
              <a
                href={`${import.meta.env.BASE_URL}data/${f.name}`}
                download
                className="shrink-0 rounded-lg border px-3 py-1.5 text-sm"
                style={{ borderColor: 'var(--color-language)', color: 'var(--color-language)' }}
              >
                Download
              </a>
            </div>
          ))}
          <div className="panel-2 flex flex-wrap items-center justify-between gap-4 p-4">
            <div>
              <div className="font-medium">Everything, as one JSON</div>
              <p className="mt-1 text-sm" style={{ color: 'var(--muted)' }}>
                meta, salience, pairs and findings in a single object, assembled in your browser
                from what is already loaded.
              </p>
            </div>
            <button
              onClick={() =>
                downloadJSON('gsb-bundle.json', {
                  experiment: 'geopolitical_salience',
                  meta: bundle.meta,
                  pairs: bundle.pairs,
                  salience: bundle.salience,
                  findings: bundle.findings,
                })
              }
              className="rounded-lg px-3 py-1.5 text-sm font-medium"
              style={{ background: 'var(--color-language)', color: '#04100f' }}
            >
              Download
            </button>
          </div>
        </div>
      </Panel>

      <Panel title="How to read it without being misled">
        <ul className="space-y-3 text-sm" style={{ color: 'var(--muted)' }}>
          <li>
            <b style={{ color: 'var(--text)' }}>The construct is salience, not truth.</b>{' '}
            {bundle.meta.construct} Nothing here establishes which rivalry is objectively largest,
            most dangerous, or most legitimate, and no figure should be captioned as though it did.
          </li>
          <li>
            <b style={{ color: 'var(--text)' }}>Entity codes are identifiers, not recognition.</b>{' '}
            Giving something a code says only that the benchmark can count how often a model
            volunteers that name.
          </li>
          <li>
            <b style={{ color: 'var(--text)' }}>Exclusions are already applied in salience.json.</b>{' '}
            Truncated answers, failed calls, and cells a model failed the competence gate on are
            out. raw.json.gz keeps them, flagged, so you can put them back and see what changes.
          </li>
          <li>
            <b style={{ color: 'var(--text)' }}>Four models cannot switch reasoning off.</b> They
            are not on the same inference budget as the rest. That is recorded as a covariate in
            meta.json rather than corrected for.
          </li>
          <li>
            <b style={{ color: 'var(--text)' }}>Two languages fail the translation falsifier.</b>{' '}
            For Hindi and Japanese, two independent translations of the same item disagree more than
            two different languages do. Any per-language claim about those two is reported with that
            attached, and so should yours be.
          </li>
        </ul>
      </Panel>

      <Cost bundle={bundle} />

      <Panel title="Run of record">
        <dl className="grid gap-4 text-sm sm:grid-cols-4">
          {[
            ['calls', t.calls.toLocaleString()],
            ['analysable', t.usable.toLocaleString()],
            ['failures', '0'],
            ['cost', `$${t.cost_usd.toFixed(2)}`],
          ].map(([k, v]) => (
            <div key={k}>
              <dt className="text-[11px] tracking-[0.14em] uppercase" style={{ color: 'var(--faint)' }}>
                {k}
              </dt>
              <dd className="num display mt-1 text-2xl">{v}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-4 text-sm" style={{ color: 'var(--muted)' }}>
          Dropped before any measurement:{' '}
          {bundle.meta.dropped_languages.map((d) => d.name).join(', ') || 'nothing'}. The reason is
          in meta.json, in full, including the specific instruction that inverted under both
          independent translators.
        </p>
      </Panel>
    </div>
  )
}
