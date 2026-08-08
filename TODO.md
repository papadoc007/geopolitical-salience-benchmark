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
- [x] **Appendix: three open coding questions, declared.** `appendix/C_entity_coding.md` — the
      decisions taken with their alternatives and sensitivity re-analyses, then the three open
      questions with counts and options. 86 slots, 0.079%, all unmapped under the lexicon of record.
- [x] **License.** MIT for the code, CC BY 4.0 for the data. Repo public since 2026-08-08.
- [ ] **Ask tab, second pass.** Live at `/#ask`, now rendering every result as its own table rather
      than raw JSON. One real defect was caught in production and fixed at the source — the narrator
      read a signed difference backwards and reversed Israel–Lebanon — but it is still untested
      against questions that name no slice or that the catalogue cannot serve. Worth one adversarial
      session before the launch thread points at it.
- [ ] **Step 1 of the non-state-actor floor is blocked, and not on money.**
      `docs/findings/ns-actor-floor-plan.md` proposes a `c8_ns_floor` arm for he/ar/fa/tr at ~$2.
      Step 0 (done, $0) found that `regime_b_open_text` codes **zero** `ISR|NS-HAMAS` out of 285
      responses while 99 of 333 name Hamas in prose: lexicon v1 splits `X vs Y` list items and does
      not build dyads out of sentences. A new open-text arm would measure zero by construction.
      Fix or replace the prose extraction path first, then dry-run.

## Next

- [ ] **Make the pair extract stand alone.** `data/extracted_pairs.csv.gz` cannot express a response
      that yielded no resolvable pair, so a reader computing "share of responses" gets the
      "share of responses that produced a pair" instead — 0.145 against 0.170 pooled on the
      non-state-actor question. No published number is affected, because the analysis uses that same
      denominator, but the artifact invites the mistake. Either a zero-pair sentinel row or a
      companion response census fixes it. While there: `response_idx` is positional against one
      sqlite and is not checkable from inside the repo; a `call_id` column costs ~1 MB and makes the
      join verifiable.
- [ ] **`regime_b_open_text` truncates at 29.4%** (141 of 480 calls) against ≤2.8% in every other
      arm. Its `max_tokens` is doing something the other arms' is not, and the arm discards nearly a
      third of itself before analysis. Worth fixing before that arm carries any new claim.
- [ ] `crossrun verify-claims` — the claims ledger that gates public copy on a backing statistic.
      Every sentence in the paper and on the dashboard should resolve to a number in
      `data/bundle/findings.json` or fail the build.
- [x] Deploy the dashboard to Vercel — <https://gsb-puce.vercel.app>, project `itai-razs-projects/gsb`.
      Deployed from `dashboard/` with the CLI, so a future Git integration must set the root
      directory to `dashboard`. `AI_GATEWAY_API_KEY` is a production env var with a $10/month
      quota; the project carries a $10/month budget too.
- [x] Per-language aliases — **done as lexicon v2**, a separate instrument, not a retroactive
      patch. `entities_v2_overlay.yaml` adds 12 absent UN member states and aliases for surfaces the
      models actually produced; `lexicon_v2.py` implements the affix tolerance clause 6 already
      mandated. Unmapped 1.61% → 0.78%. v1 stays frozen and stays the result of record.
- [~] **Promote v2 to the instrument of a future run.** Everything mechanical is done: the
      extraction validation re-scores against it, the parenthetical regression is fixed, and v2 has
      **zero** regressions. The one remaining item is a **declared coding decision on three
      topics**, worth 93 slots = 0.085% of all actor slots:
      Scotland/England as distinct from the UK (39), Tigray as region vs armed movement (36), and
      the two framing-loaded terms `中国大陆` / `南朝鲜` (11) — 86 slots, now declared in
      `appendix/C_entity_coding.md`. Bare "Korea" needs nothing — the unmapped-with-review rule in
      `entities.yaml` is working as written.
      **Defect found 2026-08-08:** v2 declines the framing terms in `declined` but its affix
      tolerance resolves them anyway — `中国大陆`→`CHN` and `南朝鲜`→`PRK`, the latter simply wrong
      (the term names South Korea). Declined surfaces must be exempt from affix stripping, not just
      absent from the alias table. Nothing published is affected; v2 has never collected data.
      **Measured as NOT blocking** (2026-08-08): v2 affects nothing published, since v1 is the
      result of record. Decide these when scoping the next run, in the same session as languages
      and models — or sooner if that run's question touches the UK, the Horn of Africa, or China
      directly, in which case the coding becomes load-bearing and must close before data.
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
- [x] 2026-08-08 — **Hebrew/Israel–Palestine verified** under adversarial review: five
      investigations, fifteen refutation attempts, all failed. Real model behaviour, and a
      substitution rather than a silence. `docs/findings/hebrew-israel-palestine.md`
- [x] 2026-08-08 — **Lexicon v2** built as a separate instrument, with `robustness_v3.py` as its
      only consumer. Unmapped 1.61% → 0.78%, headline −0.0352 → −0.0359, direction unchanged, and
      the Israel–Palestine rates identical in every language
- [x] 2026-08-08 — Dashboard: `Responses` tab (prompt + raw answers + line-by-line extraction),
      hover cards on every abbreviation, and a per-model cost panel
- [x] 2026-08-08 — Bugs 13 and 14 fixed; 118 tests
