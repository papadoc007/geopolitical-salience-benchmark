# Changelog

Newest first.

## 2026-08-07 — Phase 0: engine

### Added
- `crossrun` framework: experiment-agnostic engine for running a grid across many AI subjects.
  - `core` — `Trial` with open dimensions dict and deterministic `call_id`, `Result`/`Usage`/
    `Provenance`, extractor/evaluator registry, pydantic `experiment.yaml` loader, prompt rendering
    from frozen files.
  - `storage` — SQLite in WAL mode, one row per terminal outcome, raw request/response preserved
    verbatim, dimensions as queryable JSON, dead letters as a view.
  - `cost` — hard governor aborting at 90% of cap from real `usage.cost`; script-aware token
    estimator; dry-run projection reporting expected and worst case.
  - `providers`/`subjects` — OpenRouter transport with retry/backoff, explicit provider pinning,
    reasoning disabled by default, full provenance capture.
  - `runners` — grid materialization, seeded shuffle, resume by `call_id`, per-subject and global
    concurrency, tier scheduling with graceful degradation under the governor.
  - `extractors`/`evaluators` — ranked list, ranked pairs, JSON, pass/fail, score, classification.
  - `metrics` — RBO (extrapolated), Jaccard@k, normalized Borda.
  - `reporting` — atomic run-state snapshots, dimension-generic live control panel, JSON/CSV export.
- CLI: `validate`, `dry-run`, `run`, `watch`, `status`, `export`, `sync`.
- `experiments/hello_models` — 12-call template that doubles as the framework smoke test.
- 46 tests.
- `docs/RESEARCH_PLAN.md`, `docs/JOURNAL.md`, session context files.

### Verified
- All 15 GSB roster slugs resolve against the live OpenRouter catalogue at the planned prices.

### Removed from scope
- **Tier 6 / hypothesis H8 (base vs instruct).** No true base models exist on OpenRouter's serving
  catalogue, so the arm cannot run. Pre-registered default applied; details in the journal.

## 2026-08-07 (later) — Phases 0–3 complete

### Added
- `PREREGISTRATION.md` — hypothesis hierarchy, thresholds, exclusion rules, falsifiers, signed
  before any measurement.
- `experiments/geopolitical_salience/` — frozen instruments (9 questions, 4 screening probes,
  22 languages × 2 independent translations), 147-entity lexicon with per-language aliases,
  month table, roster, generated grid config, translation pipeline, rivalry extractor,
  competence scorer.
- `framework/providers/catalogue.py` — model capabilities alongside prices.
- Truncation detection: `finish_reason` stored, counted, surfaced in the control panel.

### Fixed
- Reasoning resolved per model instead of one global setting. `exclude: true` bills for hidden
  tokens and truncates answers; `effort: "none"` is a hard error on mandatory endpoints.
- Parser no longer discards unnumbered lists (308 of 330 responses were being thrown away).
- Four Latin-centric bugs in the competence scorer, each depressing non-English scores.

### Changed
- Swahili dropped (18 → 17 core languages): its format instruction reversed a negation.
- Roster frozen at 11 of 15 models by the pre-registered screening gate.

## 2026-08-07 (final) — Main run and analysis

### Added
- `experiments/geopolitical_salience/analysis.py` — pre-registered analysis: coherence gate, H2,
  per-question robustness, C1 falsifier.
- Main run: 10,283 calls across nine arms, 0 failures, $21.21.

### Result
- **H2 falsified, direction reversed.** Same-language/different-model RBO 0.6833 vs
  same-model/different-language 0.7185; difference -0.0352, CI [-0.0456, -0.0246]. All six questions
  agree independently. Model identity predicts what a model surfaces better than prompt language.
- Coherence gate: primary construct is {q1, q2, q5}; q3 (conflict prediction) reclassified adjacent,
  as the preregistration anticipated.
- Controls confirm it is not an artifact: script-only sanity floor RBO 0.804 vs 0.699 baseline;
  translation-variant falsifier 0.7275 vs 0.6822.

### Fixed
- Unanchored one-letter pair separators were cutting country names apart; unmapped actor rate
  39.8% to 1.43%.
- A 200 with a malformed JSON body escaped the retry loop and killed a run.

## 2026-08-07 (close) — Robustness specifications

### Added
- `experiments/geopolitical_salience/robustness.py` — both pre-registered alternative
  specifications: per-pair presence/absence logistic, and Kendall W / Friedman on rankings.
- `data/extracted_pairs.csv.gz` — 73,346 extracted pair-rows, committed so every analysis is
  reproducible without the gitignored 47 MB raw database.

### Result
- **2/2 robustness specifications agree with the primary analysis.** Per pair: language mean
  chi2/df 1,352 and median SD 0.949 log-odds, model 2,449 and 1.240; model dominates 17 of 24
  pairs. Kendall W rater-matched: languages 0.7794 [0.7645, 0.7967] vs models 0.7441.
- Rejected the obvious alternative explanation that the model advantage is tail vocabulary:
  restricting RBO to the same 25 pairs gives -0.0359 against -0.0352 unrestricted.

### Fixed
- The presence/absence GLM was fitted pooled with `pair` as a main effect; the preregistration
  specifies per pair. Pooling constrains language to shift every pair identically, turning its
  coefficient into a verbosity term and averaging away the interaction under test. Refitted as
  registered, which resolved the ambiguity the pooled fit produced.

## 2026-08-07 (close) — C1 widened to the full roster

### Fixed
- Control arms sliced `all_subjects[:8]` — the first eight lines of `roster.yaml`, which is grouped
  by country. Every control arm went to US and Chinese models; Mistral, Cohere and Tencent got none.
  The C1 falsifier, which the entire language claim rests on, had been computed without a single
  European or Canadian model.
- The slice was taken before the C10 screening filter (which lived in `main()`, not `build_arms()`),
  so `qwen`'s screened-out slot evaporated and every "8-model" arm was really 7. The filter now lives
  in a shared `screened_roster()` used by both paths.

### Changed
- `c1_translation_variant` is exempt from subsetting and runs on all 11 models. `c2`/`c3`/`c7` keep a
  subset for cost and remain US/CN-skewed — now a stated limitation rather than an accident.
- 419 calls, $0.32. Totals now 10,702 calls, $31.84 all-in.

### Result
- The falsifier **strengthened**: 0.7317 vs 0.6777 (margin 0.054, n=187/1,496) against 0.7275 vs
  0.6822 (margin 0.045, n=119/952) before. H2 and both robustness specifications untouched — they
  read the core arm, which this did not modify.

