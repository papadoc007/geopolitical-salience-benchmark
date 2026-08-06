# Phase 0 — Setup and engine skeleton

**Date:** 2026-08-07 · **Spend:** $0.00 · **Gate:** *13 slugs live; openness cited; India check
recorded; `hello_models` completes and exports* → **partially met, blocked on API key**

## Inputs

- Approved research plan ([docs/RESEARCH_PLAN.md](../RESEARCH_PLAN.md))
- Empty directory, Python 3.13.1, git 2.47, gh 2.86

## Commands run

```bash
git init
pip install httpx pydantic pyyaml rich pytest pytest-asyncio
python crossrun.py validate experiments/hello_models/
python crossrun.py sync experiments/hello_models/
python crossrun.py dry-run experiments/hello_models/
python -m pytest
```

## Outputs

| Artifact | State |
|---|---|
| `framework/` — engine (core, storage, cost, providers, subjects, runners, extractors, evaluators, metrics, reporting, CLI) | built |
| `experiments/hello_models/` — 12-call template + smoke test | built |
| `tests/` — 46 tests | all passing |
| `data/pricing.json` — 400-model catalogue snapshot | fetched 2026-08-06T22:16:32Z |
| Control panel | built and verified against a 300-call simulated run |
| `hello_models` executed | **not yet — no API key** |

## Gate results

**Slug resolution — pass.** All 15 roster slugs resolve at the planned prices. Two figures corrected
against the catalogue: `meta-llama/llama-4-maverick` output $0.800/M (plan said 0.696),
`minimax/minimax-m3` input $0.300/M (plan said 0.240). Neither moves the budget.

**Base/instruct pairs — fail, arm dropped.** Zero true base models exist in OpenRouter's serving
catalogue. The pre-registered default applied: Tier 6 dropped, H8 removed from the confirmatory
family. Full detail in [JOURNAL](../JOURNAL.md).

**India-origin model — none available.** `sarvam`, `krutrim`, `ai4bharat` all absent, as anticipated.
Also absent: `tiiuae`, `aleph-alpha`, `rakuten`. Proceeding without one; the `hi`/`ur` control pair
carries the interaction.

**`hello_models` end to end — blocked.** Requires `OPENROUTER_API_KEY`. The full execution loop is
nevertheless verified offline by `tests/test_runner.py` against a fake subject: queue construction,
seeded shuffle, per-subject concurrency, resume, failure handling, budget stop, and storage all
exercised without network access.

## Cost model check

`dry-run` on `hello_models` projects 660 input tokens across 12 calls, expected cost well under one
cent. The projection's accuracy against reality is the **Phase 4** gate (cost model within 20% of
actual), not this one.

## Carried forward

- Phase 1 preregistration must be written **without H8**.
- `:batch` slug verification (potential ~$4.4 saving) deferred to Phase 1; default remains "skip
  batch, absorb the cost".
