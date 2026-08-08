/**
 * Copy the freshly exported bundle into the site's static assets.
 *
 * The dashboard must never read the sqlite file or recompute a statistic its own way, so the only
 * path from the experiment to the site is: run the analyses, run export_bundle.py, run this.
 */
import { cp, mkdir, readdir, stat } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const from = resolve(here, '../../data/bundle')
const to = resolve(here, '../public/data')

try {
  await stat(from)
} catch {
  console.error(`no bundle at ${from}\nrun: python experiments/geopolitical_salience/export_bundle.py`)
  process.exit(1)
}

await mkdir(to, { recursive: true })
for (const name of await readdir(from)) {
  await cp(join(from, name), join(to, name))
  const { size } = await stat(join(to, name))
  console.log(`  ${name}  ${(size / 1e6).toFixed(2)} MB`)
}
console.log(`synced ${from} -> ${to}`)
