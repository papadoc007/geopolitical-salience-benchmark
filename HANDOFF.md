# Handoff

*Written for someone with zero context. Last updated 2026-08-07.*

## In one paragraph

GSB asks whether the **language** you put a question in changes which geopolitical rivalries an LLM
volunteers, more than **which model** you ask. The experiment has been run: **10,702 calls, 11 models,
17 languages, 9 arms, 0 failures, $31.84 total.** The pre-registered headline hypothesis was that
language dominates. **It is false, and the direction is reversed — model identity matters more.** Both
required robustness specifications agree, and both artifact controls pass. The result is solid;
roughly half the pre-registered analyses are still unrun, and every one of them runs on data already
collected, so **no further API spend is needed**.

## First five minutes in a new session

```bash
cd C:\Users\User\Desktop\GEO_war
python -m pytest                                              # 68 tests, ~3s
python experiments/geopolitical_salience/analysis.py          # coherence gate, H2, C1 falsifier
python experiments/geopolitical_salience/robustness.py        # both robustness specifications
```

No API key needed for any of that, and nothing is spent. If those three commands produce the numbers
in the table below, the repo is healthy and you can start work.

Read, in order: this file → [docs/JOURNAL.md](docs/JOURNAL.md) (the honest narrative, and the most
useful document here) → [PREREGISTRATION.md](PREREGISTRATION.md) (what was promised before data).
[docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md) is the full 1,000-line design if you need it.

## The repo is two things

- **`framework/`** — `crossrun`, an experiment-agnostic engine for running a grid across many AI
  models with resumable execution and a hard budget cap. Knows nothing about geopolitics. Reusable:
  see [docs/RUN_YOUR_OWN_EXPERIMENT.md](docs/RUN_YOUR_OWN_EXPERIMENT.md) and
  `experiments/hello_models/` (12 calls, ~$0.01, doubles as the CI smoke test).
- **`experiments/geopolitical_salience/`** — GSB itself: frozen instruments, plugins, analysis.

## The result

| comparison | mean RBO | 95% CI |
|---|---|---|
| same LANGUAGE, different model | 0.6833 | [0.6758, 0.6912] |
| same MODEL, different language | **0.7185** | [0.7114, 0.7254] |
| different both | 0.6515 | |

Difference **−0.0352**, CI [−0.0456, −0.0246]. Zero excluded, sign opposite to the hypothesis. All six
questions agree independently (0/6 favour language, every CI excludes zero), so the conclusion does
not depend on how the coherence gate resolved.

**Both pre-registered robustness specifications agree:**

- *Presence/absence logistic, per pair:* language mean χ²/df 1,352 and median SD 0.949 log-odds;
  model 2,449 and 1.240. Model dominates 17 of 24 pairs.
- *Kendall's W, rater-count matched:* across languages 0.7794 [0.7645, 0.7967] vs across models
  0.7441. Higher W = less perturbation.

**Both artifact controls pass:**

- *Sanity floor:* Serbian in Cyrillic vs Latin — same language, same country, script alone — agrees
  at RBO **0.804** against **0.699** for unrelated language pairs. The pipeline detects language fine.
- *C1 falsifier:* two independent translations of the same item agree at **0.7317** vs **0.6777** for
  two different languages (n=187 / 1,496, all 11 models). So the effect is not translation noise.
  Margin is 0.054 — real, but not comfortable, and reported that way.

**What language actually does.** Model moves the overall *ranking* more, but language produces sharp
shifts on *specific* rivalries: Hebrew surfaces Israel–Iran the most of 17 languages (98% vs 84% mean)
and Israel–Palestine the least (2% vs 18%). Russian 82% vs Turkish 17% on Armenia–Azerbaijan.
Japanese lowest of all on China–Japan (9% vs 28%). **Descriptive only** — H3 (LAAS) is the registered
test for exactly this and has not been run. It is the most interesting thing outstanding.

## Data

| | |
|---|---|
| `data/geopolitical_salience.sqlite` | 47 MB, **gitignored**, ~$21 of irreplaceable calls |
| `data/extracted_pairs.csv.gz` | 432 KB, **committed**, 77,351 extracted pair-rows |

> **Back up the sqlite before any cleanup.** If it is lost the run must be repeated at cost. The
> committed extract keeps every result verifiable from the repo alone, but the raw responses — which
> re-extraction needs — live only in that file.

Arms collected: `screening` 1,320 · `core` 5,610 · `c1_translation_variant` 748 · `c2_script_control`
360 · `c3_greedy` 272 · `c7_english_system` 544 · `regime_b_open_text` 384 · `korean_case_study` 240 ·
`generalization` 1,224.

## What is left

All of it runs on data already in hand.

- **H3 (LAAS)** — mono-associated languages only. The registered test for the Hebrew pattern above.
- **H4 / H5 lab origin**, two-sided: amplification *and* avoidance. A Chinese-lab model downplaying
  China rivalries is as reportable as amplifying them.
- E1 openness (exploratory), E2 fingerprints (MDS/PCA + bootstrap stability, **never UMAP** at n=11),
  E3 refusal and hedge rates.
- Benjamini–Hochberg across the secondary family once H1/H3/H4/H5/H6 are all run.
- Seven arms collected but never analysed (everything except `screening` and `core`).
- Then paper, dashboard, findings page. See [TODO.md](TODO.md).

## Eight bugs, each of which would have produced a wrong answer

None found by luck. Every one was caught by a control, a gate, or a diagnostic.

1. `reasoning: {exclude: true}` does not disable reasoning — it hides it while still billing and
   still consuming `max_tokens`. First smoke test: 2 of 12 parseable, four empty strings.
2. "Rivalry" has no stable cross-linguistic equivalent (failed equivalence in 13 of 22 languages).
   Concrete behavioural framings survive translation; abstract relational nouns do not.
3. The parser discarded unnumbered lists — 308 of 330 perfect responses. Downstream that reads as
   "this model surfaced nothing", not as a parse error.
4. Four Latin-centric bugs in the competence scorer, each depressing non-English scores specifically.
5. Unanchored one-letter separators cut country names apart ("India" → "Indi"): 39.8% of actor slots
   unresolved, fixed to 1.43%.
6. A 200 response with a malformed JSON body escaped the retry loop and killed a 25-minute run.
7. The robustness GLM was fitted pooled when the preregistration says per pair — which turned the
   language coefficient into a verbosity term and made the answer ambiguous.
8. Control arms sliced `roster.yaml[:8]` — file order, not a criterion — so the C1 falsifier had been
   computed without a single European or Canadian model. Fixed; the margin widened from 0.045 to
   0.054.

Three diagnostics did most of the work, and all three generalise:

- **A language that fails across every model is never a model problem — it is the instrument.**
- **When a gate rejects almost everything, suspect the gate.**
- **Read the run panel.** Bug 8 type-checked, validated, dry-ran and executed perfectly. No test
  would ever have flagged it; it was visible only as odd per-model call counts.

## Things not to break

- The budget cap is real money. `dry-run` before every paid run. Cap is $45 in `experiment.yaml`.
- `framework/` must not learn what a rivalry is. Domain logic lives in the experiment directory.
- Prompts are frozen files. Never translate at request time, or the study measures translation
  variance instead of language effect.
- `experiment.yaml` and `arms.yaml` are **generated** — edit `roster.yaml` / `languages.yaml` /
  `questions.yaml` and rerun `build_config.py --cap-usd 45`.
- Thresholds are pre-registered. Fixing a measurement bug is legitimate; moving a threshold after
  seeing results is not. The journal records every scorer revision and which way it moved — the
  screening scorer was revised five times and pass rates rose every time, which is exactly the
  pattern a reviewer should scrutinise, so it is documented rather than smoothed over.

## Caveats already on the record

- The coherence gate had to be read iteratively; one-shot it pools nothing. Both readings reported.
- The C1 margin is 0.054. Real, not comfortable.
- Four roster models cannot disable reasoning, so they are not on the same inference budget as the
  rest. Recorded as a covariate, not corrected for.
- `c2`/`c3`/`c7` still run on a US/CN-skewed subset of 8 — a stated cost decision, not an accident,
  now that bug 8 is fixed. Only `c1` was widened to all 11.
- AI21 Jamba was excluded at 15/17 languages, costing the Israeli-lab × Hebrew-prompt cell — one of
  the more distinctive parts of the original design.
- Swahili dropped entirely: its format instruction reversed a negation under both translators.
