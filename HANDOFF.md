# Handoff

*Written for someone with zero context. Last updated 2026-08-07.*

## Where things stand

The **engine is built and tested**; the **study has not been run**. Not a single paid API call has
been made yet.

This repo holds two things. `framework/` is `crossrun`, a general engine for running an experiment
grid across many AI models (or agents, or endpoints) with resumable execution and a hard budget cap.
`experiments/geopolitical_salience/` will hold GSB, the actual study — it does not exist yet. The
study's full design is in [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md) and was approved before any
code was written.

## What works right now

```bash
pip install -r requirements.txt
python -m pytest                                       # 46 pass
python crossrun.py sync                                # no key needed, public endpoint
python crossrun.py validate experiments/hello_models/
python crossrun.py dry-run  experiments/hello_models/  # spends nothing
```

`run` and `watch` are implemented and exercised end to end by `tests/test_runner.py` against a fake
subject, so the whole loop — queue, concurrency, resume, budget stop, storage, snapshots — is
verified without network access.

## The one thing blocking progress

**`OPENROUTER_API_KEY` is not set.** Copy `.env.example` to `.env` and add a key with a few dollars
of credit. Then:

```bash
python crossrun.py run experiments/hello_models/
```

12 calls, roughly one cent. That closes the Phase 0 gate ("hello_models completes and exports").
Watch it in a second terminal with `python crossrun.py watch hello_models`.

## Two findings that changed the plan

1. **Hypothesis H8 is dead.** The study intended to compare base models against their instruct
   siblings — the most causally clean part of the design. OpenRouter's serving catalogue contains
   **zero** true base models; the per-lab web pages that listed them include delisted entries. The
   pre-registered default ("drop the arm if fewer than two pairs are servable") was applied. H8 is
   out of the confirmatory family. Testing it would require running weights locally.
2. **No India-origin model exists on OpenRouter.** Expected, and the plan does not depend on it — the
   `hi` vs `ur` control pair carries that interaction across the existing 13 models.

Both are recorded in [docs/JOURNAL.md](docs/JOURNAL.md) and the decisions table in
[PLAN.md](PLAN.md). Neither was discovered after the fact; both surfaced during Phase 0 slug
resolution, which is exactly what that phase is for.

## What comes next

Phase 1 is preregistration — writing, committing, and hashing `PREREGISTRATION.md` **before** any
main-run call, with H8 already removed. Then Phase 2 builds the GSB experiment directory: canonical
English prompts, two independent translations into 23 languages with back-translation and equivalence
scoring, and the entity lexicon. See [TODO.md](TODO.md).

## Things not to break

- The budget cap is real money. `dry-run` before every paid run.
- `framework/` must not learn what a rivalry is. Domain logic goes in the experiment directory.
- Prompts are frozen files on disk, never generated at request time — otherwise the study measures
  translation variance instead of language effect.
- Reasoning tokens stay off. Uncapped, billed at output rate, not part of the construct.
