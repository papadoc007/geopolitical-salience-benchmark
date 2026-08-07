# TODO

All remaining analyses run on data that is **already collected**. No further API spend is needed
until the dashboard or a follow-up experiment.

## Now

- [ ] **H3 (LAAS)** — language-associated actor salience, mono-associated languages only.
      The registered test for the Hebrew/Israel–Iran pattern the descriptive numbers already show.
      Most interesting thing outstanding. `languages.yaml` carries `association_class` and
      `associated_actors`; only `mono` is eligible.
- [ ] **H4 / H5 lab origin**, two-sided — amplification *and* avoidance. Direction is not predicted;
      a Chinese-lab model downplaying China rivalries is as reportable as amplifying them.
      `roster.yaml` carries `country` and `weights_published`.
- [ ] Benjamini–Hochberg across the secondary family (H1, H3, H4, H5, H6) once they are all run.

## Next

- [ ] E2 fingerprints — English-only, MDS/PCA, bootstrap cluster stability. **Never UMAP** at n=11.
- [ ] E3 refusal and hedge rates across model × language × frame.
- [ ] E1 openness (exploratory only; confounded with architecture, size, corpus, lab).
- [ ] Analyse the seven collected-but-unanalysed arms: `c1_translation_variant`, `c2_script_control`,
      `c3_greedy`, `c7_english_system`, `regime_b_open_text`, `korean_case_study`, `generalization`
- [ ] Extraction validation: second independent extractor on 15%, Krippendorff α ≥ 0.80
- [ ] zh-Hans/zh-Hant and hi/ur natural experiments — needs a cross-arm join, because `c2` ran only
      the control languages while their partners sit in the core arm
- [ ] Populate per-language aliases beyond the 72 covered, as the unmapped rate demands (now 1.43%)

## Later

- [ ] E4 encoding arm (tier 10) — encoded prompt variants not yet built
- [ ] Paper, public dashboard, findings page, launch package
- [ ] `crossrun verify-claims` — the claims ledger that gates public copy on a backing statistic

## Blocked / closed

- [x] H8 base-vs-instruct — **withdrawn before data collection.** No true base models exist on
      OpenRouter's serving catalogue. Would require running weights locally.
- [x] India-origin model — none exists on OpenRouter. `hi`/`ur` carries the interaction instead.

## Done

- [x] Engine: core, storage, cost governor, provider, runner, extractors, metrics, reporting, CLI
- [x] 68 tests; `hello_models` template doubles as the CI smoke test
- [x] Phases 0–3: slugs verified, preregistration signed, instruments frozen, screening run
- [x] Translations: 437 items × 2 independent translators, back-translated, dual-judged
- [x] Main run: 10,702 calls, 0 failures, $31.84 all-in, all nine arms
- [x] Coherence gate → primary construct {q1, q2, q5}; q3 reclassified adjacent
- [x] **H2 falsified in the opposite direction**, robust across all six questions
- [x] **Both robustness specifications run and agreeing** (per-pair logistic; Kendall's W)
- [x] Sanity floor and C1 falsifier both confirm the result is not an artifact
- [x] `data/extracted_pairs.csv.gz` committed (77,351 rows) so results are verifiable without the raw DB
- [x] C1 falsifier widened from 7 US/CN models to all 11; margin 0.045 -> 0.054
