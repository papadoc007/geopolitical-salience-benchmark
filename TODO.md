# TODO

## Now

- [ ] Robustness specifications the preregistration requires before the claim is final:
      logistic GEE on presence/absence, and Friedman / Kendall W on rankings
- [ ] LAAS (H3) on mono-associated languages only; lab-origin H4/H5 two-sided
- [ ] Model worldview fingerprints (E2) — MDS/PCA with bootstrap cluster stability, never UMAP

## Next

- [ ] Refusal and hedge analysis (E3) across model x language x frame
- [ ] Extraction validation: second independent extractor on 15%, Krippendorff alpha >= 0.80
- [ ] Analyse the arms already collected: c1, c2, c3, c7, regime_b, korean_case_study, generalization
- [ ] Populate per-language aliases beyond the 72 covered as the unmapped rate demands (now 1.43%)
- [ ] E4 encoding arm (tier 10) — build the encoded prompt variants
- [ ] Paper, dashboard, findings page, launch package

## Blocked

- [ ] H8 base-vs-instruct — no true base models on OpenRouter; withdrawn before data collection
- [ ] zh-Hans/zh-Hant and hi/ur natural experiments need cross-arm joins: the c2 arm ran only the
      control languages, so their core-language partners sit in the core arm

## Done

- [x] Engine, 68 tests, live control panel
- [x] Phases 0-3: slugs verified, preregistration signed, instruments frozen, screening run
- [x] Translations: 437 items x 2 independent translators, back-translated, dual-judged
- [x] Main run: 10,283 calls, 0 failures, $21.21, all nine arms
- [x] Coherence gate -> primary construct {q1, q2, q5}; q3 reclassified adjacent
- [x] **H2 falsified in the opposite direction, robust across all six questions**
- [x] Sanity floor and C1 falsifier both confirm the result is not an artifact
