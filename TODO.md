# TODO

Every pre-registered analysis has been run. What remains is write-up and follow-up experiments —
nothing here blocks a result.

**Not aiming at a journal.** This is a project to be read, not submitted. Decided 2026-08-09: the
statistical work a reviewer would demand is parked in
[If it ever goes formal](#if-it-ever-goes-formal) rather than blocking anything, and the holes are
disclosed in [docs/LIMITATIONS.md](docs/LIMITATIONS.md) instead of being fixed first.

## Now

- [ ] **Delete the now-dead Vercel env vars** (`MINIMAX_API_KEY`, `AI_GATEWAY_API_KEY`). The Ask
      endpoint is gone and `/api/ask` returns 404 in production. This is a manual step in the Vercel
      project settings; nothing in the repository reads either variable any more.
- [x] **The dashboard redesign is parked, not finished.** Decided 2026-08-25: the six-tab build is
      what ships, and `main` now holds it. The one-scroll redesign is preserved in full on
      `archive/dashboard-v2-bench` and can be resumed there. It was never deployed, and keeping
      `main` pointed at it meant the repository described a site nobody could visit while two
      implementations of the Mix tab drifted apart in parallel. If it is ever picked up again the
      remaining work is unchanged: the Impeccable finish pass with desktop and mobile screenshots
      saved to files, then DESIGN.md, then deploy. Mobile capture still needs a path that is not
      Chrome, which will not resize below ~500px.
- [x] **Mix tab, shipped and deployed.** Replaces Ask. Plain English by default with a technical
      mode beside it. See CHANGELOG for what it does and the journal for the explanation it
      falsified on the way in.

- [ ] **Write-up and launch package.** One findings page a stranger can read start to finish, plus a
      launch thread. The dashboard covers the interactive half. Order is settled by the analysis:
      coherence gate → H2 falsified → the two robustness specifications that ran → the secondary
      family under BH → the arms → the generalization probes → what it can't carry. Claims must match
      `docs/LIMITATIONS.md`: "within this benchmark", "three further list tasks", "twice the lift over
      the floor" — no universal `model > language`, no "outside geopolitics entirely".
- [x] **Appendix: three open coding questions, declared.** `appendix/C_entity_coding.md` — the
      decisions taken with their alternatives and sensitivity re-analyses, then the three open
      questions with counts and options. 86 slots, 0.079%, all unmapped under the lexicon of record.
- [x] **License.** MIT for the code, CC BY 4.0 for the data. Repo public since 2026-08-08.
- [x] **Ask tab, second pass — dropped rather than done.** The tab was removed on 2026-08-25 along
      with `lib/tools.ts`, `api/ask.js` and its two checks. It cost a monthly quota, had three
      defects caught in production, and answered questions the Explore tab already answers with no
      model in the loop. The adversarial session it was waiting for is moot.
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
      third of itself before analysis. **That arm now carries no claim anywhere** — the earlier
      "free prose widens the gap" line is withdrawn until it is re-run with a working ceiling.
- [ ] `crossrun verify-claims` — the claims ledger that gates public copy on a backing statistic.
      Every sentence in the write-up and on the dashboard should resolve to a number in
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

## If it ever goes formal

Not scheduled, and deliberately not blocking the write-up — the holes are disclosed in
[docs/LIMITATIONS.md](docs/LIMITATIONS.md) instead. Every one of items 1–4 costs $0 in API spend, and
if all four point the same way then "the headline is an artifact of an analysis choice" stops being an
available argument. Ordered by how much each would change a sceptical reader's mind.

- [ ] **1. Response-level bootstrap for H2**, exactly as pre-registered: resample responses inside
      cells, rebuild salience → rankings → RBO → difference per draw. The current interval resamples
      the 2,354 pairwise similarities, which come from 184 reused cells, so it is too narrow. Add a
      multiway draw over models and languages if the claim is ever to reach past this roster.
- [ ] **2. Run the missing Borda/ANOVA variance decomposition** — pre-registration §5.3 spec 1, never
      implemented. Report it whichever way it lands.
- [ ] **3. Predictive comparison**: `appeared ~ language` vs `~ model` vs `~ both`, compared on
      held-out log loss. "If you knew only the language, or only the model, which predicts the rivalry
      better?" is almost the claim itself, and far more legible than mean χ²/df.
- [ ] **4. Tie-corrected Kendall's W**, with a test over synthetic tied matrices. Salience vectors are
      tie-heavy by construction.
- [ ] **5. Re-run under all three coherence specifications** — q1/q2/q5, all four candidates, each
      question alone — and report the spread instead of one reading.
- [ ] **6. Human translation validation**: 17 languages × 6 prompts, one native/bilingual reviewer
      each, two for the sensitive ones. The one external investment worth more than any compute.
- [ ] **7. Crossed or hierarchical model for H3** that knows the English baseline is shared across
      contrasts.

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
- [x] **Two of the three pre-registered robustness specifications run and agreeing** (per-pair
      logistic with robust SEs; Kendall's W). Spec 1, the Borda/ANOVA decomposition, was never
      implemented — see [If it ever goes formal](#if-it-ever-goes-formal)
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
- [x] 2026-08-08 — **Hebrew/Israel–Palestine verified** under an automated adversarial audit: five
      investigations, fifteen refutation attempts, all failed. Real model behaviour, and a
      substitution rather than a silence. An audit, not independent replication — the agents share
      training data and failure modes. `docs/findings/hebrew-israel-palestine.md`
- [x] 2026-08-08 — **Lexicon v2** built as a separate instrument, with `robustness_v3.py` as its
      only consumer. Unmapped 1.61% → 0.78%, headline −0.0352 → −0.0359, direction unchanged, and
      the Israel–Palestine rates identical in every language
- [x] 2026-08-08 — Dashboard: `Responses` tab (prompt + raw answers + line-by-line extraction),
      hover cards on every abbreviation, and a per-model cost panel
- [x] 2026-08-08 — Bugs 13 and 14 fixed; 118 tests
