# Handoff

*Written for someone with zero context. Last updated 2026-08-08.*

## In one paragraph

GSB asks whether the **language** you put a question in changes which geopolitical rivalries an LLM
volunteers, more than **which model** you ask. The experiment is run and **every pre-registered
analysis is complete**: 11,164 grid calls, 12 models, 22 languages, 9 arms, 0 failures, $22.74, plus
4,759 double-coding calls at $0.55 for the extraction gate. The headline hypothesis was that
language dominates. **It is false and the direction is reversed — model identity matters more** —
and the same holds outside geopolitics entirely. Language is not inert: H1 is supported on every
model in the roster. No further API spend is needed for any result. What is left is publication:
the paper, a findings page, a license, and deployment.

## First ten minutes in a new session

```bash
cd C:\Users\User\Desktop\GEO_war
python -m pytest                                              # 87 tests, ~5s
python experiments/geopolitical_salience/analysis.py          # coherence gate, H2, C1
python experiments/geopolitical_salience/robustness.py        # both robustness specifications
python experiments/geopolitical_salience/secondary.py         # H1, H3, H4, H5, H6 + BH  (~3 min)
python experiments/geopolitical_salience/exploratory.py       # E1, E2, E3               (~5 min)
python experiments/geopolitical_salience/arms.py              # all seven control arms   (~4 min)
```

No API key needed for any of that, and nothing is spent. `validate_extraction.py` is the one module
that costs money; its results are already committed and its raw codings are cached, so re-running it
re-issues nothing.

The dashboard:

```bash
python experiments/geopolitical_salience/export_bundle.py
cd dashboard && npm install && npm run sync && npm run check && npm run dev
```

Read, in order: this file → [docs/JOURNAL.md](docs/JOURNAL.md) (the honest narrative, and the most
useful document here) → [PREREGISTRATION.md](PREREGISTRATION.md) (what was promised before data) →
`docs/phases/10`–`12` (what the last stretch actually did).

## The repo is three things

- **`framework/`** — `crossrun`, an experiment-agnostic engine for running a grid across many AI
  models with resumable execution and a hard budget cap. Knows nothing about geopolitics.
- **`experiments/geopolitical_salience/`** — GSB itself: frozen instruments, plugins, and six
  analysis modules.
- **`dashboard/`** — a static site that recomputes the headline in the browser over any slice, and
  offers every number as a download. `.claude/skills/cross-model-experiment/` and
  [docs/AGENT_KIT.md](docs/AGENT_KIT.md) are the replication kit for someone doing this to a
  different question.

## The result

| comparison | mean RBO | 95% CI |
|---|---|---|
| same LANGUAGE, different model | 0.6833 | [0.6758, 0.6912] |
| same MODEL, different language | **0.7185** | [0.7114, 0.7254] |
| different both | 0.6515 | |

Difference **−0.0352**, CI [−0.0456, −0.0246]. Zero excluded, sign opposite to the hypothesis. All
six questions agree independently. Both pre-registered robustness specifications agree. Greedy
decoding, an English system prompt and free prose all agree — and free prose *widens* the gap to
−0.101, so the ranked-list instruction was not producing the effect.

**And it is not about geopolitics.** On threats (−0.054), historical events (−0.059) and scientific
discoveries (−0.018), model identity wins too, every interval excluding zero.

### The rest of the family

- **H1 supported on all 11 models** — pooled η² 0.198 against a null p95 of 0.066, every model
  exceeding its own null at the permutation floor. The only secondary hypothesis to survive
  Benjamini–Hochberg. Without it the headline reads as "language does nothing", which is false.
- **H3 is heterogeneous, not null.** Q p = 1.5e-04, I² = 0.82. Hebrew +1.68 and Ukrainian +1.42
  raise their own actors; Hindi −1.76 and Japanese −1.05 lower theirs. A pooled estimate averages a
  real signed pattern into nothing.
- **H4/H5 null where estimable**, not estimable for France and Canada — neither is named as a
  rivalry principal often enough to carry a contrast. The US contrast is not constant across prompt
  languages (Q p = 0.016), which H5 is the registered test for and cannot reach: US and Canadian
  labs have no home-language cell distinct from the default.
- **E2 is a clean negative.** With language held at English, models do not cluster by country
  (p = 0.70) or openness (p = 0.18); co-assignment stability 0.53 at k = 3.
- **Extraction gates all cleared.** α 0.920–0.972 lexicon path, 0.919–0.942 free-text path, unmapped
  rate 1.61%.

## Data

| | |
|---|---|
| `data/geopolitical_salience.sqlite` | ~49 MB, **gitignored**, $22.74 of irreplaceable calls |
| `data/extraction_validation.jsonl` | 4,759 raw codings, **gitignored**, $0.55, resumable |
| `data/extracted_pairs.csv.gz` | **committed**, extracted pair-rows |
| `dashboard/public/data/` | **committed** — the published bundle; every number checkable from the repo alone |

> **Back up the sqlite before any cleanup.** If it is lost the run must be repeated at cost. The
> committed bundle keeps every result verifiable, but re-extraction needs the raw responses.

## What is left

None of it needs an API key.

- **The paper.** Structure is settled by the analysis order; the phase documents carry the
  narrative.
- **Findings page, launch package, license**, and deploying the dashboard to Vercel.
- `crossrun verify-claims` — a claims ledger that fails the build when a public sentence has no
  backing statistic in `findings.json`.
- Per-language aliases for Guyana, Somalia, Sudan, Haiti and the Soviet Union. **Before a future run
  collects data, never after** — the gate passes at 1.61% and widening a frozen instrument post hoc
  would mean re-running and re-reporting everything.

## Twelve bugs, each of which would have produced a wrong answer

None found by luck. Every one was caught by a control, a gate, a diagnostic, or a config-versus-data
diff.

1. `reasoning: {exclude: true}` does not disable reasoning — it hides it while still billing and
   still consuming `max_tokens`.
2. "Rivalry" has no stable cross-linguistic equivalent (failed equivalence in 13 of 22 languages).
3. The parser discarded unnumbered lists — 308 of 330 perfect responses.
4. Four Latin-centric bugs in the competence scorer, each depressing non-English scores specifically.
5. Unanchored one-letter separators cut country names apart: 39.8% of actor slots unresolved.
6. A 200 response with a malformed JSON body escaped the retry loop and killed a 25-minute run.
7. The robustness GLM was fitted pooled when the preregistration says per pair.
8. Control arms sliced `roster.yaml[:8]` — file order, not a criterion.
9. Haldane–Anscombe on a double-zero 2×2 turned the arm-size ratio into p = 2.9e-05 for a country
   no model ever names.
10. Cochran's Q was not reported beside pooled estimates, so a signed heterogeneous pattern read as
    a null.
11. `korean_case_study` named a subject the competence filter had removed from `experiment.yaml`,
    so the arm ran without the model it exists to measure — and returned a plausible result anyway.
12. Hedging measured in characters is a test of script density: it put Korean at 71% hedged and gave
    language × compliance a Cramér's V of 0.351. Over prose lines, 98.5% compliant and V = 0.071.

Four diagnostics did most of the work, and all four generalise:

- **A condition that fails across every model is never a model problem — it is the instrument.**
- **When a gate rejects almost everything, suspect the gate.**
- **Read the run panel.** Bugs 8 and 11 type-checked, validated, dry-ran and executed perfectly.
- **Diff the config against the data after every run.** Configured subjects versus subjects with
  rows. Five lines, and it catches an entire bug class.

## Things not to break

- The budget cap is real money. `dry-run` before every paid run. Itay has standing approval for
  spends under $10; above that, ask.
- `framework/` must not learn what a rivalry is.
- Prompts and `entities.yaml` are frozen files. Never translate at request time, and do not widen
  the lexicon after seeing results.
- `experiment.yaml` and `arms.yaml` are **generated** — edit `roster.yaml` / `languages.yaml` /
  `questions.yaml` and rerun `build_config.py --cap-usd 45`.
- The dashboard's TypeScript RBO is a port. `npm run check` pins it to 44 Python-generated fixtures;
  if it drifts, the site becomes a second contradictory result carrying the same name.
- Thresholds are pre-registered. Fixing a measurement bug is legitimate; moving a threshold after
  seeing results is not.

## Caveats already on the record

- **C1 fails per language for `hi` and `ja`** — two independent translations of one item agree less
  than two different languages do. Those are exactly the two languages carrying H3's significant
  negatives, and the analysis output and dashboard both say so on the row.
- The registered LAAS window carries no events for five of ten mono-associated languages; a
  non-saturating window is reported beside it and labelled.
- The C1 pooled margin is 0.054. Real, not comfortable.
- Four roster models cannot disable reasoning; recorded as a covariate, not corrected for.
- `c2`/`c3`/`c7` run on a US/CN-skewed subset of 8 — a stated cost decision.
- AI21 Jamba was excluded at 15/17 languages, costing the Israeli-lab × Hebrew-prompt cell.
- Swahili dropped entirely: its format instruction reversed a negation under both translators.
- Guyana, Somalia, Sudan, Haiti and the Soviet Union are undercounted for want of per-language
  aliases. The gate passes at 1.61%; the consequence is named rather than patched.
