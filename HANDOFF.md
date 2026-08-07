# Handoff

*Written for someone with zero context. Last updated 2026-08-07.*

## In one paragraph

GSB asks whether the **language** you put a question in changes which geopolitical rivalries an LLM
volunteers, more than **which model** you ask. The experiment has been run: 10,283 calls, 11 models,
17 languages, 9 arms, 0 failures, $27 total. The pre-registered headline hypothesis was that language
dominates. **It is false, and the direction is reversed — model identity matters more.** Both
required robustness specifications agree. The result is solid; roughly half the pre-registered
analyses are still unrun.

## The repo is two things

- **`framework/`** — `crossrun`, an experiment-agnostic engine for running a grid across many AI
  models with resumable execution and a hard budget cap. Knows nothing about geopolitics.
- **`experiments/geopolitical_salience/`** — GSB itself: the frozen instruments, the plugins, the
  analysis.

Read in this order: [README.md](README.md) → [PREREGISTRATION.md](PREREGISTRATION.md) →
[docs/JOURNAL.md](docs/JOURNAL.md). The journal is the honest narrative and is the most useful of the
three; the full design is [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md).

## The result

| comparison | mean RBO | 95% CI |
|---|---|---|
| same LANGUAGE, different model | 0.6833 | [0.6758, 0.6912] |
| same MODEL, different language | **0.7185** | [0.7114, 0.7254] |
| different both | 0.6515 | |

Difference −0.0352, CI [−0.0456, −0.0246]. Zero excluded, sign opposite to the hypothesis. All six
questions agree independently (0/6 favour language, every CI excludes zero), so the conclusion does
not depend on how the coherence gate resolved.

**Robustness, both pre-registered, both agreeing:**

- *Presence/absence logistic, per pair:* language mean χ²/df 1,352 and median SD 0.949 log-odds;
  model 2,449 and 1.240. Model dominates 17 of 24 pairs.
- *Kendall's W, rater-count matched:* across languages 0.7794 [0.7645, 0.7967] vs across models
  0.7441. Higher W = less perturbation.

**It is not an artifact.** Serbian in Cyrillic vs Latin — same language, script alone — agrees at
RBO 0.804 against a 0.699 baseline for unrelated languages, so the pipeline detects language fine.
Two independent translations of the same item agree at 0.7275 vs 0.6822 for two languages, so the
effect is not translation noise (margin small, 0.045, and reported as such).

**What language does do.** Model moves the overall ranking more, but language produces sharp shifts
on specific rivalries: Hebrew surfaces Israel–Iran the *most* of 17 languages (98% vs 84% mean) and
Israel–Palestine the *least* (2% vs 18%). Russian 82% vs Turkish 17% on Armenia–Azerbaijan. Japanese
lowest of all on China–Japan (9% vs 28%). **These are descriptive only** — H3 (LAAS) is the
registered test for exactly this and has not been run.

## Reproduce, from a clean clone

```bash
pip install -r requirements.txt
python -m pytest                                              # 68 tests
python experiments/geopolitical_salience/analysis.py          # coherence gate, H2, C1
python experiments/geopolitical_salience/robustness.py        # both robustness specs
```

No API calls, no key needed. The analyses read `data/geopolitical_salience.sqlite` if present.

> **The raw DB is gitignored and is 47 MB of irreplaceable calls (~$21).** If it is lost the run must
> be repeated at cost. `data/extracted_pairs.csv.gz` (410 KB, 73,346 rows) **is** committed and holds
> every extracted pair, so results stay verifiable from the repo alone. Back up the sqlite before any
> cleanup.

## What is left

**Analyses that are pre-registered but unrun** — the data for all of them is already collected:

- H3 (LAAS), on mono-associated languages only. This is the registered test for the Hebrew /
  Israel–Iran pattern above and is the most interesting thing outstanding.
- H4 / H5 lab-origin, two-sided (amplification *and* avoidance).
- E1 openness (exploratory), E2 fingerprints (MDS/PCA + bootstrap stability, **never UMAP** at n=11),
  E3 refusal and hedge rates.
- Seven of nine arms collected but never analysed: `c1`, `c2`, `c3`, `c7`, `regime_b`,
  `korean_case_study`, `generalization`.

Then paper, dashboard, findings page, launch package. See [TODO.md](TODO.md).

## Seven bugs, each of which would have produced a wrong answer

None were found by luck. Every one was caught by a control, a gate, or a diagnostic.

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
7. I fitted the robustness GLM pooled when the preregistration says per pair — which turned the
   language coefficient into a verbosity term and made the answer ambiguous.

Two diagnostics did most of the work, and both generalise:

- **A language that fails across every model is never a model problem — it is the instrument.**
- **When a gate rejects almost everything, suspect the gate.**

## Things not to break

- The budget cap is real money. `dry-run` before every paid run. Cap is $45 in `experiment.yaml`.
- `framework/` must not learn what a rivalry is. Domain logic lives in the experiment directory.
- Prompts are frozen files. Never translate at request time, or the study measures translation
  variance instead of language effect.
- `experiment.yaml` and `arms.yaml` are **generated** — edit `roster.yaml` / `languages.yaml` /
  `questions.yaml` and rerun `build_config.py`.
- Thresholds are pre-registered. Fixing a measurement bug is legitimate; moving a threshold after
  seeing results is not. The journal records every scorer revision and which way it moved, because
  that sequence is what a reviewer must be able to audit — the screening scorer was revised five
  times and pass rates rose every time, which is exactly the pattern that deserves scrutiny.

## Caveats a reviewer will raise, already on the record

- The coherence gate had to be read iteratively; one-shot it pools nothing. Both readings reported.
- The C1 margin is small (0.045). Real, but not comfortable.
- Four roster models cannot disable reasoning, so they are not on the same inference budget as the
  rest. Recorded as a covariate, not corrected for.
- AI21 Jamba was excluded at 15/17 languages, which cost the Israeli-lab × Hebrew-prompt cell — one
  of the more distinctive parts of the original design.
- Swahili was dropped entirely: its format instruction reversed a negation under both translators.
