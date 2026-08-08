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

if (failures) {
  console.error(`\n${failures} check(s) failed.`)
  process.exit(1)
}
console.log(
  `ask tools ok: name resolution exact, headline reproduced (${agreement.difference} vs ${published.toFixed(4)} published)`,
)
