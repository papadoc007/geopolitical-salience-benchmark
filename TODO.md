# TODO

## Now

- [ ] **Add `OPENROUTER_API_KEY` to `.env`** — blocks the Phase 0 gate (author action)
- [ ] Run `hello_models` end to end (12 calls, ~$0.01) and export — closes Phase 0
- [ ] Capture a control-panel screenshot into `docs/media/` during that run

## Next

- [ ] Write and hash `PREREGISTRATION.md` (Phase 1) — hypothesis hierarchy without H8, thresholds
      (ρ̄ ≥ 0.60, screening composite ≥ 70 / ≥ 16-of-18, extraction α ≥ 0.80, E4 decode gate ≥ 80%),
      exclusion rules, falsifiers, robustness decision rule
- [ ] Build `experiments/geopolitical_salience/`: canonical English prompts Q1–Q6, G1–G2, S1–S3
- [ ] Translation pipeline — 2 independent translations × 23 languages, back-translation,
      equivalence scoring ≥ 4/5, freeze
- [ ] Author verifies `he` and `en` translations by hand
- [ ] `entities.yaml` v1 with per-language, per-script aliases
- [ ] Rivalry-pair extractor + normalizer as experiment-local plugins
- [ ] Screening plugin (C10 composite: P1 fidelity, P2 format, S1 recall, S2 negation, S3 comprehension)

## Blocked

- [ ] H8 base-vs-instruct arm — **not runnable on OpenRouter**, no true base models exist. Would
      require running weights locally; out of scope for this budget. See [JOURNAL](docs/JOURNAL.md)

## Someday

- [ ] `:batch` slug support (50% off on Opus/Sol) — verify batch works on the standard endpoint
- [ ] Additional `Subject` implementations (Ollama, raw HTTP, agents) — only when a caller exists
- [ ] `docs/RUN_YOUR_OWN_EXPERIMENT.md` polish for the public release

## Done

- [x] Framework core: `Trial`, `Result`, registry, config, prompt rendering
- [x] SQLite storage in WAL mode with deterministic ids, resume, dead-letter view
- [x] Cost governor + script-aware dry-run projection
- [x] OpenRouter provider and subject with retries, pinning, provenance capture
- [x] Grid runner: tiers, seeded shuffle, resume, concurrency, budget stop
- [x] Extractors, evaluators, RBO/Jaccard/Borda metrics
- [x] Run-state snapshots + live control panel + export
- [x] CLI (`validate` / `dry-run` / `run` / `watch` / `status` / `export` / `sync`)
- [x] `experiments/hello_models` template and smoke test
- [x] 46 tests passing
- [x] Verified all 15 roster slugs and prices against the live catalogue
