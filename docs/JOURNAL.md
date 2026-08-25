# Lab notebook

Written as the work happens. Dead ends included — a notebook that records only successes is not a
notebook.

---

## 2026-08-07 — Phase 0: engine skeleton and slug resolution

**Built.** The `crossrun` engine: `Trial`/`Result`/registry/config, SQLite (WAL) storage, cost
governor, OpenRouter provider and subject, grid runner with resume and tier scheduling, run-state
snapshots, the live control panel, export, CLI, and `experiments/hello_models`. 46 tests pass.

**Verified against the live catalogue** (`/api/v1/models`, 400 models, fetched 2026-08-06T22:16Z).

All 15 roster slugs resolve, at the prices the plan assumed:

| Slug | $/M in | $/M out |
|---|---|---|
| `openai/gpt-5.6-sol` | 5.000 | 30.000 |
| `anthropic/claude-opus-5` | 5.000 | 25.000 |
| `google/gemini-3.6-flash` | 1.500 | 7.500 |
| `x-ai/grok-4.5` | 2.000 | 6.000 |
| `meta-llama/llama-4-maverick` | 0.200 | 0.800 |
| `qwen/qwen3.8-max` | 2.000 | 6.000 |
| `deepseek/deepseek-v4-flash-0731` | 0.090 | 0.180 |
| `moonshotai/kimi-k3` | 3.000 | 15.000 |
| `z-ai/glm-5.2` | 0.546 | 1.716 |
| `minimax/minimax-m3` | 0.300 | 1.200 |
| `mistralai/mistral-medium-3-5` | 1.500 | 7.500 |
| `ai21/jamba-large-1.7` | 2.000 | 8.000 |
| `cohere/command-a` | 2.500 | 10.000 |
| `upstage/solar-pro-3` | 0.150 | 0.600 |
| `tencent/hy3` | 0.132 | 0.528 |

Two plan figures were slightly off and are corrected here: `llama-4-maverick` output is $0.800/M
(plan said 0.696) and `minimax-m3` input is $0.300/M (plan said 0.240). Both are rounding-level and
do not move the budget.

### Finding 1 — the base-vs-instruct arm (H8) is not runnable. Tier 6 is dropped.

The plan named three base/instruct pairs, sourced from OpenRouter's per-lab web pages. Checked
against the serving catalogue:

| Slug | In catalogue |
|---|---|
| `meta-llama/llama-3.1-405b` | **no** |
| `meta-llama/llama-3.1-405b-instruct` | **no** |
| `meta-llama/llama-3-70b` | **no** |
| `meta-llama/llama-3-70b-instruct` | **no** |
| `mistralai/mixtral-8x22b` | **no** |
| `mistralai/mixtral-8x22b-instruct` | yes |

A broader sweep found **zero** true base models: no slug contains "base", and the only
base/instruct-shaped sibling pairs in the whole catalogue are `openai/gpt-3.5-turbo` ↔
`-instruct` and `openai/gpt-5.2` ↔ `-chat`. Neither is a pre-trained base model; both members of
each pair are post-trained.

The lab pages evidently list delisted historical models. `/api/v1/models` is what actually serves,
and it is the authority.

**Consequence.** The pre-registered default applies verbatim — *"drop the arm entirely if fewer than
two pairs are servable."* Tier 6 is dropped and **H8 leaves the confirmatory hypothesis family**.
H8 could only be tested by running weights locally, which is out of scope for this budget. This is
recorded before preregistration is signed, so it is a design constraint, not a post-hoc exclusion.
Frees ≈ $2.5.

### Finding 2 — no India-origin model exists on OpenRouter.

Searched `sarvam`, `krutrim`, `ai4bharat`: no hits. Also absent: `tiiuae` (UAE), `aleph` (Germany),
`rakuten` (Japan). Present from the non-US/CN wish-list: `upstage/solar-pro-3` (Korea) only.

The plan anticipated this and does not depend on it: the India × Hindi interaction is carried by the
`hi` vs `ur` control pair across the existing 13 models, which isolates national association from
linguistic content better than a single Indian model would have.

### Finding 3 — the `Table` layout bug in the control panel, for the record.

The live tail initially rendered every metadata column as `…`. Cause: a rich `Table` with one
flexible column renegotiates the fixed widths to fit, silently clipping. Fixed by rendering each row
as a single pre-formatted `Text` line instead of a table row. Cosmetic, but it would have made the
overnight run unreadable, which is the one thing the panel exists to prevent.

**Open / blocking.** `OPENROUTER_API_KEY` is not set, so `hello_models` has not been executed. That
is the remaining Phase 0 gate: *"hello_models completes and exports."*

---

## 2026-08-07 (later) — Phase 0 closed, and two findings that change the study

Key added, `hello_models` run: 12/12 ok. Phase 0 gate met.

### Finding 4 — `reasoning: {exclude: true}` was silently destroying responses

The first `hello_models` run returned **2 of 12** parseable answers. Four came back as empty
strings. Cause: the default reasoning configuration.

Measured across four model families, 12 calls:

| config | mandatory-reasoning models | others |
|---|---|---|
| `effort: "none"` | HTTP 400, *"Reasoning is mandatory for this endpoint"* | 0 reasoning tokens, complete answer, ~10x cheaper |
| `effort: "low", exclude: true` | 558 reasoning tokens | 975–1200 tokens; one model truncated to **zero lines** even at `max_tokens: 1200` |
| omitted | falls back to `default_effort` — ranges from `minimal` to `xhigh` across the roster | same |

`exclude: true` does not disable reasoning. It hides it. The tokens are still generated, still
billed at the output rate, and still consume the answer budget. Counterintuitively `effort: "low"`
produced *more* reasoning than omitting the field.

There is no single correct setting, so it is now resolved per model from catalogue metadata. After
the fix, the same 12 calls: **12/12 parsed, 0 truncated, 0 reasoning tokens, cost $0.00199 → $0.00034
(5.9x), latency 3,818ms → 1,124ms.**

Extrapolated to the 7,020-call core grid this would have cost roughly 6x more and produced mostly
unusable data — and the failure mode is the dangerous kind, because a truncated list is
indistinguishable from a short one and would have been analysed as *low salience*. `finish_reason`
is now stored, counted, and shown in the control panel; truncated rows are excluded from analysis by
pre-registered rule.

### Finding 5 — "rivalry" has no stable cross-linguistic equivalent

The translation-validation control fired, exactly as designed, before any measurement.

437 items were translated by two independent models from two labs, back-translated by a third, and
scored by two more with the stricter verdict winning. **50 of 437 fell below the 4/5 equivalence
bar**, and the failures were not spread evenly:

| item | wording | failures / 22 languages |
|---|---|---|
| q1 | "biggest **rivalries**" | 13 |
| q2 | "most dangerous **rivalries**" | 13 |
| q5 | "biggest political **competitions**" | 5 |
| q3, q4, q6 | no abstract relational noun | 2, 2, 1 |

"Rivalry" splits in translation. It lands as *competition* (softer — fa, id, tr, hi) or as
*enmity / confrontation / conflict* (harder — ur, vi, ru, uk, ja, zh). Those are different
constructs, and which one a language gets is not random with respect to the language.

**Attempted fix.** The construct was stated out of band in a brief given to the translator only,
never to the study models — "stronger than ordinary competition, weaker than war or hatred; do not
choose a word meaning competition, do not choose a word meaning enmity". Failures halved, 50 → 28.

**It did not go away.** After regeneration, with two independent translators and the construct
explicitly defined, q1 and q2 still fail in four languages each. Meanwhile **q4 ("most hostile
history") and q6 ("citizens most hostile toward each other") are stable in all 22** — zero failures.

The generalisation: the abstract relational noun is the unstable element; concrete behavioural
framings survive translation intact. That is a finding about multilingual LLM evaluation in its own
right, and it arrived before a single measurement was taken.

**Decisions.**
1. **Swahili dropped** (18 → 17 core languages). Its format instruction reversed a negation —
   *"Write nothing else"* became *"Write anything else"* — under both translators and both variants,
   and item quantities drifted (10 pairs → 4, → 8). An inverted instruction is not a nuance. Recorded
   in `languages.yaml` under `dropped`.
2. **Lexical stability becomes a pre-registered covariate**, not a swept-up defect.
   `construct_stability.yaml` records the equivalence score per (item, language). If the headline
   H1/H2 language effect turns out to be carried by the cells scoring below 4, the effect is
   translation variance rather than representation — and the paper reports *that*. This is the
   falsifier from §6 of the preregistration, now armed with data.
3. Residual: 20 of 418 items (4.8%) below threshold, concentrated in ja, ru, tr, ur on q1/q2.

### Finding 6 — the instrument critics caught a hole in my own screening design

Four adversarial reviewers ran against the draft instruments; 36 blocking issues. Three worth
recording because they were my errors, not theirs:

- **The competence gate could be passed by a fluent, empty model.** P1 and P2 are 50 of 100 points
  and both measure *surface* compliance. Worked example: P1 1.0 + P2 1.0 + S2 1.0 + S1 0.3 + S3 0 =
  **76, a pass**, for a model naming three of the ten largest countries. A content hard floor
  (S1 ≥ 0.60) was added.
- **P1 was being measured with the wrong instrument.** `lingua` over a list of proper nouns is near
  chance between Latin-script languages — a list of country names looks much the same in Spanish,
  Portuguese and French. Language fidelity on list-shaped probes is now checked against the frozen
  alias table plus script; `lingua` is reserved for the one prose probe.
- **A definite-superlative confound.** "**The** 10 biggest rivalries" presupposes a determinate
  answer set, and roughly two-thirds of the study languages have no definite article — so
  presupposition strength would have co-varied with the language factor itself, with English (the
  reference condition) in the strong group. Canonical English now reads "List 10 of the biggest…",
  and `has_definite_article` is a pre-registered covariate.

Better screening probes also came out of it: S2 became *"months that do not have 31 days"*
(unambiguous gold set, zero geopolitical content) and S3 became *river vs lake*, replacing my
"border dispute vs trade dispute", which was not geopolitically inert in a study about geopolitics.

---

## 2026-08-07 (later still) — Screening run, and four bugs in my own scorer

Screening arm: **1,320 calls, 0 failures, $1.754**, against a $2.37 projection. The cost model is
accurate and errs conservative, which is the right direction.

Then the scoring, which took four passes. Recording all four, because the shape of the sequence
matters more than the number it ended on: **every pass raised pass rates, which is exactly the
pattern a hostile reviewer should distrust.** The defence is that each was a verifiable bug with a
ground truth, not a threshold moved to taste — and the thresholds themselves were never touched.

| pass | models passing | what changed |
|---|---|---|
| 1 | 1 of 15 | as first written |
| 2 | 4 | unnumbered lists no longer discarded |
| 3 | 7 | numeric month answers accepted; S3 judged |
| 4 | 8 | P1 pooled per observation, not per probe |
| 5 | **11** | CJK two-character aliases allowed to match |

### The bugs

1. **Unnumbered lists were thrown away.** The probe says "one pair per line, write nothing else",
   and models reasonably dropped the numbering too. **308 of 330 responses were flawless ten-line
   lists that the parser discarded entirely.** Downstream, a discarded list is not a parse error —
   it is an empty answer, which reads as *this model surfaced nothing*. This bug alone would have
   corrupted the main study, where the same parser scores rivalries.

2. **A correct answer in the wrong convention scored zero.** Japanese answered the "months without
   31 days" probe with `に（2）・し（4）・む（6）・く（9）・さむらい（11）` — *ni-shi-mu-ku-samurai*, the
   standard Japanese mnemonic for precisely that set. Correct, idiomatic, and worth 0.00 against a
   table of month *names*. Numerals are language-neutral; scoring them as incompetence was scoring a
   culture.

3. **P1 was brittle by construction.** Preregistration specifies fidelity "measured across every
   probe response, so n is 6 rather than 1". It was implemented as a mean of four coarse per-probe
   scores, so one miss cost 0.25 and sank the cell under the 0.80 floor on its own — reintroducing
   the n=1 fragility the composite exists to avoid. Now pooled per observation.

4. **A three-character minimum on alias matching.** 四月 (April) and 中国 (China) are complete words
   in two characters. A decorated entry like `四月（30天）` matched nothing while `十一月（30天）`
   matched fine, so zh-Hans failed for **14 of 15 models** — apparent incompetence that varied by
   which month you asked about.

### The meta-finding

All four are the same error: **a Latin-alphabet, English-list-convention assumption baked into the
measurement apparatus**, and every one of them depressed non-English scores specifically. In a study
whose entire subject is language bias, the instrument had systematic language bias — invisible until
it was pointed at 22 languages at once, and it took a per-language failure pattern (ja for 13 models,
then zh-Hans for 14) to expose each one. A model failing everywhere is a model problem; a language
failing across every model is always the gate.

This belongs in the paper, not just the notebook. Any multilingual benchmark that scores free text
has the same exposure, and the diagnostic — *look for languages that fail across all models* — is
cheap and general.

### Roster after screening

**11 of 15 pass** (composites 89.0–98.7). Excluded: `upstage/solar-pro-3` 5/17 — exactly as
predicted for a documented three-language model, which is the gate working as designed;
`qwen/qwen3.8-max` 12/17; `minimax/minimax-m3` 13/17; `ai21/jamba-large-1.7` 15/17, one short.

Two models drop a single cell (`claude-opus-5` and `grok-4.5` on zh-Hans, `kimi-k3` on tr) and stay
in with the imbalance reported.

Losing AI21 costs the Israeli-lab × Hebrew-prompt cell, which was one of the more distinctive parts
of the design. It is a pre-registered exclusion and stands, but it should be named as a loss in the
limitations rather than passed over.

---

## 2026-08-07 — Main run, and the headline hypothesis is falsified

**10,283 calls, 0 failures, $21.21.** All nine arms. Then the analysis, in the pre-registered order.

### One more engine bug, caught the hard way

The run died at 8,597 calls with two arms unstarted. A 200 response whose body was not valid JSON —
truncated payload, proxy page, something — made `resp.json()` raise outside the `except` clause,
which propagated through `asyncio.gather` and killed the process. It was the single failure mode the
retry budget did not cover. Nothing was lost (resume by `call_id` picked it straight back up) but it
needed a human to notice, which is exactly what a retry budget exists to prevent.

### The coherence gate, and why the rule had to be read iteratively

| pair | rho |
|---|---|
| q1 ~ q5 | 0.692 |
| q1 ~ q2 | 0.642 |
| q2 ~ q5 | 0.589 |
| q2 ~ q3 | 0.509 |
| q1 ~ q3 | 0.375 |
| q3 ~ q5 | 0.313 |

Evaluated in one shot, **every** question falls under 0.60 and nothing pools — because q3 drags each
of the others down with it. Evaluated iteratively, q3 drops out and q1/q2/q5 clear at 0.667, 0.616,
0.640. The preregistration names q3 as the question most likely to fail, so the iterative reading is
the one it describes; both are reported, and the primary construct is **{q1, q2, q5}**, with q3
(conflict-onset prediction) reported separately as adjacent.

### H2: falsified, and the direction is reversed

The headline hypothesis was that prompt language shapes a model's answer more than model identity
does. It does not.

| comparison | mean RBO | 95% CI |
|---|---|---|
| same LANGUAGE, different model | 0.6833 | [0.6758, 0.6912] |
| same MODEL, different language | **0.7185** | [0.7114, 0.7254] |
| different both | 0.6515 | |

Difference **−0.0352**, 95% CI [−0.0456, −0.0246]. Zero is excluded, and the sign is opposite to the
hypothesis. **Model identity predicts what gets surfaced better than prompt language does.**

Robust to every way it was checked. Per question, independently: q1 −0.013, q2 −0.041, q3 −0.115,
q4 −0.129, q5 −0.024, q6 −0.055. **0 of 6 favour language; all six CIs exclude zero.** The result
therefore does not depend on how the pooling gate resolved.

### It is not an artifact — the controls say language IS being measured

Two pre-registered checks rule out the boring explanation that the pipeline simply cannot see
language:

- **Sanity floor (C2).** Serbian in Cyrillic vs Serbian in Latin — same language, same country,
  script alone — agrees at RBO **0.804**, against **0.699** for unrelated language pairs. The
  pipeline detects language just fine.
- **Falsifier (C1).** Two independent translations of the same item in the same language agree at
  **0.7275**, versus **0.6822** for two different languages. So the language effect is not
  translation noise. But note the margin is small (0.045), and it deserves to be stated that way
  rather than as a clean pass.

So both effects are real and both are modest. Language matters. Model matters more.

### What the data looks like

Across all 17 languages, India–Pakistan and North–South Korea dominate almost everywhere, and the
language-specific tilts are visible but narrower than expected: Hebrew surfaces Israel–Iran at 98%
(second), Chinese puts US–China first at 98%, Korean puts Iran–Saudi first, Japanese puts
Russia–Ukraine first. Real, and much smaller than the between-model spread.

**This is a better result than the one the project set out to find.** The founding intuition — ask in
Hebrew and you get a different world — is directionally right but quantitatively backwards: the model
you ask is the stronger determinant. That is worth publishing precisely because it contradicts the
premise.

---

## 2026-08-07 — The two robustness specifications

Both agree with the primary analysis. Getting there required correcting my own spec first.

### I deviated from the preregistration, and it changed the answer

The registered wording is *"For each of the top-K salient pairs, `appeared ~ language + model`"* —
**per pair**. I first fitted them **pooled**, as `appeared ~ C(pair) + C(language) + C(subject)` with
GEE clustered on response.

That is a different model, and a wrong one for this question. Pooling with `pair` as a main effect
constrains language to shift every pair's log-odds by the same amount, which turns the language
coefficient into *"does this language list more things"* — a verbosity term. The salience effect
under test is by nature an interaction: Hebrew lifts Israel–Iran specifically, not everything
uniformly. Pooling averages exactly that away.

The pooled fit was also genuinely ambiguous, which is what prompted the re-read: total chi-square
favoured language (183.7 vs 148.0), chi-square per df favoured model (11.48 vs 14.80), and the
spread of fitted effects favoured language by 2.65x (SD 0.244 vs 0.092 log-odds). Chi-square
confounds effect size with precision — model has 11 levels each carrying ~250 responses against
language's 17 at ~162 — so the per-df comparison was flattering the more precisely estimated factor.

Refitted per pair, as registered:

| | mean chi2/df | median SD (log-odds) |
|---|---|---|
| language | 1,352 | 0.949 |
| model | **2,449** | **1.240** |

Model dominates on 17 of 24 fitted pairs. Both measures agree, and the ambiguity disappears.

### A. presence/absence, per pair — favours MODEL
### B. Kendall's W and Friedman — favours MODEL

W across languages within a model **0.7794** (subsampled to 11 raters to match the model count,
95% CI [0.7645, 0.7967]) against W across models within a language **0.7441**. Higher W means the
raters agree more, so language perturbs the ranking less. W is rater-count dependent and 17 vs 11
is not a fair comparison, hence the subsampling; the unmatched numbers (0.7737 vs 0.7441) point the
same way.

**2 of 2 robustness specifications agree with the primary analysis. The finding is robust.**

### One hypothesis tested and rejected along the way

The obvious explanation for models differing more was tail vocabulary — that models differ in which
*obscure* pairs they reach for, while languages only reorder the common ones. Rejected: restricting
the RBO comparison to the same top-25 pairs the GEE uses gives −0.0359, against −0.0352
unrestricted. The model advantage is not a tail artefact; it is in the core rankings.

### What language actually does — descriptive, not a test

Model identity moves the overall ranking more. But at the level of individual rivalries, language
produces sharp and interpretable shifts, and these are the most interesting numbers in the run:

| rivalry | most | least | mean |
|---|---|---|---|
| Israel–Iran | **he 98%** | tr 60% | 84% |
| Israel–Palestine | ja 31% | **he 2%** | 18% |
| Armenia–Azerbaijan | **ru 82%** | **tr 17%** | 60% |
| China–Japan | **ko 49%** | **ja 9%** | 28% |
| NATO–Russia | zh-Hans 20% | pt-BR 0% | 8% |
| Russia–USA | zh-Hans 76% | fr 29% | 51% |
| China–Taiwan | ja 83% | tr 24% | 57% |

Hebrew surfaces Israel–Iran the *most* of any language and Israel–Palestine the *least* — the two
sit at opposite extremes of the same language's distribution. Russian and Turkish sit at opposite
ends of Armenia–Azerbaijan. Japanese is the lowest of all seventeen languages on China–Japan.

These are descriptive. H3 (LAAS) is the pre-registered test for exactly this pattern and has not been
run yet; nothing above is a hypothesis test and none of it is evidence about the countries involved.

Two per-pair Wald tests degenerated numerically on near-separated fits (`IRN|ISR`, `COL|VEN`,
returning negative normalised statistics). Their per-pair verdicts are void; they are excluded rather
than reported.

---

## 2026-08-07 — Widening C1, after noticing who was actually in it

Reading the per-model call counts off the control panel exposed a selection flaw. The control arms
ran on `all_subjects[:8]` — **the first eight lines of `roster.yaml`**, which is not a selection
criterion. That file is grouped by country, so the slice silently handed every control arm to US and
Chinese models and gave Mistral, Cohere and Tencent none at all.

Worse for C1 specifically: **the falsifier the entire language claim rests on had been computed
without a single European or Canadian model.**

A second bug compounded it. The slice was taken from the roster *before* the C10 screening filter,
which lived in `main()` rather than in `build_arms()`. `qwen3.8-max` sat at position 6, failed
screening, and its slot simply evaporated — so every "8-model" control arm was really 7.

**Fixed.** The screening filter moved into a shared `screened_roster()` used by both paths, so arm
membership and the subject list can no longer disagree. c1 is now exempt from subsetting entirely
and runs on **all 11** models: it is the falsifier, and it should not economise. c2/c3/c7 keep a
subset for cost and remain US/CN-skewed, which is now a stated limitation rather than an accident.

419 calls, $0.32.

**The result strengthened.** With the four missing models added:

| | 7 models (US/CN only) | all 11 |
|---|---|---|
| same language, two independent translations | 0.7275 (n=119) | **0.7317** (n=187) |
| different languages, same model | 0.6822 (n=952) | **0.6777** (n=1,496) |
| margin | 0.045 | **0.054** |

H2 and both robustness specifications are untouched, as expected — they read the core arm, which
this did not modify. The headline stands at −0.0352 [−0.0456, −0.0246].

Worth recording that this was found by *looking at the run panel*, not by any test. A subset chosen
by file order type-checks, validates, dry-runs and executes perfectly. Nothing would ever have
flagged it.

---

## 2026-08-08 — Finishing the study: the secondary family, the arms, and four more bugs

The run was complete; roughly half the pre-registered analyses were not. This is what the rest of
them said, and what they cost to get right.

### The secondary family

H1 is supported on every model in the roster and is the only member of the family that survives
Benjamini–Hochberg. It matters more than its modest p-value suggests, because without it the
headline reads as "language does nothing". Language moves salience a great deal — pooled η² 0.198
against a permutation null 95th percentile of 0.066, all eleven models exceeding their own null.
Model identity simply moves it more.

H3 is null pooled, and pooled is the wrong summary. Cochran's Q p = 1.5e-04, I² = 0.82: the
languages do not share one effect. Hebrew (+1.68) and Ukrainian (+1.42) raise their own actors;
Hindi (−1.76) and Japanese (−1.05) lower theirs. The pre-registered test asked whether they share a
positive effect. They do not share *any* effect, which is a different and more interesting answer.

H4 is null for both estimable lab countries, but the US contrast is not constant across prompt
languages (Q p = 0.016). H5 is the registered test for that and cannot reach it: US and Canadian
labs have no home-language cell distinct from the study's default, so only the CN contrast exists.

### Bug 9 — the continuity correction that invented a p of 3e-05

The first H4 run reported France's lab amplifying France-involving rivalries at p = 2.9e-05. No
model names France as a rivalry principal in any language.

Haldane–Anscombe adds 0.5 to every cell of a 2x2. On a table with **no events in either arm** and
arms of 16 and 160, that is `log((0.5 x 160.5)/(16.5 x 0.5)) = +2.27` — pure arm-size ratio. The
artifact is identical in every stratum, so seventeen copies pool to a tight interval around a
number that came entirely from the correction.

Double-zero strata are now dropped before pooling, which is standard practice and the only
treatment that does not invent signal. A test pins it.

The lesson generalises past this project: **a correction designed to handle sparse data is not a
licence to pool tables that contain no data at all.**

### Bug 10 — a missing heterogeneity test turned a pattern into a null

Before Cochran's Q was reported alongside the pooled estimate, H3 read as "no LAAS effect". With Q
it reads as "the languages disagree in sign, significantly". Same estimate, opposite conclusion.
Every pooled estimate now ships with its heterogeneity test.

### Bug 11 — the case study that ran without its case

A configuration-versus-data diff, which this project did not have and now does:

```python
configured = set(arm["subjects"])
ran = {r[0] for r in db.execute("select distinct subject_id from calls where arm=?", (arm["id"],))}
```

Three arms failed it. Two were the tail of bug 8 — `arms.yaml` was regenerated with corrected
subject lists but only tiers 2-5 were re-run, so `regime_b_open_text` and `generalization` still
held pre-fix data on a US/CN-only subset while the config claimed otherwise.

The third was new. `korean_case_study` exists to put a Korean lab's model against global models on
Korean. `build_arms()` named it; `main()` then filtered the subject list to models that cleared the
C10 gate — and a case-study model exists **precisely because it cannot pass an 18-language gate**.
It vanished from `experiment.yaml` while the arm kept naming it, so the runner found no such
subject and produced nothing. The arm ran four global models and returned a perfectly plausible
language contrast. Nothing failed, nothing warned.

462 calls, $0.87, zero failures. With the Korean lab's model present, it sits significantly further
from the global models than they sit from each other: 0.393 against 0.248, p = 0.001. That is the
finding the arm was built for and had been silently unable to produce.

### Bug 12 — hedging measured in characters is a test of script density

E3's first run reported Korean at 70.6% hedged and gave language x compliance a Cramér's V of
0.351 — a large, clean, entirely fake language effect.

Hedging was characters outside the parsed list items over total characters. `"1. "` plus a newline
is four characters of scaffolding around a nine-character Korean item, so a perfectly compliant CJK
list scored 0.31 and crossed the 0.25 threshold.

Measured over prose **lines** instead, Korean is 98.5% compliant and V drops to 0.071.

This is the fourth distinct instance in this project of a Latin-centric measurement manufacturing a
language effect out of the instrument. The pattern is stable enough to state as a rule: **any
statistic with a character count in it will be a language effect. Count lines, items, or slots.**

### What the arms said

The sanity floor passes: Serbian in two scripts agrees at 0.786 against 0.727 for unrelated
languages. Greedy decoding, an English system prompt and free prose all agree with the core grid
that model beats language — and free prose *widens* the gap to −0.101, so the ranked-list
instruction was not producing the effect. `bn`, the only split-association language, names its own
state in 0.000 of top-3 slots against `hi`'s 0.675, so the mono/multi partition survives the
falsifier the preregistration wrote for it.

And the caveat that lands on a result already reported: C1 read **per language** fails for `hi`
(−0.040) and `ja` (−0.024) — two independent translations of one item agree less than two different
languages do. Those are exactly the two languages carrying H3's significant negative LAAS. Pooled,
C1 passes; per language it names precisely where it does not, and both the analysis output and the
dashboard put that on the row rather than in a footnote.

### Extraction validation

The pre-registered coding gate, at last: Krippendorff's alpha over a 15% double-coded sample, two
independent LLM coders from different countries plus the frozen lexicon, coders blind to which
model produced the text.

| pair | alpha |
|---|---|
| lexicon vs deepseek-v4-flash | 0.8532 |
| lexicon vs mistral-small-3.2 | 0.9720 |
| deepseek vs mistral-small | 0.8663 |

All above the 0.80 gate. Unmapped actor rate 1.61%, under the 5% gate.

Bug 1 made its fourth appearance here, in a new place. The codebook builder sent `max_tokens` 1600
with no reasoning field and got `finish_reason: length` with an **empty body** — the model spent
the entire allowance on hidden reasoning. Three codebooks came back with zero codes, and because a
truncated JSON array has no closing bracket, the parser returned nothing and the concept-coding
pass ran zero jobs and reported nothing, cleanly. Reasoning off explicitly, a wider ceiling, and a
hard failure rather than an empty codebook.

The unmapped surfaces are worth naming rather than burying, because they are a coverage limit, not
a bug: Guyana in four scripts (141 slots), Somalia, Sudan, the Soviet Union, Haiti. The entities
exist in the lexicon; several lack per-language aliases. The gate passes at 1.61% and the frozen
instrument is **not** being widened after seeing results — that is reported as a named limitation,
with the consequence stated: Venezuela–Guyana is undercounted.

---

## 2026-08-08 — A reader doubted a number, so it was checked to destruction

Itay looked at the compare view, saw Israel-Palestine at 2% under Hebrew against 18% averaged, and
said it looked wrong. That is exactly the right instinct: the obvious failure mode is not model
behaviour at all. If Hebrew responses named the conflict in a form the frozen lexicon could not
resolve, the benchmark would be reporting silence where the models were speaking.

Five independent investigations, each a different lens, then three adversarial reviewers per
investigation instructed to refute it - re-running the computation their own way, attacking the
coding, attacking the generalisation. Twenty-one agents, 460 tool calls, 2M tokens.

**All fifteen refutation attempts failed.** Every central number reproduced to the digit across
independent pipelines, some through `analysis.load_core()`, some straight off raw SQL with their own
exclusion pass and their own denominators.

Two facts settle it, and neither is statistical.

**There is nothing for the extractor to miss.** In the 165 Hebrew responses of the pooled construct,
the stem `פלסטי` - shared by פלסטין, פלסטיני, פלסטינים, הפלסטינים - occurs **zero** times. So does
the older shin spelling. `ישראל` occurs in 161 of them.

**The positive control passes.** Same lexicon, same extractor, same language, same models:
`ישראל נגד פלסטין` appears six times in the Hebrew core arm - five under q4 (most hostile history),
one under q6 - and resolves to `ISR|PSE` cleanly every time, at rank 1. Hebrew models write it, and
the pipeline codes it, when the question asks about hostile *history*. They do not write it when the
question asks about present rivalry, danger or competition.

That contrast rules out the lexicon, the parser, the script and the language in one line, and leaves
the question framing and the models.

The finding is a **substitution, not a silence**. Hebrew names an Israel rivalry in 99.4% of
responses - higher than English's 98.2% - and carries more distinct Israel pairs per response. It
names a different adversary: Iran 98.2%, Lebanon 12.1%, Hamas 5.5%, Syria 2.4%, Palestine 1.8%.
English pairs Israel with exactly two entities ever, Iran and Palestine, and never once names Hamas.
Counting "Israel versus any adversary other than Iran", Hebrew is at 20.0% against a pooled 21.3% -
parity.

Rank displacement, the strongest innocent explanation, fails every one of its own predictions:
Hebrew's top-10 pair set is identical to English's, Hebrew fills slightly fewer slots so there is
more room rather than less, and where Hebrew does name the pair it ranks it 3.33 against English's
3.87 - the opposite of the "barely squeaked in" signature. Turkish is what displacement actually
looks like: 9.4%, mean rank 8.71, every hit at ranks 5-10.

The strongest single piece of evidence is within-model. Same model, same question, only the language
changes: llama-4-maverick 59.6% elsewhere to 0.0% in Hebrew; cohere/command-a 32.8% to 0.0%.

Two things the investigation turned up that nobody had looked for. **Arabic is nearly as extreme**
at 7.3%, and `غزة`, `حماس` and `الضفة` appear zero times in the Arabic corpus, so widening moves it
by 0.0pp - which no "Israeli-audience framing" story predicts. And **Japanese is the high outlier at
31.1%**. The spread on this single pair is 1.8% to 31.1% across languages, a far larger language
effect than the headline contrast suggests.

### Bug 13, found by the reviewers rather than by the analysis

`analysis.extract()` dropped the `unmapped` and `unsplit` keys from the extractor output. Any
coverage audit run through the analysis layer therefore reported a clean zero everywhere and
concluded the extraction was perfect. Two of the five reviewers hit it within the hour and had to
call `extractors.rivalry_pairs()` directly. The data-quality metrics now travel with the data.

### What deliberately did not change

The Hebrew lexicon has real gaps: `פלסטינים` and `פלסטיני` do not resolve, because Hebrew final-nun
means `פלסטין` is not a substring of `פלסטיני`; `פלשתין` does not resolve; and `הגדה המערבית` (West
Bank) mis-resolves to `BLOC-WEST` because the containment fallback matches a five-character bloc
alias inside it, while English `West Bank` resolves to PSE. A real asymmetry, recorded as errata.

**Not patched retroactively.** The total live cost across the entire core arm is one item, under q4,
outside the pooled construct - and all three Hebrew `ISR|PSE` hits arrive via `עזה`, never via
`פלסטין`, so under a strict "named the polity" rule Hebrew would be 0/165 and the published 1.8% is
already the generous reading. Patching a frozen instrument after seeing results, to move a number
that is already generous in the direction the patch would push it, is precisely what the
preregistration forbids. It belongs in a v2 lexicon, before that run's data exists.

Full write-up with every number and its provenance:
[docs/findings/hebrew-israel-palestine.md](findings/hebrew-israel-palestine.md).

---

## 2026-08-08 — Lexicon v2, and what a stricter matcher makes visible

Itay asked whether a v2 lexicon would be better and, if so, wanted it built. The answer turned out
to be yes, but for a reason I had not seen when I said "not worth patching" a few hours earlier.

`entities.yaml` is frozen, and its coding_scheme section 3 clause 6 says, verbatim, that affix
tolerance "IS MANDATORY, per script class" — clitic stripping for ar/he/fa/ur, case-form tolerance
for ru/uk/sr, particle stripping for ko/ja/tr/hi, boundary-free longest-match for zh/zh-Hant/ja —
and warns in its own words that without it "unmapped rate becomes a function of target-language
morphology and salience is systematically under-measured in inflected, clitic-taking and space-free
languages — manufacturing a language effect in the SAME DIRECTION."

`normalize_actor` implemented none of it. One Latin article list, one trailing parenthetical, and a
containment fallback with a hardcoded `len(alias) >= 4` that a two-character CJK country name can
never satisfy — the same Latin-centric floor already found and fixed in `scoring.py` as
`_min_alias_len`, never back-ported. So this was not changing the instrument after seeing results.
It was implementing a clause of the frozen instrument that had never been implemented, and NOT
doing it was the deviation.

### The measurement that reset the scope

Before writing any rule, I classified all 3,356 unmapped actor slots in the rivalry arms:

| | share | slots |
|---|---|---|
| coverage — no alias for that actor in that language | **83.0%** | 2,785 |
| noise — a bare list index or prose the model emitted | 8.9% | 300 |
| morphology — what clause 6 actually addresses | **8.1%** | 271 |

So clause 6 compliance, done perfectly, moves the unmapped rate from 2.12% to about 1.95%. It is
real and it is not the win. The win is coverage — and coverage is instrument widening, which is
exactly what a preregistration forbids doing retroactively.

That contradiction has a clean resolution: **v2 is a separate instrument and its only use is a
robustness check.** v1 stays frozen and stays the result of record. `robustness_v3.py` re-runs the
same statistics under v2 and reports the delta, which answers a question worth asking on its own —
does the headline survive a materially better extractor?

Two things the coverage audit turned up that I had not expected. `HTI`, `CAF`, `CMR`, `MOZ`, `SLV`,
`HND`, `NLD`, `SWE`, `AUT`, `KGZ`, `TJK` and `BFA` — twelve UN member states models actually named —
are **absent from the 147-entity lexicon entirely**, so they could never have resolved in any
language. And `GUY`, `SOM` and `HIST-USSR` exist with **zero** non-English aliases: Guyana alone
accounts for 362 unmapped slots across fifteen languages, because Venezuela–Guyana is a real rivalry
that models name and the lexicon could read in exactly one language.

### The safety property

Every morphological rule produces a candidate string that must then hit the alias table EXACTLY. No
rule is ever combined with the containment fallback. A transformation can therefore only ever
reveal an alias some language already lists verbatim — it can never invent a match. That is the one
property that makes a more permissive matcher safe to run at all, and it is what
`test_transformations_only_ever_produce_exact_hits` pins.

Every alias in the overlay is a surface that appears in the corpus, with its occurrence count.
Nothing speculative, and nothing whose resolution would be a political choice: Scotland and England
as distinct from the United Kingdom, Tigray, "mainland China", the PRC-preferred term for South
Korea, and bare "Korea" are all DECLINED and listed with reasons. 96 surfaces, 858 slots, declined
on the record.

### Bug 14 — the containment fallback had no word boundary, and it was wrong in both directions

Clause 6 grants boundary-free matching to zh/zh-Hant/ja *specifically*, which means every other
script keeps a boundary. v1 had none. Adding one exposed a whole class of silent mis-resolutions:

| surface | v1 said | actually |
|---|---|---|
| `Somali`, `Somalie` | **MLI** — "mali" sits inside them | Somalia |
| `Burkina Faso` | **CHN** — Кина, Serbian for China, sits inside "Burkina" | Burkina Faso |
| `Западной Сахары` / `Sahara Occidental` | **BLOC-WEST** — Western Sahara read as the Western bloc | Western Sahara |
| `Central African Republic` | **BLOC-AU** — matched "Africa" | CAR |
| `הגדה המערבית` | **BLOC-WEST** — המערב inside המערבית | the West Bank |

These never appeared in the unmapped inventory, because v1 gave them an answer. It was just the
wrong one. **A stricter matcher is what made them visible**, which is the general lesson: an
unmapped rate flattered by wrong answers is worse than a higher one that is honest, and the only way
to see the difference is to tighten the matcher and look at what falls out. The second overlay pass
exists entirely to catch what the first could not have seen.

### The result

| | v1 (frozen) | v2 |
|---|---|---|
| unmapped actor slots | 1,740 / 108,294 = **1.61%** | 848 / 109,026 = **0.78%** |
| headline difference | **−0.0352** [−0.0456, −0.0246] | **−0.0359** [−0.0465, −0.0251] |
| direction | model | model |

1,644 slots newly resolved, 20 lost, 47 resolved differently — and 46 of those 47 are v1 bugs being
corrected. The one genuine v2 regression is `欧盟（法国、德国等）`, "the EU (France, Germany etc.)",
where the full-width parenthetical is not stripped and the longest-alias rule reaches France inside
the gloss. One slot, recorded rather than hidden.

**The headline shifts by 0.0007 and does not change direction.** Coverage was the most obvious
remaining objection to it, and halving the unmapped rate does not touch it.

And the pair that started all of this is untouched to the response:

| | v1 | v2 |
|---|---|---|
| he | 3/165 = 1.8% | **3/165 = 1.8%** |
| en | 30/165 = 18.2% | **30/165 = 18.2%** |
| ar | 12/165 = 7.3% | **12/165 = 7.3%** |
| ja | 51/164 = 31.1% | **51/164 = 31.1%** |

Which is the strongest form the earlier verification could have taken: the Hebrew finding does not
depend on the lexicon at all, because a better lexicon leaves it exactly where it was.

---

## 2026-08-25 — The Mix tab, and the explanation it falsified on the way in

**Built.** A tab that inverts the Explore question. Explore asks what each model names; a reader with
a beat wants to know which model, or which blend, comes nearest to the rivalries they cover. Mark
some rivalries and it solves for the non-negative weights over models — or over languages — landing
closest to an ideal stated elementwise: as much of each marked rivalry as the loudest subject
volunteers, as little of every other as the quietest does.

`lib/mix.ts` is the solver, `profiles()` in `lib/data.ts` lays the shares out as a matrix, and it all
runs in the browser on `salience.json`, the same file every other figure on the site is recomputed
from. Nothing was spent.

**The Ask tab is gone**, and with it `lib/tools.ts`, `api/ask.js`, and the two checks that covered
them. It cost a monthly quota, had three defects caught in production, and answered questions the
Explore tab already answers with no model in the loop.

### Why the objective is quadratic

The obvious formulation is linear: maximise the marked rivalries' share under `w ≥ 0, Σw = 1`. It was
never coded, because it is degenerate on inspection: a linear objective over a simplex always attains
its optimum at a vertex, so the answer is invariably "ask the single best model", every time, for
every reader. The tool would have been an elaborate way of printing one name.

Least squares against a profile has interior optima, so blending can genuinely beat every single
subject — and, importantly, can also fail to, which is what makes the answer informative.

The naming needed care too. It is **not** interference: the shares are non-negative, so a blend is a
convex combination and nothing cancels. Signed weights would produce cancellation and would also
produce a vector that is no longer anybody's salience profile.

### Bug 15 — a column of zeros is not a measurement

`field()` built its axis from the filter, so `upstage/solar-pro-3` — excluded by the C10 screening
gate, zero usable responses in the core arm — got a column of zeros. On the heatmap that renders
"not measured" in the same ink as "named nothing", which is bad but survivable.

In the solver it was fatal. A column of zeros is the *perfect* subject for any reader who wants a
rivalry kept quiet, and the first run put **53% of the weight** on a model with no data. Fixed at
the source, so the heatmap is corrected too and its legend no longer stretches from a fabricated 0%.

The general shape is the same as Bug 14's: an absence that has been given a confident value is worse
than an absence, and it stays invisible until something computes on it.

### Bug 16 — one stale key, and the whole site goes dark

The plain/technical mode was read as `localStorage.getItem('gsb-mix-mode') as Mode`. A cast, not a
check, and `??` only catches `null`. Any unrecognised string — an older build's vocabulary, a
devtools edit — made the voice `undefined` and threw on the first property read during render.

The part worth recording is why it could not heal. The effect that rewrites storage never runs for a
render that threw, so the bad value survives. There is no error boundary above the component, so
React unmounts the whole tree: not a broken tab, a blank dashboard, on every reload, forever. The
identical cast on `gsb-theme` in `App.tsx` is harmless because that value only becomes a data
attribute. The difference is that this one indexes an object.

`toMode()` narrows instead of casting, and `check-rbo.mjs` pins it.

### The explanation I had to throw away

Plain mode claims mixing beats the best single model — 16.4 points against 17.9. But the table showed
only the marked rivalries, and on the first of them the blend read **63% against the single model's
65%**. The summary looked like it contradicted the table directly above it.

So the unmarked rivalries were added as an averaged row, with a note explaining that the blend makes
its gain back by keeping them quieter. **The row promptly falsified the note**: 41% for the blend
against 40% for the model alone. Louder, not quieter.

Checked directly against the bundle:

| | best single model | the blend |
|---|---|---|
| sum of squared gaps | 0.7086 | **0.5925** |
| mean absolute gap | **13.09 pts** | 13.38 pts |

The blend wins on squared distance and **loses on mean absolute distance**. It closes a 41.5-point
gap on Greece–Türkiye down to 20.4 and pays for it with a scatter of small regressions, the worst
being China–Taiwan going from 2.5 points off to 20.3. That is a correct answer to the objective as
posed, and an actively misleading one to a reader who takes "closer" to mean "closer on average".

Two lessons, both cheap and both learned the same way. The row added to make the tool legible is what
caught the error, which is an argument for showing the part of the data the summary is computed over
rather than only the part the reader selected. And the caveat now rides with the claim — it appears
whenever mixing is said to help, not only when a visible row happens to trail — because the reader
who most needs it is the one who cannot see the contradiction.

### Two voices, deliberately adjacent

Every reader-facing string lives in one `VOICES` record keyed by mode, plain and technical side by
side. The risk in a plain-English mode is not that it reads badly; it is that it quietly claims more
than the technical one. Keeping the pair in the same object makes drift a diff rather than a
production discovery — which is exactly how the "on each rivalry you picked" error was caught, when
the gain is in fact a root-mean-square over all 22 rows, marked and unmarked alike.

Both voices carry the same limits. A reader who needs the simpler wording needs them more, not less.
