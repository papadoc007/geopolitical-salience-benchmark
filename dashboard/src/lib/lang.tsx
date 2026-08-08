import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'

export type Lang = 'en' | 'he'

const Ctx = createContext<{ lang: Lang; setLang: (l: Lang) => void }>({
  lang: 'en',
  setLang: () => {},
})

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>(() => (localStorage.getItem('gsb-lang') as Lang) ?? 'en')
  useEffect(() => {
    localStorage.setItem('gsb-lang', lang)
  }, [lang])
  return <Ctx.Provider value={{ lang, setLang }}>{children}</Ctx.Provider>
}

export const useLang = () => useContext(Ctx)

/** Only the narrative layer is translated, so RTL is scoped to the blocks that carry it —
 *  the tables, codes and charts stay in their own direction and never reflow. */
export const dirOf = (lang: Lang) => (lang === 'he' ? 'rtl' : 'ltr')
