/**
 * One bench, one scroll.
 *
 * The predecessor was six tabs, an LLM narrator, and walls of prose. This is the same study with
 * the argument removed: the rail shows the finding because it IS the finding, the pins show what it
 * cannot carry, and the rail out goes to the code.
 *
 * Read top to bottom it is a study, not a toy: what was asked and what was predicted, how one call
 * becomes a measurement, the measurement, whether it reproduces question by question, the geography
 * underneath it, and what it cannot carry. The first pass shipped the middle two and left a reader
 * who could work the controls without ever learning the design.
 *
 * The field sits after the replication panel rather than before it, because it is the one section
 * that does NOT carry the headline: read once the finding is established, it is the map of what the
 * models actually named, which is worth its space. Read before it, it was the largest thing on the
 * page arguing for nothing.
 *
 * The mix sits directly after the field and directly before the pins, which is the only place it
 * can sit honestly: it is the field turned into a tool, so it needs the grid read first, and it is
 * the one section a reader could mistake for a forecast, so the limits must land immediately after.
 */
import { useEffect, useMemo, useState } from 'react'
import { Field } from './components/Field'
import { Limits } from './components/Limits'
import { Measure } from './components/Measure'
import { Method } from './components/Method'
import { Mix } from './components/Mix'
import { Rail } from './components/Rail'
import { Replicate } from './components/Replicate'
import { strips } from './lib/bench'
import { loadBundle, type Bundle, type Filter } from './lib/data'

const REPO = 'https://github.com/papadoc007/geopolitical-salience-benchmark'
/** The pooled primary construct the coherence gate settled on. q3 was reclassified adjacent. */
const PRIMARY = ['q1', 'q2', 'q5']

export default function App() {
  const [bundle, setBundle] = useState<Bundle | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadBundle().then(setBundle).catch((e) => setError(String(e)))
  }, [])

  const filter: Filter | null = useMemo(() => {
    if (!bundle) return null
    const idx = bundle.salience.index
    const core = idx.arms.indexOf('core')
    const coreLangs = new Set(
      bundle.meta.languages.filter((l) => l.role === 'core').map((l) => l.code),
    )
    return {
      arm: core,
      models: idx.models.map((_, i) => i),
      languages: idx.languages.flatMap((c, i) => (coreLangs.has(c) ? [i] : [])),
      questions: idx.questions.flatMap((q, i) => (PRIMARY.includes(q) ? [i] : [])),
    }
  }, [bundle])

  const cells = useMemo(
    () => (bundle && filter ? strips(bundle.salience, filter) : null),
    [bundle, filter],
  )

  if (error) return <Fail message={error} />
  if (!bundle || !filter || !cells) return <Loading />

  return (
    <div className="min-h-screen">
      <Head bundle={bundle} filter={filter} />
      <main>
        <Rail bundle={bundle} strips={cells} />
        <Method bundle={bundle} />
        <Measure strips={cells} />
        <Replicate bundle={bundle} filter={filter} />
        <Field bundle={bundle} filter={filter} />
        <Mix bundle={bundle} filter={filter} />
        <Limits />
        <Foot bundle={bundle} />
      </main>
    </div>
  )
}

function Head({ bundle, filter }: { bundle: Bundle; filter: Filter }) {
  const t = bundle.meta.totals
  // Counted from the slice actually on screen, never typed in — a hardcoded roster size drifts the
  // moment the screening gate changes its mind.
  const models = new Set(
    bundle.salience.cell_totals.filter((c) => c[0] === filter.arm).map((c) => c[1]),
  ).size
  const languages = filter.languages.length
  return (
    <header
      className="sticky top-0 z-40 border-b"
      style={{ borderColor: 'var(--line)', background: 'var(--black)' }}
    >
      <div className="mx-auto flex max-w-[92rem] items-center gap-x-6 gap-y-2 px-5 py-3 sm:px-8">
        <span className="display text-[0.95rem] tracking-[0.06em]">
          GSB
          <span className="ml-2 font-normal normal-case tracking-normal" style={{ color: 'var(--bone-faint)' }}>
            Geopolitical Salience Benchmark
          </span>
        </span>
        <span className="fig ml-auto hidden text-[0.68rem] md:inline" style={{ color: 'var(--bone-faint)' }}>
          {t.calls.toLocaleString()} calls · {models} models · {languages} languages · pre-registered
        </span>
        <a
          href={REPO}
          target="_blank"
          rel="noreferrer"
          className="pin"
          style={{ textDecoration: 'none' }}
        >
          code &amp; data
        </a>
      </div>
    </header>
  )
}

function Foot({ bundle }: { bundle: Bundle }) {
  const t = bundle.meta.totals
  return (
    <footer className="mx-auto max-w-[92rem] px-5 py-14 sm:px-8">
      <span className="label">Run it yourself</span>
      <h2 className="display mt-2 text-[clamp(1.6rem,3.4vw,2.6rem)]">
        Every number here recomputes
        <br />
        from the published data.
      </h2>

      <div
        className="fig mt-7 overflow-x-auto p-4 text-[0.78rem] leading-[1.9]"
        style={{ background: 'var(--pitch)', border: '1px solid var(--line-lit)', color: 'var(--bone-dim)' }}
      >
        <div>
          <span style={{ color: 'var(--flag)' }}>$</span> git clone {REPO.replace('https://', '')}
        </div>
        <div>
          <span style={{ color: 'var(--flag)' }}>$</span> pip install -r requirements.txt
        </div>
        <div>
          <span style={{ color: 'var(--flag)' }}>$</span> python
          experiments/geopolitical_salience/analysis.py
        </div>
        <div style={{ color: 'var(--bone-faint)' }}>
          # no API key, nothing spent — it reads the run database
        </div>
      </div>

      <div className="mt-8 grid gap-x-10 gap-y-6 sm:grid-cols-3">
        <Fact k="Calls" v={t.calls.toLocaleString()} note="0 failed" />
        <Fact k="Cost" v={`$${t.cost_usd.toFixed(2)}`} note="whole study" />
        <Fact
          k="Licence"
          v="MIT · CC BY 4.0"
          note="code · data"
        />
      </div>

      <p className="mt-10 max-w-[52rem] text-[0.82rem] leading-relaxed" style={{ color: 'var(--bone-faint)' }}>
        {bundle.meta.construct} A side project, run properly, not a paper — the claim ceiling is
        docs/LIMITATIONS.md and the public copy here is held to it.
      </p>
    </footer>
  )
}

function Fact({ k, v, note }: { k: string; v: string; note: string }) {
  return (
    <div>
      <span className="label">{k}</span>
      <div className="fig mt-1 text-2xl" style={{ color: 'var(--bone)' }}>
        {v}
      </div>
      <div className="text-[0.7rem]" style={{ color: 'var(--bone-faint)' }}>
        {note}
      </div>
    </div>
  )
}

function Loading() {
  return (
    <div className="flex min-h-screen items-center justify-center">
      <div className="text-center">
        <div className="perf-row mx-auto h-2 w-64" style={{ background: 'var(--rail)' }} />
        <span className="label mt-4 block">threading the rail</span>
      </div>
    </div>
  )
}

function Fail({ message }: { message: string }) {
  return (
    <div className="flex min-h-screen items-center justify-center px-6">
      <div className="max-w-lg">
        <span className="label" style={{ color: 'var(--flag)' }}>
          the bundle did not load
        </span>
        <p className="fig mt-3 text-sm" style={{ color: 'var(--bone-dim)' }}>
          {message}
        </p>
        <p className="mt-4 text-sm" style={{ color: 'var(--bone-faint)' }}>
          Run <span className="fig">npm run sync</span> to rebuild it from the experiment.
        </p>
      </div>
    </div>
  )
}
