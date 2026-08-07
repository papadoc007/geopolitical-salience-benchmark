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
