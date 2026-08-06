# GSB — project instructions

## What this is

Two deliverables in one repo:

1. **GSB** (`experiments/geopolitical_salience/`) — a pre-registered benchmark measuring which
   geopolitical rivalries an LLM volunteers, across 18 languages × 13 labs. Measures *representation
   and salience*, never which rivalry is objectively biggest.
2. **crossrun** (`framework/`) — the experiment-agnostic engine. GSB is its reference implementation.

Full design: [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md). What actually happened:
[docs/JOURNAL.md](docs/JOURNAL.md).

## Stack

Python 3.13 · httpx (async) · pydantic · stdlib sqlite3 · pandas/numpy/scipy/statsmodels · rich ·
matplotlib · jinja2. Dashboard (later): Vite + React + TS, static, deployed to Vercel.

No Postgres, no Supabase, no FastAPI. A ~14k-row frozen dataset does not need them.

## Commands

```bash
pip install -r requirements.txt
python crossrun.py sync                                   # refresh model catalogue + prices
python crossrun.py validate experiments/<name>/
python crossrun.py dry-run  experiments/<name>/ --tier 1  # projection only, spends nothing
python crossrun.py run      experiments/<name>/ --tier 1
python crossrun.py watch    <experiment_id>               # live control panel
python crossrun.py export   experiments/<name>/
python -m pytest
```

## Hard rules

- **Never start a paid run without `dry-run` first.** The budget cap is real money.
- **Reasoning tokens stay off** unless an experiment explicitly needs them — billed at output rate,
  no ceiling, and not part of the construct.
- **No Auto Router.** Every request names an explicit slug; open-weight models pin provider and
  quantization, or infrastructure drift masquerades as model behaviour.
- **Never parse destructively at write time.** Raw request and response go to storage verbatim.
- **Engine stays domain-free.** Anything that knows what a rivalry is belongs in the experiment
  directory, not in `framework/`.
- **No abstraction without a live caller.** Interfaces for future subjects are fine; unused
  implementations are not.
- **Prompts are frozen files.** Never translate or generate a prompt at request time.
- **A phase is not complete until `docs/phases/NN-*.md` is written** — including phases that fail
  their gate, which are the interesting ones.

## Conventions

- Conventional commits (`feat:`, `fix:`, `chore:`, `refactor:`, `docs:`, `test:`), atomic.
- `main` stays deployable; feature work on branches.
- Never commit `.env`, `data/*.sqlite`, or raw run data.
- Repo is **private** until the Phase 12 release gate, which is the author's explicit decision.
