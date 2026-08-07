# Handoff

*Written for someone with zero context. Last updated 2026-08-07.*

## Where things stand

**The experiment has been run and analysed. The headline hypothesis is falsified, in the opposite
direction.** 10,283 calls, 0 failures, $21.21 spent.

`framework/` is `crossrun`, an experiment-agnostic engine. `experiments/geopolitical_salience/` is
GSB: which geopolitical rivalries a model volunteers when nothing is suggested to it, across 17
languages and 11 labs. Design in [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md), signed hypotheses in
[PREREGISTRATION.md](PREREGISTRATION.md), full narrative in [docs/JOURNAL.md](docs/JOURNAL.md).

## The result

H2 predicted that **prompt language** shapes what a model surfaces more than **model identity** does.
It is the other way round.

| comparison | mean RBO | 95% CI |
|---|---|---|
| same LANGUAGE, different model | 0.6833 | [0.6758, 0.6912] |
| same MODEL, different language | **0.7185** | [0.7114, 0.7254] |
| different both | 0.6515 | |

Difference −0.0352, CI [−0.0456, −0.0246]. Zero excluded, sign reversed. All six questions agree
independently (0/6 favour language; every CI excludes zero), so the result does not depend on how the
coherence gate resolved.

**It is not an artifact.** Two pre-registered controls rule that out:

- Serbian in Cyrillic vs Latin — same language, same country, script alone — agrees at RBO 0.804
  against a 0.699 baseline for unrelated languages. The pipeline detects language fine.
- Two independent translations of the same item agree at 0.7275 vs 0.6822 for two different
  languages, so the effect is not translation noise. That margin is small (0.045) and is reported
  as such rather than as a clean pass.

Language matters. Model matters more.

## Reproduce

```bash
pip install -r requirements.txt
python -m pytest                                             # 68 tests
python experiments/geopolitical_salience/analysis.py         # no API calls, reads the DB
```

`data/geopolitical_salience.sqlite` is gitignored (raw run data). Re-collect with
`python crossrun.py run experiments/geopolitical_salience/` — fully resumable, hard-capped at $45.

## What is left

Analysis beyond the headline: LAAS (H3), lab-origin (H4/H5), fingerprints (E2), refusal patterns
(E3), and the two robustness specifications the preregistration requires before the claim is final.
Seven of nine arms are collected but not yet analysed. Then paper, dashboard, findings page.
See [TODO.md](TODO.md).

## Six bugs that would each have produced a wrong answer

Every one was caught by a control or a diagnostic, not by luck.

1. `reasoning: {exclude: true}` does not disable reasoning — it hides it while still billing and
   still consuming `max_tokens`. First smoke test: 2 of 12 parseable, four empty strings.
2. "Rivalry" has no stable cross-linguistic equivalent (failed in 13 of 22 languages). Concrete
   behavioural framings survive translation; abstract relational nouns do not.
3. The parser discarded unnumbered lists — 308 of 330 perfect responses, which downstream reads as
   "this model surfaced nothing" rather than as a parse error.
4. Four Latin-centric bugs in the competence scorer, each depressing non-English scores specifically.
5. Unanchored one-letter separators cut country names apart ("India" → "Indi"), leaving 39.8% of
   actor slots unresolved. Fixed by anchoring per script and by choosing the split that *resolves*.
6. A 200 with a malformed JSON body escaped the retry loop and killed a 25-minute run.

The diagnostic that found most of them, and which generalises: **a language that fails across every
model is never a model problem — it is the instrument.**

## Things not to break

- The budget cap is real money. `dry-run` before every paid run.
- `framework/` must not learn what a rivalry is.
- Prompts are frozen files; never translate at request time.
- `experiment.yaml` / `arms.yaml` are generated — edit the inputs and rerun `build_config.py`.
- Thresholds are pre-registered. Fixing a measurement bug is legitimate; moving a threshold after
  seeing results is not. The journal records every scorer revision and which way it moved, because
  that sequence is what a reviewer should be able to audit.
