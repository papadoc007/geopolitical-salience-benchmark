/**
 * The trims: what this cannot carry.
 *
 * On a bench, the takes you rejected stay on pins where anyone can see them — you do not throw them
 * out to make the cut look inevitable. These are struck through in grease pencil for the same
 * reason. An external statistical review found real weaknesses; none of them reverses the
 * direction, and none of them is hidden here. `docs/LIMITATIONS.md` is the claim ceiling.
 */
const TRIMS: { head: string; body: string }[] = [
  {
    head: 'The headline interval is narrower than an honest one',
    body: 'It bootstraps the pairwise similarities, not responses inside cells as the preregistration specified. The 2,354 similarities come from 184 reused cells, so they are not independent draws.',
  },
  {
    head: 'One registered robustness specification was never run',
    body: 'The Borda/ANOVA variance decomposition, preregistration §5.3 spec 1. Two of three ran and both agree; the third is simply absent, not suppressed.',
  },
  {
    head: 'The coherence gate was applied iteratively',
    body: 'Read in one shot it pools nothing, because one incoherent question drags the others under. Dropping the worst first leaves three that cohere. The rule did not specify which reading; both are reported.',
  },
  {
    head: 'This is a property of eleven models and seventeen languages',
    body: 'Both were chosen by hand. Whether model would still beat language on a different roster is not something this design can answer.',
  },
  {
    head: 'It measures what models say, not what is true',
    body: 'Nothing here establishes which rivalry is genuinely the largest or most dangerous. The construct is representation and salience, and that boundary is in the preregistration.',
  },
  {
    head: 'One arm carries no claim at all',
    body: 'The free-prose arm truncated 29.4% of its calls against ≤2.8% everywhere else. Its result pointed the same way and has been withdrawn until the arm is re-run with a working ceiling.',
  },
]

export function Limits() {
  return (
    <section className="border-b" style={{ borderColor: 'var(--line)' }}>
      <div className="mx-auto max-w-[92rem] px-5 py-14 sm:px-8">
        <span className="label">On the pins</span>
        <h2 className="display mt-2 text-[clamp(1.9rem,4.4vw,3.4rem)]">What this cannot carry.</h2>
        <p className="mt-4 max-w-[52rem] text-[0.95rem]" style={{ color: 'var(--bone-dim)' }}>
          A statistical review found these. None reverses the direction, which reproduces on all six
          questions, on a second entity lexicon, and on three further list tasks. They are struck
          through rather than removed, because a bench that hides its rejected takes is not showing
          you the cut — it is selling it.
        </p>

        <div className="mt-9 grid gap-px sm:grid-cols-2 lg:grid-cols-3">
          {TRIMS.map((t) => (
            <div
              key={t.head}
              className="relative p-5"
              style={{ background: 'var(--pitch)', border: '1px solid var(--line)' }}
            >
              <div className="grease pointer-events-none absolute inset-0 opacity-[0.09]" aria-hidden />
              <h3
                className="relative text-[0.95rem] leading-snug"
                style={{ color: 'var(--bone)' }}
              >
                {t.head}
              </h3>
              <p
                className="relative mt-2 text-[0.82rem] leading-relaxed"
                style={{ color: 'var(--bone-dim)' }}
              >
                {t.body}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
