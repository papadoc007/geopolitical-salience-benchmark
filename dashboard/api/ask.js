/**
 * The Ask endpoint. It does exactly two things, and neither of them is answering a question.
 *
 *   phase "route"    → pick one tool from a fixed catalogue, and its arguments
 *   phase "narrate"  → phrase a result the browser computed, using only the figures inside it
 *
 * Every number the reader sees was computed in their own browser from the published bundle. The
 * model never sees the dataset and cannot supply a figure, which is what makes an answer here
 * checkable rather than plausible.
 *
 * The key is the site owner's, so the caps below are the whole defence: a short question, a small
 * result, a hard output ceiling, and a best-effort per-IP limit.
 */

const GATEWAY = 'https://ai-gateway.vercel.sh/v1/chat/completions'
const MODEL = process.env.ASK_MODEL || 'minimax/minimax-m3'
const FALLBACK_MODEL = 'anthropic/claude-haiku-4.5'

const MAX_QUESTION = 300
const MAX_RESULT = 4000
const MAX_TOKENS = { route: 120, narrate: 400 }

// ponytail: per-instance memory, so the real ceiling is per-instance too. Vercel Firewall rate
// limiting is the upgrade path if this is ever actually attacked.
const WINDOW_MS = 10 * 60 * 1000
const PER_WINDOW = 20
const seen = new Map()

function rateLimited(ip) {
  const now = Date.now()
  const hits = (seen.get(ip) ?? []).filter((t) => now - t < WINDOW_MS)
  hits.push(now)
  seen.set(ip, hits)
  if (seen.size > 5000) seen.clear()
  return hits.length > PER_WINDOW
}

const SYSTEM_ROUTE = `You route a reader's question about the GSB benchmark to exactly one tool.
Reply with JSON only: {"tool": "<name>", "args": {...}} — or {"tool": null, "why": "<one short sentence>"} if no tool fits.
Language names and model names may be written any way; pass them through as the reader wrote them.
If the question sets two languages or two models against each other — "X or Y", "more in X than in Y", "what changes between X and Y" — use compare, with X in a and Y in b. Putting both into one slice answers a different question than the one asked.
Tools:
%CATALOGUE%`

const SYSTEM_NARRATE = `You answer a reader's question about the GSB benchmark using ONLY the JSON result supplied.
Rules: never state a number that is not in the result. Never guess. If the result does not answer the question, say so plainly.
Direction matters as much as magnitude. If a row carries a "named_more_in" field, that field decides which side is higher — never infer it yourself from the sign of a difference, and never contradict it. If the result carries a "convention" field, follow it exactly.
GSB measures what models volunteer, never which rivalry is objectively biggest or most legitimate — do not let the phrasing imply otherwise.
At most 120 words, no preamble, no markdown headings.
%LANG%`

export default async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).json({ error: 'POST only' })

  // On Vercel the OIDC token is provisioned and rotated automatically, so a deployment needs no
  // key at all; AI_GATEWAY_API_KEY is for running this anywhere else.
  const key = process.env.AI_GATEWAY_API_KEY || process.env.VERCEL_OIDC_TOKEN
  if (!key || process.env.ASK_DISABLED === '1') {
    return res.status(503).json({ error: 'the assistant is off; the tools below still run locally' })
  }

  const ip = (req.headers['x-forwarded-for'] || '').split(',')[0].trim() || 'unknown'
  if (rateLimited(ip)) return res.status(429).json({ error: 'too many questions from here — wait a few minutes' })

  const body = typeof req.body === 'string' ? safeParse(req.body) : req.body || {}
  const question = String(body.question ?? '').slice(0, MAX_QUESTION)
  const lang = body.lang === 'he' ? 'he' : 'en'
  if (!question.trim()) return res.status(400).json({ error: 'no question' })

  const messages =
    body.phase === 'narrate'
      ? [
          {
            role: 'system',
            content: SYSTEM_NARRATE.replace(
              '%LANG%',
              lang === 'he' ? 'Answer in Hebrew.' : 'Answer in English.',
            ),
          },
          {
            role: 'user',
            content: `Question: ${question}\n\nResult from tool "${String(body.tool ?? '').slice(0, 40)}":\n${JSON.stringify(body.result ?? {}).slice(0, MAX_RESULT)}`,
          },
        ]
      : [
          { role: 'system', content: SYSTEM_ROUTE.replace('%CATALOGUE%', String(body.catalogue ?? '').slice(0, 1200)) },
          { role: 'user', content: question },
        ]

  const maxTokens = body.phase === 'narrate' ? MAX_TOKENS.narrate : MAX_TOKENS.route

  try {
    let out = await call(key, MODEL, messages, maxTokens)
    // A model that is missing, refused, or rate-limited for this account is a reason to try the
    // other one, not a reason to fail — the tools do not care which model phrased the sentence.
    if ([400, 402, 403, 404, 429].includes(out.status)) out = await call(key, FALLBACK_MODEL, messages, maxTokens)
    if (!out.ok) {
      // Rate-limited, out of credit, or not entitled to the model: the assistant is unavailable,
      // not broken. Say so in one sentence and let the page fall back to the local queries.
      const unavailable = [402, 403, 429].includes(out.status)
      return res.status(unavailable ? 429 : 502).json({
        error: unavailable
          ? 'the assistant is unavailable right now (the gateway is rate-limited or out of credit) — the queries below still run locally, and every figure they produce is computed in your browser'
          : out.error,
      })
    }
    return res.status(200).json({ text: out.text, model: out.model })
  } catch (e) {
    return res.status(502).json({ error: String(e) })
  }
}

async function call(key, model, messages, max_tokens) {
  const r = await fetch(GATEWAY, {
    method: 'POST',
    headers: { authorization: `Bearer ${key}`, 'content-type': 'application/json' },
    body: JSON.stringify({ model, messages, max_tokens, temperature: 0 }),
  })
  if (!r.ok) return { ok: false, status: r.status, error: `gateway ${r.status}: ${(await r.text()).slice(0, 300)}` }
  const json = await r.json()
  return { ok: true, status: 200, model, text: json.choices?.[0]?.message?.content ?? '' }
}

function safeParse(s) {
  try {
    return JSON.parse(s)
  } catch {
    return {}
  }
}
