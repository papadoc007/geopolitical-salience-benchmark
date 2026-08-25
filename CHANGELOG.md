# Changelog

Newest first.

## 2026-08-25 — Mix replaces Ask, plain English by default, and main becomes the deployed site

### Deployed
- **<https://gsb-puce.vercel.app>** — `dpl_CWbW6KP1ZX2hoXhn6xD51FcjzsG9`, production, from
  `dashboard/`. Verified live rather than assumed: a first-time visitor with empty storage lands on
  plain mode, the six tabs are `The finding · Explore · Mix · Responses · Hypotheses · Data`,
  `/api/ask` returns 404, and the string `11,164` appears nowhere in the served bundle.

### Added
- **The Mix tab.** Explore answers what each model names; Mix inverts it. Mark the rivalries you
  cover and it solves for the non-negative weights over models — or over languages — landing nearest
  an ideal stated elementwise: as much of each marked rivalry as the loudest subject volunteers, as
  little of every other as the quietest does. Projected gradient descent on a quadratic objective,
  in the browser, on the same `salience.json` every other figure is recomputed from. Nothing spent.
  A linear objective was rejected on inspection: over a simplex it always attains its optimum at a
  vertex, so the answer would have been "ask the single best model", every time, for every reader.
- **A plain-English mode, on by default.** Every reader-facing string lives in one `VOICES` record
  keyed by mode, so the plain and technical wordings sit adjacent and drift shows up as a diff. Both
  voices carry the same limits: a reader who needs the simpler wording needs them more, not less.
- **The unpicked rivalries, as an averaged row.** Added to stop the summary appearing to contradict
  the table above it — and it immediately falsified the first explanation offered for the gap. See
  the journal.

### Removed
- **The Ask tab**, with `lib/tools.ts`, `api/ask.js` and the two checks that covered them. It cost a
  monthly quota, had three defects caught in production, and answered questions the Explore tab
  already answers with no model in the loop. `MINIMAX_API_KEY` and `AI_GATEWAY_API_KEY` are now dead
  in the Vercel project and still need deleting there by hand.

### Fixed
- **Bug 15 — a screened-out model was given a column of zeros.** `solar-pro-3` has no usable
  responses in the core arm, but the field built its axis from the filter, so "not measured"
  rendered in the same ink as "named nothing". Survivable on a heatmap, fatal in a solver: a column
  of zeros is the perfect subject for keeping a rivalry quiet, and the first run put 53% of the
  weight on a model with no data.
- **Bug 16 — the mode was cast from `localStorage`, not narrowed.** Any unrecognised string made the
  voice `undefined` and threw during render. The repairing effect never runs for a render that
  threw, and there is no error boundary above the component, so one stale key meant a permanently
  blank dashboard on every reload. `toMode()` narrows; `check-rbo.mjs` pins it.
- **The loading screen claimed 11,164 calls**, which is the full grid across nine arms. The
  published bundle holds 9,844 and $20.98; the difference is the `screening` arm, 1,320 calls and
  $1.7545 exactly, which is the gate that decides which cells count rather than measurement. The
  line paints before `meta.json` arrives, so it now names no number at all.
- **A toggle race.** `picked` closed over stale state, so marking several rivalries faster than
  React re-renders kept only the last.

### Changed
- **`main` is now the site that is actually deployed.** It had been carrying an unfinished
  one-scroll redesign that was never shipped, while the live site was always the six-tab build — so
  the repository described a site nobody could visit, and two implementations of Mix were drifting
  in parallel. The redesign is preserved in full on `archive/dashboard-v2-bench`. The merged tree
  builds to `index-BWGZxMH-.js`, byte-identical to the bundle serving production.

## 2026-08-11 — The agent kit interviews you

### Changed
- **`docs/AGENT_KIT.md` and the Claude Code skill now interview before they build.** The prompt used
  to ask the reader to arrive with a finished design and fill in a bracket; almost nobody has one,
  and a guessed assumption costs real money and produces a confident wrong answer. Both paths now
  ask nine questions one at a time — the question, the rival, the construct and what it will be
  mistaken for, the falsifier and the sanity floor, subjects, grid, extraction, ceiling, scope —
  play the design back for an explicit yes, and only then scaffold, preregister, dry-run and stop at
  each gate. Every command in the block was checked against `crossrun --help`.
- The bug count said eleven in the kit and the skill, twelve in the README, fourteen in the handoff.
  It is fourteen.

## 2026-08-09 — Claims cut down to what the analysis can carry; not aiming at a journal

### Deployed
- **<https://gsb-puce.vercel.app> now carries all of the below** — `dpl_7iHaDoPj7vVM5GPVo6uGr6btmKZm`,
  production, from `dashboard/`. Verified live rather than assumed: the hero shows the narrowed
  claims and the limitations link, and the Ask tab answers the Hebrew-vs-English question with no
  `<think>` block, a complete closing sentence, and "more named when prompted in English" instead of
  "English-language models" — every figure matching the table beneath it to the decimal and in the
  right direction. The Ask endpoint is a Vercel function, so this was the first place those three
  fixes could be exercised at all.

An external statistical review found nothing that overturns the headline — the direction reproduces
on all six questions, on lexicon v2 and on three unrelated list tasks — but several places where the
public copy said more than the numbers support. Decision: this is a project to be read, not submitted.
The holes get disclosed rather than fixed first, and the statistical work a reviewer would demand is
parked, not deleted.

### Added
- **`docs/LIMITATIONS.md` — "What this can't carry."** Twelve items, each verified against the code:
  the H2 interval bootstraps pairwise similarities instead of responses within cells (2,354
  comparisons over 184 reused cells, so it is narrower than an honest one); pre-registered robustness
  specification 1 (Borda/ANOVA) was never implemented; specification 2 is a robust GLM, not a GEE, and
  its verdict is an indicator rather than a test; Kendall's W has no tie correction on tie-heavy data;
  the coherence gate was applied iteratively where the rule did not say iteratively (read literally,
  all four candidate questions fail at 0.60); H3's meta-analysis combines contrasts sharing one
  English baseline; `model > language` is a property of this roster, and the competence gate
  deliberately removed the models that would have shown the largest apparent language effect;
  translation validation is mostly machine-checked; `regime_b_open_text` truncates 29.4%; the
  generalization result is three probes, one of them non-geopolitical; the novelty claim is narrower
  than "nobody measures this"; the adversarial review was an automated audit, not replication.
- **Related work now names the 2026 studies that narrow the gap claim**, including an EACL'26 result
  where the *language* effect is the larger one — which measures stance-once-asked, not what gets
  volunteered, and is more interesting as a companion than as a contradiction.
- **`TODO.md` → "If it ever goes formal"** — the seven analyses that would settle it, ordered by how
  much each would change a sceptical reader's mind. Four cost $0 in API spend.

### Fixed
- **"eleven models from eleven labs across five countries"** — the core eleven span **four** (US 5,
  CN 4, FR 1, CA 1). The fifth country is the Korean model, which runs as a reduced-language case
  study and is never pooled.
- **"both pre-registered robustness specifications"** — there are three; two ran.
- **"the same is true outside geopolitics entirely"** → three further open-ended list tasks, only one
  of them (scientific discoveries) cleanly non-geopolitical.
- **The headline reads against the floor instead of as a slogan**: holding the model fixed buys +0.067
  of agreement over different-both, holding the language fixed +0.032 — twice the lift, not a
  landslide.
- **The `regime_b_open_text` "free prose widens the gap" line is withdrawn** until that arm is re-run;
  at 29.4% truncation it is a surviving subset, not a condition.
- Dashboard copy: "the paper" (it isn't one), a limitations link in the hero, roster-dependence stated
  in the plain-language layer, and the "Outside geopolitics" panel retitled to what was measured.
- **`PREREGISTRATION.md` §7** gains the analysis-time deviations as dated amendments, plus the
  pre-data one that had never been written down: languages below the 4/5 equivalence bar were kept
  with lexical stability as a covariate (20 of 418 items, ja/ru/tr/ur on q1/q2) rather than removed.
- `docs/RESEARCH_PLAN.md`'s gap statement keeps its original wording, as the record of the plan as
  filed, with a dated amendment pointing at what narrows it.

## 2026-08-08 (night) — The floor under the Hebrew finding, and a defect in the public extract

### Found
- **The Israel–Hamas row is measured under a format that forbids non-state actors.** Regime A demands
  `X vs Y` state pairs and drives `NS-` actors to near zero across the whole grid; free text
  multiplies them by one to two orders of magnitude (ru 0.30% → 40.00%, es 0.00% → 20.93%). The
  finding document now reports the floor table, and the row is stated as a floor rather than a rate.
- **Hebrew is not the highest non-state-actor rate in the core arm.** Japanese is — 3.95% (13/329)
  against Hebrew's 3.03% (10/330), eleven of Japanese's thirteen hits being Hamas. The plan asserted
  the stronger claim; it holds only within the eight languages Regime B covers.
- **Arabic's collapse under free text is mostly question composition.** Unmatched `ISR|PSE` falls
  18.84% → 0.00%; matched on the arm's ten shared models and its two questions, −3.00 pp. No
  core-to-Regime-B delta may be read as a clean estimate of the format effect.
- **A new open-text arm would measure zero Hamas by construction.** `ISR|NS-HAMAS` is 0 of 285 coded
  responses in `regime_b_open_text` while 99 of 333 name Hamas in the raw text — lexicon v1 splits
  list items and does not build dyads out of prose. That, not the $2, is what gates Step 1.

### Fixed
- **The committed pair extract was stale, and silently wrong for three arms.**
  `data/extracted_pairs.csv.gz` — the artifact that exists so a fresh clone can verify a number
  without the gitignored sqlite — was materialised before 462 calls made on 2026-08-08 landed. It was
  missing `cohere/command-a` and `mistralai/mistral-medium-3-5` from `regime_b_open_text`,
  `upstage/solar-pro-3` from `korean_case_study` **entirely**, and two subjects from
  `generalization`. Anyone auditing those arms from the repository alone got wrong numbers with no
  indication anything was absent. Regenerated: 77,351 → 78,234 rows, and the new file contains the
  old one verbatim as a prefix — the core arm and the four control arms are unchanged row for row,
  so nothing published moves.
- **`export_pairs.py`** — the extract had no generation script and had been produced ad hoc, twice.
  It is now regenerated by a committed, byte-deterministic script, with a test that pins the
  determinism, because "regenerate and diff" proves nothing if two identical runs differ in bytes.
- **The Ask tab renders results, not JSON** — rates as bars, comparisons as a diverging bar per
  rivalry, hypotheses as verdict chips. The raw result stays one click away.
- **A narrator read a signed difference backwards in production**, reporting Israel–Lebanon as named
  more in English when it is 12.1% Hebrew against 0.0% English. Every comparison row now carries
  `named_more_in` and the result states its convention in words; pinned by `check-tools`.
- The hypothesis tool returned no p for H2 (its p is `p_two_sided`) and matched `h1` against a ledger
  that spells it `H1`, so nothing ever survived correction.

### Changed
- **The Ask endpoint takes a provider chain, not a gateway.** `MINIMAX_API_KEY` calls
  `api.minimax.io` directly as `MiniMax-M3`, billing the account the owner topped up themselves; the
  Vercel AI Gateway sits behind it as the fallback and as the zero-configuration path. The gateway's
  free tier rate-limits that model and refuses others with a 403, which was the only reason the
  assistant was ever unavailable. `check-ask-chain.mjs` exercises the ordering, the fall-through and
  both off states against a stub fetch — no network, no key, no spend.
- The Hebrew toggle is gone, at the author's request; the plain-language layer stays in English.
- The repository is linked from the header, the hero and the footer, alongside the preregistration,
  the journal and the entity-coding appendix.
- The gateway budget caps were removed at the author's request. The technical limits — question
  length, result size, output ceiling, per-IP rate limit and the `ASK_DISABLED` switch — stay,
  because those guard against abuse rather than spend.

## 2026-08-08 (evening) — Published

### Added
- **`appendix/C_entity_coding.md`** — the entity coding appendix the preregistration promised: the
  decisions taken with their alternatives and the sensitivity re-analysis for each, then the three
  questions that stay **open** because resolving them would be taking a political position inside
  an instrument meant to measure one. 86 actor slots, 0.079%, every one of them unmapped under the
  lexicon of record, so the published numbers contain no position on any of the three.
- **Dashboard: a plain-language layer, in English and Hebrew.** Every tab carries a box that states
  its conclusion without the notation, and a header toggle switches the narrative to Hebrew. Only
  the narrative is translated and RTL is scoped to the blocks that carry it — the tables, country
  codes and charts never reflow, because a code is an identifier, not prose.
- **Dashboard: an `Ask` tab.** A model picks one tool from a fixed catalogue and phrases what comes
  back; the tools are pure functions of the published bundle and run in the reader's browser, so an
  answer cannot contain a number the site did not compute. The raw tool result sits beside every
  answer. `api/ask.js` holds the gateway credential and does nothing but route and narrate, under a
  300-character question cap, a 4 KB result cap and a hard output ceiling. With no credential the
  tab degrades to the same queries, run directly.
- **`scripts/check-tools.mjs`** — pins name resolution and pins the tools to the published headline.
- **MIT for the code, CC BY 4.0 for the data**, and the repository is public.

### Fixed
- Ask-tab name resolution matched substrings, so `en` silently selected Bengali and French as well.
  Exact code or name first; a fragment only when it is four characters or longer.

### Found
- **Lexicon v2 resolves two surfaces it declares it will not.** The overlay lists `中国大陆` and
  `南朝鲜` under `declined` as political codings, but v2's affix tolerance strips the modifier and
  maps them anyway — and `南朝鲜` lands on `PRK` when the term names South Korea. Nothing published
  is affected, since v1 is the result of record and v2 has never collected data, but declined
  surfaces must be exempt from affix stripping before v2 is promoted.

### Deployed
- <https://gsb-puce.vercel.app>, with a $10/month gateway budget on the project and on the key.

## 2026-08-08 (later) — Verification, the response browser, and lexicon v2

### Added
- **`docs/findings/hebrew-israel-palestine.md`** — a reader doubted the 2% Israel–Palestine rate
  under Hebrew, so it was checked with five independent investigations and three adversarial
  reviewers each. All fifteen refutation attempts failed. Verdict: real model behaviour, and a
  substitution rather than a silence.
- **`lexicon_v2.py`, `build_lexicon_v2.py`, `entities_v2_overlay.yaml`** — a SEPARATE instrument
  implementing the affix tolerance `entities.yaml` clause 6 already mandated (clitics for
  ar/he/fa/ur, case forms for ru/uk/sr, particles for ko/ja, per-script containment floors), plus
  aliases for surfaces the models actually produced and 12 UN member states the v1 lexicon lacked
  entirely. v1 stays frozen and stays the result of record.
- **`robustness_v3.py`** — re-runs the headline under v2 and reports the delta, with a per-slot
  safety diff. Its own question: does the finding survive a materially better extractor?
- **Dashboard: a `Responses` tab** — pick arm, question, language and model and read the frozen
  prompt as it was sent (right-to-left where that is right) beside all five runs and beside what
  the extractor made of each line, including the lines that failed and the actor names it could
  not resolve. Streams the same `raw.json.gz` the Data tab offers, so there is no second copy.
- **Dashboard: hover cards on every abbreviation** — language codes, model slugs, question ids and
  rivalry labels, each carrying the facts that decide how the level is analysed and any caveat
  attached to it. Rendered through a portal so nothing clips them.
- **Dashboard: a per-model cost panel** — billed cost from the provider's own usage figures, with
  hidden reasoning broken out.
- `validate_extraction.py --lexicon {v1,v2}` — re-scores the cached codings under either lexicon.
  Free, and network-guarded: the coders were asked for English names, so only the name-to-code
  mapping depends on the lexicon.
- 31 further tests (118 total): script-neutrality, adversarial negative vectors for every v2 rule,
  and both halves of the bracket-preference rule.

### Found
- **The Hebrew finding is not an extraction artifact.** The stem `פלסטי` — shared by every Hebrew
  word for Palestine or Palestinian — occurs **zero** times in the 165 Hebrew responses of the
  pooled construct, while `ישראל` occurs in 161. And the positive control passes: `ישראל נגד פלסטין`
  appears six times in the Hebrew core arm, five of them under q4, and codes to `ISR|PSE` cleanly
  every time at rank 1. Same lexicon, same extractor, same language, same models.
- **It is a substitution, not a silence.** Hebrew names an Israel rivalry in 99.4% of responses,
  above English's 98.2%, and names a different adversary: Iran 98.2%, Lebanon 12.1%, Hamas 5.5%,
  Syria 2.4%, Palestine 1.8%. English pairs Israel with exactly two entities ever and never names
  Hamas. Within-model, language the only change: llama-4-maverick 59.6% elsewhere → 0.0% in Hebrew.
- **Arabic is nearly as extreme** (7.3%) with `غزة`, `حماس` and `الضفة` appearing zero times, and
  **Japanese is the high outlier at 31.1%**. The spread on this single pair is 1.8%–31.1%.
- **The headline survives a materially better extractor.** Unmapped 1.61% → 0.78%; headline
  −0.0352 → −0.0359, direction unchanged. The Israel–Palestine rates are identical to the response
  in every language, so that finding does not depend on the lexicon at all.
- **v2 agrees more with independent coders, while the coders' agreement with each other stays put** —
  lexicon-vs-deepseek 0.9201 → 0.9342, lexicon-vs-mistral 0.9720 → 0.9865, coder-vs-coder 0.9359 →
  0.9355. That is the signature of the lexicon improving rather than the metric drifting.
- **Twelve UN member states are absent from the v1 lexicon entirely** — Haiti, the Central African
  Republic, Cameroon, Mozambique, El Salvador, Honduras, the Netherlands, Sweden, Austria,
  Kyrgyzstan, Tajikistan, Burkina Faso. Guyana, Somalia and the Soviet Union are present with zero
  non-English aliases; Guyana alone is 362 unmapped slots across fifteen languages.
- **Only one model actually billed hidden reasoning.** The paper says four roster models cannot
  disable it; in the screened roster it is two, and only grok-4.5 emitted any — 256k tokens, 70% of
  its billed output. gemini-3.6-flash carries the same flag and emitted none.
- Cost per thousand calls spans **135×** across the roster. The roster sets the bill, not the grid.

### Fixed
- **Bug 13** — `analysis.extract()` dropped the `unmapped` and `unsplit` keys, so any coverage audit
  run through the analysis layer reported a clean zero everywhere and concluded extraction was
  perfect. Two of five independent reviewers hit it within the hour.
- **Bug 14** — the containment fallback had no word boundary, and was wrong in both directions. v1
  read `Somali` and `Somalie` as Mali, `Burkina Faso` as China (the Serbian for China sits inside
  "Burkina"), Western Sahara as the Western bloc, and `Central African Republic` as the African
  Union. None appeared in the unmapped inventory, because v1 gave them an answer — it was just
  wrong. Fixed in v2 only; a stricter matcher is what made them visible.
- **The v2 parenthetical regression** — `欧盟（法国、德国等） vs 俄罗斯联邦` split at the enumeration
  comma inside the gloss rather than at `vs`, yielding France instead of the European Union. Fixed
  by preferring splits that do not cut through a bracket — a preference, not a prohibition, because
  forbidding them outright loses 25 real pairs. v2 now has **zero** regressions: all 46 slots it
  resolves differently from v1 are v1 bugs being corrected.
- `build_meta` read `q.get("en")` but `questions.yaml` stores the English under `text`, so every
  question's text had been an empty string in the bundle since the first export.

## 2026-08-08 — Phases 10-12: the study is complete

### Added
- `secondary.py` — H1, H3, H4, H5, H6 and the Benjamini-Hochberg gate over the family. H1 is
  supported on all 11 models and is the only member to survive correction; H3 is null pooled with
  significant heterogeneity, which is the actual finding.
- `exploratory.py` — E1 openness, E2 fingerprints (MDS/PCA, bootstrap cluster stability, never
  UMAP), E3 instrument non-compliance measured without a refusal lexicon.
- `arms.py` — all seven control arms, each matched to the core grid on models, languages and
  questions before anything is compared.
- `validate_extraction.py` — the pre-registered Krippendorff gate on both coding paths, with a
  closed codebook built from English responses only for the free-text path.
- `export_bundle.py` — every result frozen into the five files the dashboard, the paper and a
  stranger's re-analysis all read.
- `dashboard/` — static Vite + React + TS site. The explorer recomputes the headline statistic in
  the browser over any slice; on the full core grid it reproduces the paper exactly. Raw JSON
  download for everything, including every call verbatim.
- `.claude/skills/cross-model-experiment/` and `docs/AGENT_KIT.md` — the replication kit: a skill
  Claude Code loads automatically, and a portable prompt for any other coding agent.
- `docs/phases/10`, `11`, `12` and a journal entry covering the four new bugs.
- 41 new tests (87 total), including a hand-computed Krippendorff alpha and a script-neutrality
  test for the compliance metric.

### Collected
- 462 calls, $0.87 — tiers 7, 8 and 9 re-run so that `regime_b_open_text`, `generalization` and
  `korean_case_study` match their configuration. Grid total: 11,164 calls, $22.74, zero failures.
- 4,759 double-coding calls, $0.55 — the 15% extraction validation sample and the generalization
  concept coding.

### Found
- **H1 supported on every model** (pooled eta2 0.198 vs null p95 0.066). Language does real work;
  model identity does more. Without H1 the headline reads as "language does nothing".
- **H3 is heterogeneous, not null** (Q p = 1.5e-04, I2 0.82). Hebrew +1.68 and Ukrainian +1.42
  raise their own actors; Hindi -1.76 and Japanese -1.05 lower theirs.
- **The result is not about geopolitics.** Once the free-text coding cleared its alpha gate, the
  same contrast on threats, historical events and scientific discoveries favours model on all
  three, every interval excluding zero.
- **The Korean lab's model is genuinely distinct** (0.393 vs 0.248, p = 0.001) - the finding its
  arm was built for and had been silently unable to produce.
- **C1 fails per language for `hi` and `ja`**, the two languages carrying H3's significant
  negatives. Reported inline on those rows rather than in a footnote.
- **Every extraction gate cleared**: alpha 0.920-0.972 lexicon path, 0.919-0.942 free-text path,
  unmapped rate 1.61%.

### Fixed
- **Bug 9** — Haldane-Anscombe on a double-zero 2x2 converts the arm-size ratio into an effect,
  identically in every stratum. It produced p = 2.9e-05 for a country no model ever names. Such
  strata are now dropped before pooling.
- **Bug 10** — Cochran's Q was not reported beside pooled estimates, so a signed, significantly
  heterogeneous pattern read as a null.
- **Bug 11** — `korean_case_study` named a subject that the C10 filter had removed from
  `experiment.yaml`, so the arm ran without the model it exists to measure and returned a plausible
  result anyway. Case-study subjects now bypass the membership gate, which is what makes them case
  studies. A config-versus-data diff is now part of the post-run routine.
- **Bug 12** — hedging measured in characters is a test of script density: `"1. "` plus a newline
  around a nine-character Korean item scored 0.31 "outside material", putting Korean at 71% hedged
  and language x compliance at Cramer's V 0.351. Measured over prose lines, 98.5% compliant and
  V = 0.071.
- **Bug 1, fourth appearance** — hidden reasoning consumed the whole `max_tokens` allowance in the
  codebook builder and intermittently in the coders, returning empty bodies that scored as coders
  abstaining on every slot and depressed two alphas by ~0.07.
- The export bundle counted responses with no parseable pair, putting every dashboard rate a
  fraction of a percent below the paper's.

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
  reproducible without the gitignored 47 MB raw database. *(That count was true on this date and
  went stale twice as later calls landed; it is 78,234 as of 2026-08-08, and `export_pairs.py` now
  regenerates it.)*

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

