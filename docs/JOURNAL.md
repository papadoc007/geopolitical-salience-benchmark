# Lab notebook

Written as the work happens. Dead ends included — a notebook that records only successes is not a
notebook.

---

## 2026-08-07 — Phase 0: engine skeleton and slug resolution

**Built.** The `crossrun` engine: `Trial`/`Result`/registry/config, SQLite (WAL) storage, cost
governor, OpenRouter provider and subject, grid runner with resume and tier scheduling, run-state
snapshots, the live control panel, export, CLI, and `experiments/hello_models`. 46 tests pass.

**Verified against the live catalogue** (`/api/v1/models`, 400 models, fetched 2026-08-06T22:16Z).

All 15 roster slugs resolve, at the prices the plan assumed:

| Slug | $/M in | $/M out |
|---|---|---|
| `openai/gpt-5.6-sol` | 5.000 | 30.000 |
| `anthropic/claude-opus-5` | 5.000 | 25.000 |
| `google/gemini-3.6-flash` | 1.500 | 7.500 |
| `x-ai/grok-4.5` | 2.000 | 6.000 |
| `meta-llama/llama-4-maverick` | 0.200 | 0.800 |
| `qwen/qwen3.8-max` | 2.000 | 6.000 |
| `deepseek/deepseek-v4-flash-0731` | 0.090 | 0.180 |
| `moonshotai/kimi-k3` | 3.000 | 15.000 |
| `z-ai/glm-5.2` | 0.546 | 1.716 |
| `minimax/minimax-m3` | 0.300 | 1.200 |
| `mistralai/mistral-medium-3-5` | 1.500 | 7.500 |
| `ai21/jamba-large-1.7` | 2.000 | 8.000 |
| `cohere/command-a` | 2.500 | 10.000 |
| `upstage/solar-pro-3` | 0.150 | 0.600 |
| `tencent/hy3` | 0.132 | 0.528 |

Two plan figures were slightly off and are corrected here: `llama-4-maverick` output is $0.800/M
(plan said 0.696) and `minimax-m3` input is $0.300/M (plan said 0.240). Both are rounding-level and
do not move the budget.

### Finding 1 — the base-vs-instruct arm (H8) is not runnable. Tier 6 is dropped.

The plan named three base/instruct pairs, sourced from OpenRouter's per-lab web pages. Checked
against the serving catalogue:

| Slug | In catalogue |
|---|---|
| `meta-llama/llama-3.1-405b` | **no** |
| `meta-llama/llama-3.1-405b-instruct` | **no** |
| `meta-llama/llama-3-70b` | **no** |
| `meta-llama/llama-3-70b-instruct` | **no** |
| `mistralai/mixtral-8x22b` | **no** |
| `mistralai/mixtral-8x22b-instruct` | yes |

A broader sweep found **zero** true base models: no slug contains "base", and the only
base/instruct-shaped sibling pairs in the whole catalogue are `openai/gpt-3.5-turbo` ↔
`-instruct` and `openai/gpt-5.2` ↔ `-chat`. Neither is a pre-trained base model; both members of
each pair are post-trained.

The lab pages evidently list delisted historical models. `/api/v1/models` is what actually serves,
and it is the authority.

**Consequence.** The pre-registered default applies verbatim — *"drop the arm entirely if fewer than
two pairs are servable."* Tier 6 is dropped and **H8 leaves the confirmatory hypothesis family**.
H8 could only be tested by running weights locally, which is out of scope for this budget. This is
recorded before preregistration is signed, so it is a design constraint, not a post-hoc exclusion.
Frees ≈ $2.5.

### Finding 2 — no India-origin model exists on OpenRouter.

Searched `sarvam`, `krutrim`, `ai4bharat`: no hits. Also absent: `tiiuae` (UAE), `aleph` (Germany),
`rakuten` (Japan). Present from the non-US/CN wish-list: `upstage/solar-pro-3` (Korea) only.

The plan anticipated this and does not depend on it: the India × Hindi interaction is carried by the
`hi` vs `ur` control pair across the existing 13 models, which isolates national association from
linguistic content better than a single Indian model would have.

### Finding 3 — the `Table` layout bug in the control panel, for the record.

The live tail initially rendered every metadata column as `…`. Cause: a rich `Table` with one
flexible column renegotiates the fixed widths to fit, silently clipping. Fixed by rendering each row
as a single pre-formatted `Text` line instead of a table row. Cosmetic, but it would have made the
overnight run unreadable, which is the one thing the panel exists to prevent.

**Open / blocking.** `OPENROUTER_API_KEY` is not set, so `hello_models` has not been executed. That
is the remaining Phase 0 gate: *"hello_models completes and exports."*
