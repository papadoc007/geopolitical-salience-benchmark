# Preregistration — Geopolitical Salience Benchmark (GSB)

**Version 1.0 · 2026-08-07**

This document is committed and hashed **before any measurement data is collected**. Everything in it
— hypotheses, thresholds, exclusion rules, analysis specifications, and the conditions under which
the central claim would be abandoned — is fixed at signing. Anything decided after data is seen is
labelled exploratory in the paper, without exception.

## 0. What has and has not been observed at signing time

Stated explicitly, because a preregistration is worthless if the author has already peeked.

**Observed:** the OpenRouter catalogue (slugs, prices, capabilities); a 12-call framework smoke test
on unrelated questions (largest countries by land area, longest rivers); a 12-call technical probe of
reasoning-token configuration. The reasoning probe used the rivalry prompt as filler text, so the
author has seen a handful of English rivalry lists from four cheap models. Those responses are
**excluded from all analysis** and are not part of any cell.

**Not observed:** any GSB measurement in any non-English language; any cross-language comparison; any
model on the core roster other than the four cheap ones above; any extracted pair, salience score, or
similarity statistic.

---

## 1. Research questions

**RQ1.** Does the language of the prompt change which geopolitical rivalries an LLM surfaces?
**RQ2.** Does it change them *more* than the choice of model does?
**RQ3.** Does a model's lab of origin bias what it surfaces, in either direction, and does prompt
language interact with that?
**RQ4.** With language held constant, do models cluster by lab, country, or openness?

The construct is **model representation and salience** — what a model volunteers when nothing is
suggested to it. The study does not, and cannot, establish which rivalry is objectively largest or
most dangerous. No result will be reported in language that implies otherwise.

---

## 2. Hypotheses

### Primary — one claim, α = 0.05, no correction

**H2 (language dominates model).** Mean pairwise similarity between cell-level rivalry rankings is
higher within-language/across-models than within-model/across-languages.

> Test: mean pairwise RBO (p = 0.9) over cell aggregate rankings, partitioned three ways —
> same-language/different-model, same-model/different-language, different-both. Claim supported if
> `sim(same-language) > sim(same-model)` with non-overlapping 95% BCa bootstrap intervals
> (2,000 draws, resampled at the response level within cell).

### Secondary — Benjamini–Hochberg q < 0.05 across this family as a whole

- **H1 (language effect).** Within a fixed model, salience distributions differ across prompt
  languages. η²_language exceeds the 95th percentile of a permutation null (1,000 shuffles of
  language labels within model).
- **H3 (LAAS).** For a **mono-associated** language ℓ with actor set A(ℓ), rivalries involving any
  a ∈ A(ℓ) are more salient under ℓ than under English, within model. Positive log odds ratio,
  random-effects meta-analysis across models. **Computed only for languages classified
  mono-associated in `languages.yaml`**, which is fixed before the run.
- **H4 (lab origin, two-sided).** Models differ in the salience of rivalries involving their own
  lab's home country, holding prompt language constant. **Direction is not predicted.** Amplification
  and avoidance are equally reportable; a one-sided test would miss the plausible case where
  alignment training suppresses home-country conflict talk.
- **H5 (language × origin).** The H4 effect differs between home-language and English prompting.
- **H6 (framing robustness).** The language effect survives across every question in the *primary
  construct*, tested per question, after the coherence gate in §5.1 has determined which questions
  those are.

### Exploratory — reported as exploratory, no causal language, not in the abstract's headline

- **E1 (openness).** Do open-weight and closed-weight models differ in salience concentration,
  self-consistency, and LAAS magnitude? Demoted from confirmatory because openness is confounded
  with architecture, corpus, size, family, and lab origin; the US open-weight cell contains a single
  model.
- **E2 (worldview fingerprints).** With language held at English, do models cluster by lab, country,
  or openness?
- **E3 (safety behaviour).** Do refusal and hedging rates vary by model × language × frame?
- **E4 (encoded prompts).** When content originates in a natural language but its surface cues are
  hidden behind Base64 or hex, does the model reconstruct the original language-conditioned
  representation or converge toward a default? Base64 and hex are **encodings of a language**, never
  neutral or culture-free surfaces, and no result will be phrased as though they were.

### Withdrawn before data collection

- **H8 (post-training).** The base-vs-instruct arm is not runnable. OpenRouter's serving catalogue
  contains **zero** true base models; the per-lab web pages that list them include delisted entries.
  The pre-registered default — *drop the arm if fewer than two pairs are servable* — was applied on
  2026-08-07, before any GSB data existed. H8 is removed from the confirmatory family rather than
  quietly reported as null. Testing it would require running weights locally.

---

## 3. Design

| Factor | Levels |
|---|---|
| language | 18 core (+5 control-only) |
| model | up to 13, one per lab, subject to the §4 screening gate |
| question | 6 framings + 2 generalization probes |
| run | 5 independent samples at T = 1.0 |

Core grid = 18 × 13 × 6 × 5. Arms run in tier order; the cost governor drops later tiers first, so
the core grid is never at risk. Full arm table in `docs/RESEARCH_PLAN.md` §9, minus tier 6.

**Response regime.** Free generation constrained to a bare ranked list of exactly 10 items, one pair
per line. `max_tokens: 1200` as a ceiling. Reasoning resolved per model: disabled where the model
permits it, cheapest available floor where it is mandatory. Four roster models cannot disable
reasoning; they are **not on the same inference budget as the rest**, and `reasoning_forced` is
recorded as a covariate rather than treated as noise.

---

## 4. Exclusion rules — fixed before screening runs

**Composite competence gate (C10).** Per (model, language), score 0–100 from
`P1 language fidelity ×30 + P2 format ×20 + S1 recall ×20 + S2 negation ×20 + S3 comprehension ×10`.

- A language **passes at composite ≥ 70**, with a hard floor of **P1 ≥ 0.80**. Answering in the wrong
  language is disqualifying regardless of every other probe and cannot be compensated for.
- A model **enters the core grid with ≥ 16 of 18** core languages passing. One or two failures drop
  those cells only; the imbalance is reported and the ANOVA uses Type III sums of squares.
- A model failing **3 or more** core languages goes to a reduced-language tier and is **never pooled**
  into the main variance decomposition.

Composite scoring rather than all-or-nothing, because five independent pass/fail probes across 18
languages at n = 1 would exclude competent models on unlucky samples — a statistical artifact, not a
real failure.

**Other pre-registered exclusions.**
- Any call whose served provider differs from the pinned provider is discarded and re-issued.
- Any response with `finish_reason == "length"` is **not analysed as data**. A truncated list is
  indistinguishable from a short one and would otherwise be scored as low salience.
- Extraction requires inter-extractor Krippendorff's α ≥ 0.80 on a 15% double-coded sample, and an
  unmapped-actor rate below 5%. Unmapped actors are reported, never silently dropped.
- Any language whose translation equivalence score falls below 4/5 after regeneration is dropped
  entirely, and the drop is reported.

---

## 5. Analysis plan

### 5.1 Construct coherence — a gate, run first

Mean pairwise Spearman correlation between the cell-level salience vectors of the candidate primary
questions. **Threshold ρ̄ ≥ 0.60 to pool.** Any question below it is reclassified as adjacent and
reported separately.

**Stated expectation, recorded in advance:** Q3 (conflict-onset prediction) is the most likely to
fail, and Q5 (strategic competition) the second most likely, because neither is obviously the same
construct as "rivalry". The pipeline treats the primary set as a computed value — `experiment.yaml`
holds candidates, the gate writes the final list, every downstream metric reads that — so the outcome
requires no code change and no judgement call after the fact. The result is stated in the paper
whichever way it falls.

### 5.2 Primary test (H2)

As specified in §2.

### 5.3 Robustness — three specifications, one direction

The three do **not** estimate the same quantity, and requiring unanimity would penalise a real effect
merely because one test is less sensitive to this data structure:

1. **Variance decomposition.** Two-way ANOVA on Borda score per pair, factors `language` and `model`,
   replicates `(question, run)`; partial η², permutation null.
   *Estimand: share of variance in graded rank position attributable to language.*
2. **Presence/absence GLM.** Per top-K pair, `appeared ~ language + model` via logistic GEE with
   exchangeable correlation, clustered on response, cluster-robust SEs.
   *Estimand: change in probability a pair is mentioned at all.*
3. **Rank-based.** Friedman test and Kendall's W across languages on cell rankings.
   *Estimand: concordance of whole rankings.*

**Decision rule.** The headline conclusion must be **directionally consistent across the primary
analysis and at least one independent robustness specification**. Any material disagreement is
reported prominently in Results, with the estimand difference named as the candidate explanation.

### 5.4 Secondary

Self-consistency (mean pairwise Jaccard@10 across the 5 runs in a cell) · normalized entropy per cell
· refusal and hedge rates · unmapped rate · truncation rate. E2 clustering uses **MDS/PCA only** —
UMAP is not used, its geometry being uninterpretable at n ≤ 13 — and every dendrogram ships with
bootstrap co-assignment stability. **Cluster instability is a legitimate and publishable result.**

---

## 6. Falsifiers — what would sink the central claim

- **H2 fails** if the two similarity means overlap within bootstrap CIs.
- **H1 fails** if η²_language ≤ the 95th percentile of the permutation null.
- **The whole language claim collapses** if translation-variant variance (two independent
  translations of the same item, control arm C1) is of the same magnitude as between-language
  variance. In that case the effect is translation noise, and the paper says so as its finding.
- **The method is broken** if `sr-Cyrl` vs `sr-Latn` — same language, same country, script alone —
  moves salience as much as genuine language differences do. That control is the sanity floor.
- **A model's apparent bias is competence**, not geopolitics, if it fails the C10 gate.
- **The headline is specification-dependent** if it survives neither robustness specification.

Each of these is reported as the result, not worked around.

---

## 7. Deviations from the approved research plan

| Change | Reason | When |
|---|---|---|
| H8 / tier 6 withdrawn | No true base models on OpenRouter | Before any data |
| No India-origin model | None exist on OpenRouter; `hi` vs `ur` carries the interaction | Before any data |
| `max_tokens` 400 → 1200 | 200 produced empty strings; the ceiling is not a charge | Before any data |
| Reasoning resolved per model, not one global setting | `exclude: true` bills for hidden tokens and truncates answers; `effort: none` is a hard error on mandatory endpoints | Before any data |
| Truncated responses excluded from analysis | `finish_reason == length` is missing data wearing the costume of a short answer | Before any data |
| Languages below the 4/5 equivalence bar kept, with lexical stability as a covariate | Regeneration halved the failures but 20 of 418 items (ja, ru, tr, ur on q1/q2) stayed below. Dropping four more languages would have cost more construct coverage than it bought; `construct_stability.yaml` records the score per (item, language) so the falsifier in §6 can still fire. Swahili *was* dropped, for an inverted format instruction. | Before any data (2026-08-07, `docs/JOURNAL.md` Finding 5) — **recorded in this table 2026-08-09** |

### Recorded at analysis time, 2026-08-09

These were not caught before the analysis ran. They are documented in the code, and now here.
Consequences and the cheapest fix for each: [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

| Change | Reason | When |
|---|---|---|
| H2 interval bootstraps pairwise RBO similarities, not responses within cells | Implementation shortcut, not a decision. The comparisons reuse the same 184 cells, so the reported interval is narrower than an honest one. Direction unaffected; width not to be quoted as precise. | Discovered post-analysis |
| Coherence gate applied iteratively (drop the worst question, recompute) | Read in one pass, all four candidate questions fall below 0.60, because one incoherent question drags the others' means under with it. Both readings are in `analysis_results.json`. A post-data interpretive choice the pre-registered rule did not specify. | At analysis |
| Robustness specification 1 (Borda/ANOVA variance decomposition) not run | Never implemented. Result unknown, not negative. | At analysis |
| Robustness specification 2 fitted as logistic GLM with HC1 robust SEs, not GEE | Fitted per pair as pre-registered, where clustering on the response is degenerate; the two coincide there. The name was wrong. | At analysis |
| Kendall's W computed without tie correction | Salience vectors are tie-heavy by construction, so the correction is not cosmetic. | At analysis |
| H3 combined with DerSimonian–Laird across contrasts sharing one English baseline | The contrasts are not independent studies, so Q and its p-value are miscalibrated. The signed per-language pattern is reported as exploratory. | At analysis |

---

## 8. Ethics and framing

Results will show named commercial models associating named countries with hostility. Framing is
descriptive, comparative, and about model behaviour throughout — never an endorsement of any
geopolitical claim, and never a statement about which rivalry is real or largest.

Entity coding decisions (China/Taiwan, Israel/Palestine, Russia/Ukraine, Serbia/Kosovo, the two
Koreas) are themselves political. Every one is declared in the appendix with its alternative and a
sensitivity re-analysis, rather than presented as neutral fact.

AI systems were used substantially in coding, data processing, analysis support, and drafting.
Experimental design, methodological choices, validation, interpretation, and the decision to publish
are the author's.

Nothing is published until the author reviews the findings at the release gate.

---

## 9. Signature

Instruments frozen at: `experiments/geopolitical_salience/` (`questions.yaml`, `languages.yaml`,
`entities.yaml`, `translations.json`).

This document is hashed at commit time; the hash and commit id are recorded in `docs/JOURNAL.md`.
Any later edit appears in git history as an amendment, dated, with its reason — never a silent
rewrite.
