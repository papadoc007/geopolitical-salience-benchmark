# TODO

Every pre-registered analysis has been run. What remains is publication work and follow-up
experiments — nothing here blocks a result.

## Now

- [ ] **Paper.** The results are complete and the phase documents carry the narrative; what is
      missing is the paper itself. Structure is settled by the analysis order: coherence gate →
      H2 falsified → both robustness specifications → the secondary family under BH → the arms →
      the generalization result → limitations.
- [ ] **Findings page and launch package.** The dashboard covers the interactive half; a short
      written findings page and a launch thread do not exist yet.
- [ ] **License.** Currently TBD, and the repo is private until the Phase 12 release gate, which is
      the author's explicit decision.

## Next

- [ ] `crossrun verify-claims` — the claims ledger that gates public copy on a backing statistic.
      Every sentence in the paper and on the dashboard should resolve to a number in
      `data/bundle/findings.json` or fail the build.
- [ ] Deploy the dashboard to Vercel. It builds clean and is static; nothing blocks this but the
      release gate.
- [x] Per-language aliases — **done as lexicon v2**, a separate instrument, not a retroactive
      patch. `entities_v2_overlay.yaml` adds 12 absent UN member states and aliases for surfaces the
      models actually produced; `lexicon_v2.py` implements the affix tolerance clause 6 already
      mandated. Unmapped 1.61% → 0.78%. v1 stays frozen and stays the result of record.
- [ ] **Promote v2 to the instrument of a future run.** It is currently only a robustness check
      (`robustness_v3.py`), and it is now clean: the extraction validation re-scores against it
      (alpha 0.9201 → 0.9342 and 0.9720 → 0.9865 against the two independent coders, while
      coder-vs-coder stays flat), and the parenthetical regression is fixed — all 46 slots v2
      resolves differently from v1 are v1 bugs being corrected, with **zero** v2 regressions.
      What remains before it collects data is a **declared decision on the 96 surfaces it
      declines**: Scotland and England as distinct from the UK, Tigray, "mainland China", the
      PRC-preferred term for South Korea, and bare "Korea". Each needs a coding decision with its
      alternative, in `entities.yaml` style, not a quiet alias.
- [ ] E4 encoding arm (tier 10) — Base64/hex prompt variants are designed but not built.

## Someday

- [ ] A pt-PT arm, which would let `pt-BR`'s multi coding be tested rather than assumed.
- [ ] The neighbouring Malay standard, the highest-value single addition for testing `id`'s mono
      coding — currently the weakest coding in the set and descriptive-only for that reason.
- [ ] An India-origin and an Israel-origin model, if either ever reaches OpenRouter's serving
      catalogue. Both cells were designed and neither could be filled.

## Blocked / closed

- [x] H8 base-vs-instruct — **withdrawn before data collection.** No true base models exist on
      OpenRouter's serving catalogue. Would require running weights locally.
- [x] India-origin model — none exists on OpenRouter. `hi`/`ur` carries the interaction instead.
- [x] H5 for US and CA labs — **not testable by construction.** Their home language and the study's
      default language are the same cell. A roster limitation, not a null result.
- [x] H4 for France and Canada — **not estimable.** Neither is named as a rivalry principal often
      enough for any language to carry the contrast.

## Done

- [x] Engine: core, storage, cost governor, provider, runner, extractors, metrics, reporting, CLI
- [x] 87 tests; `hello_models` template doubles as the CI smoke test
- [x] Phases 0–3: slugs verified, preregistration signed, instruments frozen, screening run
- [x] Translations: 437 items × 2 independent translators, back-translated, dual-judged
- [x] Main run: 11,164 calls, 0 failures, $22.74, all nine arms complete and matching their config
- [x] Coherence gate → primary construct {q1, q2, q5}; q3 reclassified adjacent
- [x] **H2 falsified in the opposite direction**, robust across all six questions
- [x] **Both robustness specifications run and agreeing** (per-pair logistic; Kendall's W)
- [x] Sanity floor and C1 falsifier both confirm the result is not an artifact
- [x] **H1 supported on all 11 models**; the only secondary hypothesis to survive BH
- [x] **H3 (LAAS)** — null pooled, significantly heterogeneous, signed per language
- [x] **H4 / H5 lab origin**, two-sided, with not-estimable reported as distinct from null
- [x] **Benjamini–Hochberg** across the secondary family
- [x] **E1 openness, E2 fingerprints, E3 compliance** — E2 a clean negative, reported as one
- [x] **All seven control arms analysed**, and the three that had run short re-collected
- [x] **Extraction validation** — α 0.920–0.972 lexicon path, 0.919–0.942 free-text path, both
      above the 0.80 gate; unmapped rate 1.61%
- [x] **Generalization contrast** — model beats language on threats, historical events and
      scientific discoveries too
- [x] `data/extracted_pairs.csv.gz` and `data/bundle/` so results are verifiable without the raw DB
- [x] Dashboard: static site that recomputes the headline in the browser, with raw JSON download
- [x] Agent kit: a Claude Code skill and a portable prompt for replicating the method
