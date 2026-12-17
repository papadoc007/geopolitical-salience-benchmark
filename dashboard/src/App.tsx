import { useEffect, useState } from 'react'
import { loadBundle, type Bundle } from './lib/data'
import { DataTab } from './components/DataTab'
import { Explorer } from './components/Explorer'
import { Headline } from './components/Headline'
import { Hypotheses } from './components/Hypotheses'
import { Mix } from './components/Mix'
import { Plain } from './components/Plain'
import { Responses } from './components/Responses'
import { REPO, SUBS_LABEL, TABS_LABEL } from './content/plain'

const TABS = ['finding', 'explore', 'data'] as const
// Explore holds three views; each keeps its own hash so old links still land.
const SUBS = ['explore', 'mix', 'responses'] as const
const VIEWS = ['finding', 'explore', 'mix', 'responses', 'data'] as const

type TabId = (typeof VIEWS)[number]

export default function App() {
  const [bundle, setBundle] = useState<Bundle | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [tab, setTab] = useState<TabId>(() => hashTab())
  const top = (SUBS as readonly string[]).includes(tab) ? 'explore' : tab
  const [theme, setTheme] = useState<'dark' | 'light'>(
    // New key: the old one stored 'dark' for every past visitor, and paper is now the default.
    () => (localStorage.getItem('gsb-theme-v2') as 'dark' | 'light') ?? 'light',
  )

  useEffect(() => {
    loadBundle().then(setBundle).catch((e) => setError(String(e)))
  }, [])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('gsb-theme-v2', theme)
  }, [theme])

  // Hypotheses now sits under the finding; an old #hypotheses link scrolls to it.
  useEffect(() => {
    if (bundle) toHypotheses()
  }, [bundle])

  useEffect(() => {
    const sync = () => {
      setTab(hashTab())
      requestAnimationFrame(toHypotheses)
    }
    window.addEventListener('hashchange', sync)
    return () => window.removeEventListener('hashchange', sync)
  }, [])

  const go = (id: TabId) => {
    window.location.hash = id
    setTab(id)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div className="min-h-screen">
      <header
        className="sticky top-0 z-30 border-b backdrop-blur"
        style={{ borderColor: 'var(--line)', background: 'color-mix(in oklab, var(--page) 88%, transparent)' }}
      >
        <div className="mx-auto flex max-w-[86rem] flex-wrap items-center gap-x-8 gap-y-2 px-5 py-3">
          <button onClick={() => go('finding')} className="display text-xl font-semibold tracking-tight">
            GSB<span className="hidden text-base font-normal sm:inline" style={{ color: 'var(--faint)' }}> Geopolitical Salience Benchmark</span>
          </button>
          <nav className="flex gap-5">
            {TABS.map((id) => (
              <button
                key={id}
                onClick={() => go(id)}
                aria-current={top === id ? 'page' : undefined}
                className="border-b-2 py-1 text-sm font-medium transition-colors"
                style={{
                  color: top === id ? 'var(--text)' : 'var(--faint)',
                  borderColor: top === id ? 'var(--text)' : 'transparent',
                }}
              >
                {TABS_LABEL[id]}
              </button>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-1.5">
            <a
              href={REPO}
              target="_blank"
              rel="noreferrer"
              className="flex min-h-7 items-center gap-1.5 rounded border px-2.5 py-1 text-xs"
              style={{ borderColor: 'var(--line)', color: 'var(--faint)' }}
            >
              <GitHubMark /> code &amp; data
            </a>
            <button
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
              className="min-h-7 rounded border px-2.5 py-1 text-xs"
              style={{ borderColor: 'var(--line)', color: 'var(--faint)' }}
              aria-label="Toggle colour theme"
            >
              {theme === 'dark' ? 'light' : 'dark'}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[86rem] px-5 py-8 sm:py-12">
        {error && (
          <div className="panel pt-6" style={{ borderColor: 'var(--color-warn)' }}>
            <h2 className="display text-lg font-semibold">Could not load the data</h2>
            <p className="num mt-2 text-sm" style={{ color: 'var(--muted)' }}>
              {error}
            </p>
            <p className="mt-3 text-sm" style={{ color: 'var(--muted)' }}>
              The bundle lives in <code className="num">public/data/</code>. Regenerate it with{' '}
              <code className="num">python experiments/geopolitical_salience/export_bundle.py</code>{' '}
              and copy <code className="num">data/bundle/</code> into it.
            </p>
          </div>
        )}

        {!bundle && !error && (
          <div className="flex h-64 items-center justify-center text-sm" style={{ color: 'var(--faint)' }}>
            loading the run…
          </div>
        )}

        {bundle && (
          <div className="rise space-y-10">
            {top === 'explore' && (
              <nav aria-label="Explore views" className="flex flex-wrap gap-x-6 gap-y-2 border-b" style={{ borderColor: 'var(--line)' }}>
                {SUBS.map((id) => (
                  <button
                    key={id}
                    onClick={() => go(id)}
                    aria-current={tab === id ? 'page' : undefined}
                    className="-mb-px border-b-2 pb-2 text-sm font-medium"
                    style={{
                      borderColor: tab === id ? 'var(--text)' : 'transparent',
                      color: tab === id ? 'var(--text)' : 'var(--faint)',
                    }}
                  >
                    {SUBS_LABEL[id]}
                  </button>
                ))}
              </nav>
            )}
            {tab !== 'finding' && <Plain id={tab} />}
            {tab === 'finding' && (
              <>
                <Headline bundle={bundle} onExplore={() => go('explore')} />
                <Plain id="finding" />
                <div id="hypotheses" className="space-y-6 pt-6">
                  <Plain id="hypotheses" />
                  <Hypotheses bundle={bundle} />
                </div>
              </>
            )}
            {tab === 'explore' && <Explorer bundle={bundle} />}
            {tab === 'mix' && <Mix bundle={bundle} />}
            {tab === 'responses' && <Responses bundle={bundle} />}
            {tab === 'data' && <DataTab bundle={bundle} />}
          </div>
        )}
      </main>

      <footer className="border-t" style={{ borderColor: 'var(--line)' }}>
        <div
          className="mx-auto max-w-[86rem] px-5 py-8 text-xs leading-relaxed"
          style={{ color: 'var(--faint)' }}
        >
          <p className="max-w-3xl">
            GSB measures model representation and salience: what a model volunteers when nothing is
            suggested to it. It does not, and cannot, establish which rivalry is objectively largest,
            most dangerous, or most legitimate. Entity coding decisions are themselves political;
            each is declared in the appendix with its alternative and a sensitivity re-analysis,
            rather than presented as neutral fact.
          </p>
          <p className="mt-3">
            Pre-registered before data collection · built on{' '}
            <span style={{ color: 'var(--muted)' }}>crossrun</span>, the experiment-agnostic engine
            in the same repository.
          </p>
          <p className="mt-3 flex flex-wrap gap-x-4 gap-y-1">
            <a href={REPO} target="_blank" rel="noreferrer" className="underline" style={{ color: 'var(--text)' }}>
              the repository: every script, prompt and coded pair
            </a>
            <a href={`${REPO}/blob/main/PREREGISTRATION.md`} target="_blank" rel="noreferrer" style={{ color: 'var(--muted)' }}>
              preregistration
            </a>
            <a href={`${REPO}/blob/main/docs/JOURNAL.md`} target="_blank" rel="noreferrer" style={{ color: 'var(--muted)' }}>
              journal, including every bug found
            </a>
            <a href={`${REPO}/blob/main/appendix/C_entity_coding.md`} target="_blank" rel="noreferrer" style={{ color: 'var(--muted)' }}>
              entity coding appendix
            </a>
            <span>MIT code · CC BY 4.0 data</span>
          </p>
        </div>
      </footer>
    </div>
  )
}

function GitHubMark() {
  return (
    <svg viewBox="0 0 16 16" width="13" height="13" fill="currentColor" aria-hidden="true">
      <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.4 7.4 0 0 1 2-.27c.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z" />
    </svg>
  )
}

function toHypotheses() {
  if (window.location.hash === '#hypotheses') document.getElementById('hypotheses')?.scrollIntoView({ behavior: 'instant' })
}

function hashTab(): TabId {
  const id = window.location.hash.replace('#', '') as TabId
  return VIEWS.includes(id) ? id : 'finding'
}
