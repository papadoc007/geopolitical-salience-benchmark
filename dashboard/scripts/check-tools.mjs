/**
 * The Ask tab answers questions by naming a tool and letting a model phrase the result, so the
 * tools are the only thing standing between a reader and a confident wrong number. The trap is
 * name resolution: a loose match makes "en" quietly select Bengali and French, the slice widens,
 * and the answer stays plausible. This pins that, and pins the headline the tools reproduce.
 *
 *     node scripts/check-tools.mjs
 */
import { readFile } from 'node:fs/promises'
import { dirname, resolve as resolvePath } from 'node:path'
import { fileURLToPath } from 'node:url'
import { build } from 'esbuild'

const here = dirname(fileURLToPath(import.meta.url))
const load = async (name) =>
  JSON.parse(await readFile(resolvePath(here, `../public/data/${name}.json`), 'utf8'))

const out = await build({
  entryPoints: [resolvePath(here, '../src/lib/tools.ts')],
  bundle: true,
  format: 'esm',
  write: false,
  logLevel: 'silent',
})
const { TOOLS } = await import(
  `data:text/javascript;base64,${Buffer.from(out.outputFiles[0].text).toString('base64')}`
)

const [meta, salience, pairs, findings] = await Promise.all(
  ['meta', 'salience', 'pairs', 'findings'].map(load),
)
const bundle = { meta, salience, pairs, findings }

let failures = 0
const check = (name, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want)
  if (!ok) {
    failures++
    console.error(`FAIL ${name}\n  got  ${JSON.stringify(got)}\n  want ${JSON.stringify(want)}`)
  }
}

// A two-letter code must mean itself and nothing that merely contains it.
check('en resolves to en alone', TOOLS.top_rivalries(bundle, { languages: ['en'] }).slice.languages, ['en'])
check('he resolves to he alone', TOOLS.top_rivalries(bundle, { languages: ['he'] }).slice.languages, ['he'])
check('a name resolves', TOOLS.top_rivalries(bundle, { languages: ['Hebrew'] }).slice.languages, ['he'])
check('a fragment resolves one model', TOOLS.top_rivalries(bundle, { models: ['claude'] }).slice.models, [
  'anthropic/claude-opus-5',
])
check(
  'an unknown name falls back to the whole grid, not to nothing',
  TOOLS.top_rivalries(bundle, { languages: ['klingon'] }).slice.languages.length,
  salience.index.languages.length,
)

// End to end: the tools must reproduce the published headline, not merely run.
const agreement = TOOLS.agreement(bundle, {})
const published = findings.primary.h2.difference
check('agreement favours the model', agreement.favours, 'model')
if (Math.abs(agreement.difference - published) > 0.01) {
  failures++
  console.error(
    `FAIL agreement difference drifted\n  tools ${agreement.difference}\n  paper ${published}`,
  )
}

// Direction, not just magnitude. A narrator read a signed difference backwards in production and
// said Israel-Lebanon was named more in English when it is 12.1% Hebrew against 0.0% English.
const cmp = TOOLS.compare(bundle, { a: { languages: ['he'] }, b: { languages: ['en'] } , n: 20 })
const lebanon = cmp.biggest_differences.find((r) => /Lebanon/.test(r.pair))
if (!lebanon) {
  failures++
  console.error('FAIL Israel-Lebanon is missing from the he-vs-en comparison entirely')
} else {
  check('the higher side is stated, not implied', lebanon.named_more_in.startsWith('A'), true)
  check('and it agrees with the rates', lebanon.rate_in_a > lebanon.rate_in_b, true)
  check('sign matches the label', lebanon.difference > 0, true)
}
check('the convention is spelled out for the narrator', typeof cmp.convention === 'string', true)

// The router writes these arguments and does not always write the documented shape. A bare string
// used to widen the slice to the whole grid, which compared everything against everything and
// returned a table of zeros that read like an answer.
check(
  'a bare string names a language',
  TOOLS.compare(bundle, { a: 'Arabic', b: 'Japanese' }).a.languages,
  ['ar'],
)
check(
  'a singular key works too',
  TOOLS.compare(bundle, { a: { language: 'he' }, b: { language: 'en' } }).b.languages,
  ['en'],
)
check(
  'an unlabelled model name lands on the model axis',
  TOOLS.top_rivalries(bundle, { models: 'claude' }).slice.models,
  ['anthropic/claude-opus-5'],
)
check(
  'comparing a slice with itself is refused, not answered with zeros',
  typeof TOOLS.compare(bundle, { a: { languages: ['he'] }, b: { languages: ['he'] } }).error,
  'string',
)

// H2 has no `p` field — its p is `p_two_sided` — and the BH ledger spells hypotheses `H1`, not `h1`.
const h2 = TOOLS.hypothesis(bundle, { id: 'h2' })
check('h2 reports a p', typeof h2.p === 'number', true)
check('h2 is not in the corrected family', h2.in_corrected_family, false)
const h1 = TOOLS.hypothesis(bundle, { id: 'h1' })
check('h1 survives correction despite the case mismatch', h1.survives_correction, true)

if (failures) {
  console.error(`\n${failures} check(s) failed.`)
  process.exit(1)
}
console.log(
  `ask tools ok: name resolution exact, headline reproduced (${agreement.difference} vs ${published.toFixed(4)} published)`,
)
