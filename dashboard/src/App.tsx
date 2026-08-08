import { useEffect, useState } from 'react'
import { loadBundle, type Bundle } from './lib/data'
import { Ask } from './components/Ask'
import { DataTab } from './components/DataTab'
import { Explorer } from './components/Explorer'
import { Headline } from './components/Headline'
import { Hypotheses } from './components/Hypotheses'
import { Plain } from './components/Plain'
import { Responses } from './components/Responses'
import { UI } from './content/plain'
import { LangProvider, dirOf, useLang } from './lib/lang'

const TABS = ['finding', 'explore', 'ask', 'responses', 'hypotheses', 'data'] as const

type TabId = (typeof TABS)[number]

export default function App() {
  return (
    <LangProvider>
      <Shell />
    </LangProvider>
  )
}

function Shell() {
  const { lang, setLang } = useLang()
  const [bundle, setBundle] = useState<Bundle | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [tab, setTab] = useState<TabId>(() => hashTab())
  const [theme, setTheme] = useState<'dark' | 'light'>(
    () => (localStorage.getItem('gsb-theme') as 'dark' | 'light') ?? 'dark',
  )

  useEffect(() => {
    loadBundle().then(setBundle).catch((e) => setError(String(e)))
  }, [])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('gsb-theme', theme)
  }, [theme])

  useEffect(() => {
    const sync = () => setTab(hashTab())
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
        <div className="mx-auto flex max-w-[86rem] flex-wrap items-center gap-x-6 gap-y-2 px-5 py-3">
          <button onClick={() => go('finding')} className="display text-base font-semibold">
            GSB<span style={{ color: 'var(--faint)' }}> · Geopolitical Salience Benchmark</span>
          </button>
          <nav className="flex gap-1">
            {TABS.map((id) => (
              <button
                key={id}
                onClick={() => go(id)}
                className="rounded-lg px-2.5 py-1 text-sm transition-colors"
                style={{
                  color: tab === id ? 'var(--text)' : 'var(--faint)',
                  background: tab === id ? 'var(--panel-2)' : 'transparent',
                }}
              >
                {UI.tabs[id][lang]}
              </button>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-1.5">
            <button
              onClick={() => setLang(lang === 'en' ? 'he' : 'en')}
              className="rounded-lg border px-2 py-1 text-xs"
              style={{ borderColor: 'var(--line)', color: 'var(--faint)' }}
              aria-label="Switch language"
            >
              {lang === 'en' ? 'עברית' : 'English'}
            </button>
            <button
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
              className="rounded-lg border px-2 py-1 text-xs"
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
          <div className="panel p-6" style={{ borderColor: 'var(--color-warn)' }}>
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
            loading 11,164 calls…
          </div>
        )}

        {bundle && (
          <div className="rise space-y-6">
            <Plain id={tab} />
            {tab === 'finding' && <Headline bundle={bundle} onExplore={() => go('explore')} />}
            {tab === 'explore' && <Explorer bundle={bundle} />}
            {tab === 'ask' && <Ask bundle={bundle} />}
            {tab === 'responses' && <Responses bundle={bundle} />}
            {tab === 'hypotheses' && <Hypotheses bundle={bundle} />}
            {tab === 'data' && <DataTab bundle={bundle} />}
          </div>
        )}
      </main>

      <footer className="border-t" style={{ borderColor: 'var(--line)' }}>
        <div
          className="mx-auto max-w-[86rem] px-5 py-8 text-xs leading-relaxed"
          style={{ color: 'var(--faint)' }}
        >
          <p className="max-w-3xl" dir={dirOf(lang)}>
            {UI.disclaimer[lang]}
          </p>
          <p className="mt-3">
            Pre-registered before data collection · built on{' '}
            <span style={{ color: 'var(--muted)' }}>crossrun</span>, the experiment-agnostic engine
            in the same repository.
          </p>
        </div>
      </footer>
    </div>
  )
}

function hashTab(): TabId {
  const id = window.location.hash.replace('#', '') as TabId
  return TABS.includes(id) ? id : 'finding'
}
