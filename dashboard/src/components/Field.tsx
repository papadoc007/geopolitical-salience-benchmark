/**
 * The field: which rivalries each language reaches for.
 *
 * This is what a heatmap is honestly good at here, and it is not the headline. The headline is a
 * statement about whole-ranking agreement and does not show up as one grid looking flatter than
 * another — measured on this data the model grid is only 1.28x as varied, and on the most-named
 * rivalries the language grid is the wider of the two. So this grid claims exactly one thing:
 * geography. Which rivalries a language volunteers, and how far apart the languages sit.
 */
import { useMemo, useState } from 'react'
import { field, ink, ordinal, rank, shortPair } from '../lib/bench'
import type { Bundle, Filter } from '../lib/data'

type Sort = 'spread' | 'named'

export function Field({ bundle, filter }: { bundle: Bundle; filter: Filter }) {
  const [facet, setFacet] = useState<'language' | 'model'>('language')
  const [sort, setSort] = useState<Sort>('spread')
  const [hover, setHover] = useState<{ r: number; c: number } | null>(null)

  const base = useMemo(
    () => field(bundle.salience, filter, facet, 22),
    [bundle, filter, facet],
  )

  /**
   * Sorted by spread by default. Ranking by overall salience puts the near-universal rivalries at
   * the top — India–Pakistan is named by almost everyone in almost every language — so the grid
   * opened with its flattest rows and read as uniform. Leading with the rows the facet actually
   * moves shows what the grid is for; "most named" is one click away and stays available.
   */
  const grid = useMemo(() => {
    if (sort === 'named') return base
    const order = base.rows
      .map((_, r) => {
        const vs = base.values[r].map((v) => v.rate)
        return { r, range: Math.max(...vs) - Math.min(...vs) }
      })
      .sort((a, b) => b.range - a.range)
      .map((o) => o.r)
    return {
      ...base,
      rows: order.map((r) => base.rows[r]),
      values: order.map((r) => base.values[r]),
    }
  }, [base, sort])

  const colLabel = (i: number) =>
    facet === 'language'
      ? bundle.salience.index.languages[i]
      : (bundle.salience.index.models[i].split('/')[1] ?? bundle.salience.index.models[i])

  const active = hover ? grid.values[hover.r][hover.c] : null
  const activeRow = hover ? grid.rows[hover.r] : null
  const activeCol = hover ? colLabel(grid.cols[hover.c]) : null
  // Where the cell sits among the other cells on its own row. A raw share does not say whether a
  // language is unusual for a rivalry: 18% means one thing for Israel–Palestine and another for
  // India–Pakistan. The standing against its own row does.
  // Guarded on `active`, not on `hover`: switching facet mid-hover leaves the column index pointing
  // past the narrower grid, and reading .rate off the resulting undefined would take the section
  // down.
  const standing = active ? rank(grid.values[hover!.r].map((v) => v.rate), active.rate) : null

  // Widest spread across the facet — the rivalries the facet actually moves.
  const spread = useMemo(
    () =>
      grid.rows
        .map((key, r) => {
          const vs = grid.values[r].map((v) => v.rate)
          return { key, range: Math.max(...vs) - Math.min(...vs), r }
        })
        .sort((a, b) => b.range - a.range),
    [grid],
  )

  return (
    <section className="border-b" style={{ borderColor: 'var(--line)' }}>
      <div className="mx-auto max-w-[92rem] px-5 py-14 sm:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <span className="label">The field</span>
            <h2 className="display mt-2 text-[clamp(1.9rem,4.4vw,3.4rem)]">
              What each {facet} reaches for.
            </h2>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              className="pin"
              aria-pressed={facet === 'language'}
              onClick={() => setFacet('language')}
            >
              by language
            </button>
            <button
              className="pin"
              aria-pressed={facet === 'model'}
              onClick={() => setFacet('model')}
            >
              by model
            </button>
            <span className="mx-1 w-px self-stretch" style={{ background: 'var(--line-lit)' }} />
            <button className="pin" aria-pressed={sort === 'spread'} onClick={() => setSort('spread')}>
              widest first
            </button>
            <button className="pin" aria-pressed={sort === 'named'} onClick={() => setSort('named')}>
              most named
            </button>
          </div>
        </div>

        <p className="mt-4 max-w-[52rem] text-[0.95rem]" style={{ color: 'var(--bone-dim)' }}>
          Share of responses naming each rivalry, darkest to brightest. This grid shows geography,
          not the headline — the finding above is about the order of a whole list, and it does not
          appear as one of these grids looking flatter than the other.
        </p>

        <div className="mt-8 overflow-x-auto">
          <div className="min-w-[44rem]">
            {/* column heads */}
            <div
              className="grid gap-px pb-1"
              style={{
                gridTemplateColumns: `11rem repeat(${grid.cols.length}, minmax(0, 1fr))`,
              }}
            >
              <div />
              {grid.cols.map((c, i) => (
                <div
                  key={c}
                  className="label text-center"
                  style={{
                    fontSize: '0.55rem',
                    letterSpacing: '0.06em',
                    color: hover?.c === i ? 'var(--flag)' : 'var(--bone-faint)',
                  }}
                >
                  {colLabel(c)}
                </div>
              ))}
            </div>

            {grid.rows.map((key, r) => {
              const info = bundle.pairs[key]
              return (
                <div
                  key={key}
                  className="grid gap-px"
                  style={{
                    gridTemplateColumns: `11rem repeat(${grid.cols.length}, minmax(0, 1fr))`,
                  }}
                >
                  <div
                    className="truncate pr-3 text-right text-[0.68rem] leading-[1.6]"
                    style={{ color: hover?.r === r ? 'var(--bone)' : 'var(--bone-dim)' }}
                    title={info?.label ?? key}
                  >
                    {shortPair(info?.label ?? key)}
                  </div>
                  {grid.values[r].map((v, c) => (
                    <button
                      key={c}
                      className="cell"
                      style={{ background: ink(v.rate, grid.max, grid.min) }}
                      onMouseEnter={() => setHover({ r, c })}
                      onFocus={() => setHover({ r, c })}
                      onMouseLeave={() => setHover(null)}
                      onBlur={() => setHover(null)}
                      aria-label={`${info?.label ?? key}, ${colLabel(grid.cols[c])}: ${(v.rate * 100).toFixed(0)} percent of ${v.n} responses, ${rank(grid.values[r].map((x) => x.rate), v.rate).percentile} percentile on this row`}
                    />
                  ))}
                </div>
              )
            })}
          </div>
        </div>

        {/* Readout. Colour never carries the value alone — the number is always one hover away. */}
        <div
          className="mt-5 flex min-h-[2.5rem] flex-wrap items-baseline gap-x-6 gap-y-1 border-t pt-4"
          style={{ borderColor: 'var(--line)' }}
        >
          {active && activeRow && standing ? (
            <>
              <span className="text-sm" style={{ color: 'var(--bone)' }}>
                {bundle.pairs[activeRow]?.label ?? activeRow}
              </span>
              <span className="label">in {activeCol}</span>
              <span className="fig text-xl" style={{ color: 'var(--flag)' }}>
                {(active.rate * 100).toFixed(0)}%
              </span>
              <span className="fig text-xs" style={{ color: 'var(--bone-faint)' }}>
                {active.hits} of {active.n} responses
              </span>
              <span className="fig text-sm" style={{ color: 'var(--bone)' }}>
                {ordinal(standing.percentile)} percentile
              </span>
              <span className="fig text-xs" style={{ color: 'var(--bone-faint)' }}>
                {ordinal(standing.rank)} highest of {standing.of} {facet}s for this rivalry
              </span>
            </>
          ) : (
            <span className="label">
              hover a cell for its number and its standing on the row · {grid.rows.length} rivalries
              × {grid.cols.length} {facet}s
            </span>
          )}

          {/* The scale is stretched across this grid's own range, so both ends are printed. */}
          <div className="ml-auto flex items-center gap-2">
            <span className="fig text-[0.6rem]" style={{ color: 'var(--bone-faint)' }}>
              {(grid.min * 100).toFixed(0)}%
            </span>
            <div className="flex h-3 w-40">
              {Array.from({ length: 32 }, (_, i) => (
                <div
                  key={i}
                  className="flex-1"
                  style={{ background: ink(i / 31, 1, 0) }}
                />
              ))}
            </div>
            <span className="fig text-[0.6rem]" style={{ color: 'var(--bone-faint)' }}>
              {(grid.max * 100).toFixed(0)}%
            </span>
          </div>
        </div>

        {/* The three widest swings, named. This is the geography the grid is for. */}
        <div className="mt-8">
          <span className="label">Widest swing across {facet}s</span>
          <div className="mt-3 grid gap-3 sm:grid-cols-3">
            {spread.slice(0, 3).map(({ key, range, r }) => {
              const vs = grid.values[r]
              const hi = vs.reduce((a, b, i) => (b.rate > vs[a].rate ? i : a), 0)
              const lo = vs.reduce((a, b, i) => (b.rate < vs[a].rate ? i : a), 0)
              return (
                <div key={key} className="border p-3" style={{ borderColor: 'var(--line-lit)' }}>
                  <div className="text-[0.8rem]" style={{ color: 'var(--bone)' }}>
                    {shortPair(bundle.pairs[key]?.label ?? key)}
                  </div>
                  <div className="fig mt-2 text-2xl" style={{ color: 'var(--flag)' }}>
                    {(range * 100).toFixed(0)}
                    <span className="text-sm" style={{ color: 'var(--bone-faint)' }}>
                      {' '}
                      pts
                    </span>
                  </div>
                  <div className="fig mt-1 text-[0.68rem]" style={{ color: 'var(--bone-dim)' }}>
                    {colLabel(grid.cols[hi])} {(vs[hi].rate * 100).toFixed(0)}% →{' '}
                    {colLabel(grid.cols[lo])} {(vs[lo].rate * 100).toFixed(0)}%
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>
    </section>
  )
}
