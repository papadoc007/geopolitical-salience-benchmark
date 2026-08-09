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

/**
 * Providers, in the order they are tried. Both speak the OpenAI chat-completions shape, so one
 * caller serves both and adding a third is a row in this list.
 *
 * MiniMax direct comes first when its key is present: it bills an account the owner topped up
 * themselves, where the gateway's free tier rate-limits this model and refuses others outright.
 * The gateway stays behind it as the fallback and as the zero-configuration path — on Vercel its
 * OIDC token is provisioned automatically, so the tab works with no secret set at all.
 */
function providers() {
  const list = []
  if (process.env.MINIMAX_API_KEY) {
    list.push({
      name: 'minimax',
      url: `${process.env.MINIMAX_BASE_URL || 'https://api.minimax.io/v1'}/chat/completions`,
      key: process.env.MINIMAX_API_KEY,
      model: process.env.MINIMAX_MODEL || 'MiniMax-M3',
    })
  }
  const gatewayKey = process.env.AI_GATEWAY_API_KEY || process.env.VERCEL_OIDC_TOKEN
  if (gatewayKey) {
    for (const model of [process.env.ASK_MODEL || 'minimax/minimax-m3', 'anthropic/claude-haiku-4.5']) {
      list.push({ name: `gateway:${model}`, url: GATEWAY, key: gatewayKey, model })
    }
  }
  return list
}

const MAX_QUESTION = 300
const MAX_RESULT = 4000
// Reasoning is billed inside this ceiling and emitted before the answer, so a budget sized for the
// answer alone gets spent thinking and the reader sees a sentence cut mid-number.
const MAX_TOKENS = { route: 400, narrate: 1200 }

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
One fixed roster answers every slice. A language is the language the PROMPT was written in, never a property of a model: write "prompted in Hebrew", never "Hebrew models" or "Hebrew-language models". The same twelve models are on both sides of a language comparison.
State each figure as a percentage with one decimal, so it matches the table shown beneath your answer.
At most 120 words, no preamble, no markdown headings, no reasoning — give the answer only.
%LANG%`

export default async function handler(req, res) {
  if (req.method !== 'POST') return res.status(405).json({ error: 'POST only' })

  const chain = providers()
  if (!chain.length || process.env.ASK_DISABLED === '1') {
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
    // A provider that is missing the model, refuses it, or rate-limits this account is a reason to
    // try the next one, not a reason to fail — the tools do not care who phrased the sentence.
    let out
    for (const p of chain) {
      out = await call(p, messages, maxTokens)
      if (out.ok || ![400, 402, 403, 404, 429, 503].includes(out.status)) break
    }
    if (!out.ok) {
      // Rate-limited, out of credit, or not entitled to the model: the assistant is unavailable,
      // not broken. Say so in one sentence and let the page fall back to the local queries.
      const unavailable = [402, 403, 429].includes(out.status)
      return res.status(unavailable ? 429 : 502).json({
        error: unavailable
          ? 'the assistant is unavailable right now (rate-limited or out of credit) — the queries below still run locally, and every figure they produce is computed in your browser'
          : out.error,
      })
    }
    return res.status(200).json({ text: out.text, model: out.model })
  } catch (e) {
    return res.status(502).json({ error: String(e) })
  }
}

async function call({ name, url, key, model }, messages, max_tokens) {
  let r
  try {
    r = await fetch(url, {
      method: 'POST',
      headers: { authorization: `Bearer ${key}`, 'content-type': 'application/json' },
      body: JSON.stringify({ model, messages, max_tokens, temperature: 0 }),
    })
  } catch (e) {
    // An unreachable provider must not end the chain — treat it as this provider being down.
    return { ok: false, status: 503, error: `${name} unreachable: ${String(e).slice(0, 200)}` }
  }
  if (!r.ok) return { ok: false, status: r.status, error: `${name} ${r.status}: ${(await r.text()).slice(0, 300)}` }
  const json = await r.json()
  const choice = json.choices?.[0] ?? {}
  let text = strip(choice.message?.content ?? '')

  // Truncated output ends mid-sentence, and mid-number is worse than short: it reads as a figure.
  if (choice.finish_reason === 'length' && text) text = text.replace(/\s*\n?[^\n]*$/, '') + '\n…'

  // Nothing left means the whole budget went into reasoning. That is this provider being unusable
  // for this call, not an answer — 503 so the chain tries the next one.
  if (!text.trim()) return { ok: false, status: 503, error: `${name}: empty after reasoning` }
  return { ok: true, status: 200, model: name, text }
}

/**
 * Reasoning models emit their thinking inline in `content`, and it must never reach the reader —
 * it leaks the system prompt, and the router's JSON is unparseable with prose in front of it.
 * Handles the unterminated case too, which is what a truncated response looks like.
 */
function strip(text) {
  return String(text)
    .replace(/<(think|thinking|reasoning)>[\s\S]*?<\/\1>/gi, '')
    .replace(/^[\s\S]*?<\/(think|thinking|reasoning)>/i, '')
    .replace(/<(think|thinking|reasoning)>[\s\S]*$/i, '')
    .trim()
}

function safeParse(s) {
  try {
    return JSON.parse(s)
  } catch {
    return {}
  }
}
