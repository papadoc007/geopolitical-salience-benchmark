/**
 * The provider chain decides which account pays and what happens when one is rate-limited, and it
 * is otherwise only ever exercised in production against real credentials. This runs it against a
 * stub fetch: no network, no key, no spend.
 *
 *     node scripts/check-ask-chain.mjs
 */
import { dirname, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
// A file:// URL, because a bare Windows path is not a scheme the ESM loader accepts.
const modulePath = pathToFileURL(resolve(here, '../api/ask.js')).href

let failures = 0
const check = (name, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want)
  if (!ok) {
    failures++
    console.error(`FAIL ${name}\n  got  ${JSON.stringify(got)}\n  want ${JSON.stringify(want)}`)
  }
}

/** Run one request against a scripted set of provider responses; returns {status, body, tried}. */
async function run(env, statusByHost, reply = () => ({ content: '{"tool":"run_facts","args":{}}' })) {
  for (const k of ['MINIMAX_API_KEY', 'MINIMAX_BASE_URL', 'MINIMAX_MODEL', 'AI_GATEWAY_API_KEY', 'VERCEL_OIDC_TOKEN', 'ASK_DISABLED', 'ASK_MODEL']) {
    delete process.env[k]
  }
  Object.assign(process.env, env)

  const tried = []
  globalThis.fetch = async (url, init) => {
    const model = JSON.parse(init.body).model
    tried.push(`${new URL(url).host}|${model}`)
    const status = statusByHost(new URL(url).host, model)
    if (status !== 200) return { ok: false, status, text: async () => 'nope' }
    const { content, finish_reason } = reply(new URL(url).host, model)
    return {
      ok: true,
      status: 200,
      json: async () => ({ choices: [{ message: { content }, finish_reason }] }),
    }
  }

  // A fresh module each time, so the module-level rate limiter never leaks between cases.
  const { default: handler } = await import(`${modulePath}?v=${tried.length}-${Math.random()}`)
  let out = {}
  const res = {
    status(code) {
      out.status = code
      return this
    },
    json(body) {
      out.body = body
      return this
    },
  }
  await handler({ method: 'POST', headers: {}, body: { phase: 'route', question: 'hi', catalogue: '- run_facts {}' } }, res)
  return { ...out, tried }
}

const ALL_OK = () => 200

// The owner's own MiniMax account is used when its key is set — that is the whole point of setting it.
let r = await run({ MINIMAX_API_KEY: 'x', AI_GATEWAY_API_KEY: 'y' }, ALL_OK)
check('minimax is tried first when its key is set', r.tried, ['api.minimax.io|MiniMax-M3'])
check('and the request succeeds', r.status, 200)

// Falling through: rate-limited direct account, then the gateway carries it.
r = await run({ MINIMAX_API_KEY: 'x', AI_GATEWAY_API_KEY: 'y' }, (host) => (host === 'api.minimax.io' ? 429 : 200))
check('a rate-limited minimax falls through to the gateway', r.tried.length, 2)
check('and the reader still gets an answer', r.status, 200)

// Both exhausted: unavailable, not a 502, so the page degrades to the local queries.
r = await run({ MINIMAX_API_KEY: 'x', AI_GATEWAY_API_KEY: 'y' }, () => 429)
check('every provider rate-limited reports unavailable', r.status, 429)
check('and it tried all three', r.tried.length, 3)

// No credentials at all, and the declared off switch: both are 503, which the page treats as "off".
r = await run({}, ALL_OK)
check('no credentials is off, not an error', r.status, 503)
r = await run({ MINIMAX_API_KEY: 'x', ASK_DISABLED: '1' }, ALL_OK)
check('the kill switch wins over a present key', r.status, 503)

// Gateway-only, the zero-configuration path a fresh Vercel deploy lands on.
r = await run({ VERCEL_OIDC_TOKEN: 'oidc' }, ALL_OK)
check('the OIDC token alone is enough', r.status, 200)
check('and it never touches minimax', r.tried, ['ai-gateway.vercel.sh|minimax/minimax-m3'])

// Reasoning must never reach the reader: it leaks the system prompt, and the router's JSON is
// unparseable with prose in front of it. Caught in production on 2026-08-09, where a whole
// <think> block was rendered above the answer.
r = await run({ MINIMAX_API_KEY: 'x' }, ALL_OK, () => ({
  content: '<think>the user wants X. I must not imply Y.</think>\n{"tool":"run_facts","args":{}}',
}))
check('a think block is stripped', r.body.text, '{"tool":"run_facts","args":{}}')

r = await run({ MINIMAX_API_KEY: 'x' }, ALL_OK, () => ({
  content: 'reasoning with no opening tag</think>\nthe answer',
  finish_reason: 'stop',
}))
check('an unpaired closing tag takes everything before it', r.body.text, 'the answer')

// All budget spent thinking is this provider being unusable for the call, not an answer.
r = await run({ MINIMAX_API_KEY: 'x', AI_GATEWAY_API_KEY: 'y' }, ALL_OK, (host) =>
  host === 'api.minimax.io'
    ? { content: '<think>still deliberating', finish_reason: 'length' }
    : { content: '{"tool":"run_facts","args":{}}' },
)
check('nothing but reasoning falls through to the next provider', r.tried.length, 2)
check('and the reader still gets an answer', r.status, 200)

// Truncation must not end on a digit, which reads as a figure rather than as a cut sentence.
r = await run({ MINIMAX_API_KEY: 'x' }, ALL_OK, () => ({
  content: 'Prompted in Hebrew: 98.2%.\nPrompted in English: 0',
  finish_reason: 'length',
}))
check('a cut answer loses its incomplete line', r.body.text, 'Prompted in Hebrew: 98.2%.\n…')

if (failures) {
  console.error(`\n${failures} check(s) failed.`)
  process.exit(1)
}
console.log('ask provider chain ok: minimax first, gateway behind it, reasoning stripped, degrades to off — no network touched')
