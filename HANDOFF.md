# Handoff

*Written for someone with zero context. Last updated 2026-08-07.*

## Where things stand

**Phases 0–3 are done. The study is instrumented, screened, and ready to run.** $2.55 of a $10 key
has been spent. The main run has not started, and cannot on this budget — see *Money* below.

Two things live here. `framework/` is `crossrun`, an experiment-agnostic engine for running a grid
across many AI models with resumable execution and a hard budget cap. `experiments/geopolitical_salience/`
is GSB, the study: which geopolitical rivalries a model volunteers when nothing is suggested to it,
across 17 languages and 11 labs. Design in [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md), signed
hypotheses in [PREREGISTRATION.md](PREREGISTRATION.md), what actually happened in
[docs/JOURNAL.md](docs/JOURNAL.md).

## Done

- Engine, 64 tests, live control panel (`crossrun watch`)
- Instruments frozen: 9 questions + 4 screening probes, translated into 22 languages twice by two
  independent labs, back-translated, equivalence-scored by two judges with the stricter winning
- 147-entity lexicon with per-language aliases in 23 languages; month table for the same
- Screening arm run: 1,320 calls, 0 failures, $1.754. **Roster frozen at 11 of 15 models.**

## Next command to run

```bash
python crossrun.py dry-run experiments/geopolitical_salience/ --tier 1
```

Then the pilot, then the core grid. Everything is resumable — kill it and rerun the same command.

## Money

| | |
|---|---|
| spent | $2.55 |
| remaining on the key | $7.45 |
| core grid (tier 1) | ~$14 |
| full grid, all 9 arms | ~$27 |

**The main run needs roughly $25–30 more credit.** Everything up to it is paid for and done.

## Four things that would have ruined the study, caught before it started

1. **`reasoning: {exclude: true}` does not disable reasoning** — it hides it while still billing and
   still consuming `max_tokens`. First smoke test returned 2 of 12 parseable answers, four of them
   empty strings. Now resolved per model from catalogue metadata. Never set this by hand.
2. **"Rivalry" has no stable cross-linguistic equivalent.** It failed equivalence in 13 of 22
   languages, splitting into *competition* or *enmity*. Stating the construct out of band to the
   translator halved it but did not fix it. `q4`/`q6`, which use concrete behavioural framings, are
   stable in all 22. Recorded as a pre-registered covariate in `construct_stability.yaml`.
3. **The parser discarded unnumbered lists** — 308 of 330 perfect responses thrown away, which
   downstream reads as "this model surfaced nothing", not as a parse error.
4. **Four Latin-centric bugs in the competence scorer**, each of which depressed non-English scores.
   In a study about language bias, the instrument had language bias.

The diagnostic that found the last two, and which is worth reusing: **a language failing across
every model is never a model problem — it is the gate.**

## Things not to break

- The budget cap is real money. `dry-run` before every paid run.
- `framework/` must not learn what a rivalry is. Domain logic lives in the experiment directory.
- Prompts are frozen files. Never translate at request time, or the study measures translation
  variance instead of language effect.
- `experiment.yaml` and `arms.yaml` are **generated** — edit `roster.yaml` / `languages.yaml` /
  `questions.yaml` and rerun `build_config.py`.
- Thresholds in `screening.py` are pre-registered. Fixing a measurement bug is legitimate; moving a
  threshold after seeing results is not.
