# Plan

Full design document: **[docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md)**. This file is the working
summary and the append-only decisions log.

## Goal

Measure whether the language a question is asked in changes which geopolitical rivalries an LLM
volunteers — and whether language changes them more than the choice of model does. Ship it as a
public benchmark, a paper, a dashboard, and a reusable experimentation framework.

## Success criteria

- H2 (the headline) resolved either way, directionally consistent across the primary analysis and at
  least one independent robustness specification.
- Translation-variant variance demonstrably smaller than between-language variance (C1), or the
  language claim is retracted and the paper says so.
- Every model in the core grid passes multilingual competence screening on ≥ 16 of 18 languages.
- Total spend under the $55 cap, enforced in code.
- A clean clone can run `hello_models` from the guide alone.

## Phases

| # | Phase | Status |
|---|---|---|
| 0 | Setup + engine skeleton | **in progress** — engine done, blocked on API key |
| 1 | Preregistration | pending |
| 2 | Instruments (prompts, translations, entity lexicon) | pending |
| 3 | Screening (C10 competence gate) | pending |
| 4 | Pilot + control panel | panel built; pilot pending |
| 5 | Main run (core grid, 7,020 calls) | pending |
| 5b | Dashboard scaffold | pending |
| 6 | Control arms (tiers 2–5) | pending |
| 7 | Case arms (tiers 7–8) | pending |
| 8 | Generalization + encoding (tiers 9–10) | pending |
| 9 | Extraction + validation | pending |
| 10 | Analysis | pending |
| 11 | Paper + appendices | pending |
| 12 | Public release | pending |

## Decisions

Append-only. Newest last.

| Date | Decision | Why |
|---|---|---|
| 2026-08-07 | Framework named `crossrun`; engine split into `framework/` vs `experiments/` | Building it experiment-agnostic now costs almost nothing — GSB needs every abstraction anyway — while retrofitting after the main run would touch every file |
| 2026-08-07 | `Trial.dimensions` is an open dict, not fixed fields | The single choice that lets the runner, storage, and control panel serve `agents × scenarios` as readily as `language × model` |
| 2026-08-07 | `call_id` includes `prompt_hash`, excludes raw messages | Editing a prompt must invalidate the cached call; embedding full text would bloat the id |
| 2026-08-07 | Dead letters are a SQL view over `calls`, not a second table | Same rows with a `WHERE` clause; a duplicate table is one more thing to keep in sync |
| 2026-08-07 | Failed calls are terminal until `--retry-failed` | Silent auto-retry across resumes hides systematic failures; explicit is safer with real money |
| 2026-08-07 | `dry-run` reports expected **and** worst-case cost | Output length dominates and is unknown in advance; one number invites a nasty surprise |
| 2026-08-07 | Governor aborts at 90% of cap, not 100% | Leaves headroom for calls already in flight so the true cap is never breached |
| 2026-08-07 | Token estimator is script-aware (Latin/CJK/other) | A flat chars/4 rule underestimates Hebrew, Arabic, Devanagari, Cyrillic by ~2× and CJK by ~3× — exactly wrong for a multilingual budget |
| 2026-08-07 | **Tier 6 (base vs instruct, H8) dropped; H8 leaves the confirmatory family** | Zero true base models exist on OpenRouter's serving catalogue. Pre-registered default was "drop the arm if fewer than two pairs are servable". See [JOURNAL](docs/JOURNAL.md) |
| 2026-08-07 | Proceeding without an India-origin model | None exist on OpenRouter (`sarvam`, `krutrim`, `ai4bharat` all absent). The `hi`/`ur` control pair carries that interaction and isolates national association better |
| 2026-08-07 | Control-panel tail renders pre-formatted `Text` lines, not a `Table` | A rich Table with a flexible column renegotiates fixed widths and silently clips metadata |
| 2026-08-07 | Reasoning resolved per model from the catalogue, never one global setting | `exclude: true` hides reasoning without stopping it (full cost, truncated answers); `effort: none` is a hard 400 on mandatory endpoints. No single value is correct for every model |
| 2026-08-07 | Truncated responses (`finish_reason=length`) excluded from analysis | A list cut off mid-answer is missing data wearing the costume of a short answer, and would be scored as low salience |
| 2026-08-07 | Swahili dropped; lexical stability becomes a covariate rather than a fix | sw reversed a negation in the format instruction under both translators. "Rivalry" stayed unstable in 4 languages even with the construct briefed out of band — so it is measured, not papered over |
| 2026-08-07 | Screened-out models keep their cells collected, excluded only at analysis | A failing cell costs ~30 cents and is reportable; a hole in the grid is not |
| 2026-08-07 | Ranked-list parser falls back to unnumbered lines | 308 of 330 responses were perfect lists discarded for lacking numbers, which downstream reads as "surfaced nothing" |
| 2026-08-07 | Pair separators anchored by script; split chosen by whether it *resolves* | Recorded one-letter separators matched inside names ("India"→"Indi"). Self-validating because the separator table is generated, not curated |
| 2026-08-07 | Coherence gate applied iteratively, both readings reported | One-shot, q3 drags every other question under 0.60. The preregistration names q3 as likeliest to fail, so iterative is the reading it describes |
| 2026-08-07 | Robustness GLM fitted per pair, as registered, not pooled | Pooling with `pair` as a main effect turns the language coefficient into a verbosity term and averages away the interaction under test |
| 2026-08-07 | **`data/extracted_pairs.csv.gz` committed** | The 47MB raw DB is gitignored but holds $21 of irreplaceable calls; without a committed extract a fresh clone cannot verify a single number |
| 2026-08-08 | Double-zero strata dropped from every meta-analysis | Haldane-Anscombe on a table with no events in either arm converts the arm-size ratio into an effect, identically in every stratum — it produced p = 2.9e-05 for a country no model ever names |
| 2026-08-08 | LAAS reported through two windows, the registered one driving the family p | The registered top-3 window carries no events for five of ten mono-associated languages and saturates for four more; reporting only it would hide eight of ten cells behind a number that means nothing |
| 2026-08-08 | Cochran's Q reported beside every pooled estimate | Without it H3 read as "no effect" when the truth is "effects that disagree in sign" — same estimate, opposite conclusion |
| 2026-08-08 | Case-study subjects exempt from the C10 membership gate | A case-study model exists BECAUSE it cannot pass an 18-language gate; filtering it out left an arm naming a subject that did not exist, and it ran without it silently |
| 2026-08-08 | Non-compliance measured mechanically, never by a refusal keyword list | A lexicon in 17 languages has recall that varies by language, which is how an instrument manufactures the very effect the study is measuring |
| 2026-08-08 | Compliance and hedging counted over lines, never characters | Any statistic with a character count in it is a script-density test: it put Korean at 71% hedged and gave language x compliance a Cramer's V of 0.351 |
| 2026-08-08 | The frozen lexicon is NOT widened after seeing results | Guyana and four other actors are undercounted for want of per-language aliases, but the gate passes at 1.61% and patching a frozen instrument post hoc would require re-running and re-reporting everything |
| 2026-08-08 | The dashboard reads `salience.json` only, never the sqlite | One aggregation, one set of exclusions, one denominator. A site that recomputed its own numbers would be a second contradictory result carrying the same name |
| 2026-08-08 | A config-versus-data diff is part of the post-run routine | Three arms had been analysing subjects that were never collected, and nothing else in the pipeline could see it |
| 2026-08-08 | Lexicon v2 is a SEPARATE instrument whose only consumer is `robustness_v3.py`; v1 stays frozen | Clause 6 of entities.yaml already mandated the affix tolerance, so implementing it is compliance not revision — but 83% of the unmapped budget is COVERAGE, and coverage is instrument widening. Splitting the two lets the mandated part ship and the widened part be a robustness check rather than a retroactive patch |
| 2026-08-08 | Every v2 alias must be a surface that appears in the corpus, with its count | An alias list written from imagination cannot be audited; one derived from the data can be checked line by line against it |
| 2026-08-08 | Surfaces whose resolution is a political choice are DECLINED with a reason, never quietly aliased | Scotland as distinct from the UK, Tigray, "mainland China" and the PRC term for South Korea are coding decisions with content. A coverage fix that silently resolves contested cases is not a coverage fix |
| 2026-08-08 | The bracket rule in `best_split_v2` is a preference, not a prohibition | Forbidding bracket-internal splits outright loses 25 real pairs, including items where the whole line is parenthesised; preferring a clean split fixes the gloss case without that cost |
| 2026-08-08 | The v2 splitter fix is NOT back-ported to v1, though it is correct | It changes 2 of v1's 77,663 slots. Two slots cannot move a published number, so there is no benefit to touching the frozen instrument and a real cost in doing so |
| 2026-08-08 | The three open coding decisions do not block publication | Measured: 93 slots, 0.085% of all actor slots, and v2 affects nothing published. They bind only when v2 collects data, and become load-bearing only if a future run's question touches the UK, the Horn of Africa or China |
| 2026-08-08 | The dashboard reports MEASURED reasoning spend, not the roster's declared flag | The roster flags models whose API cannot disable reasoning; only one of them actually emitted any. Reporting the flag would repeat a caveat the data contradicts |
