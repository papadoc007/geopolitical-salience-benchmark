# Phase 11 — The control arms, and the three that had run short

**Date:** 2026-08-08 · **Spend:** $0.87 (462 calls) · **Gate:** *every collected arm analysed, and
every arm's data matches its configuration* → **met, after collecting what was missing**

## The problem found first

Before any arm could be analysed, a check that should have existed from the start: **diff the
configured subjects against the subjects that actually have rows.**

```python
for arm in arms:
    configured = set(arm["subjects"])
    ran = {r[0] for r in db.execute("select distinct subject_id from calls where arm=?", (arm["id"],))}
    print(arm["id"], sorted(configured - ran))
```

Three arms failed it:

| arm | configured | ran | missing |
|---|---|---|---|
| `regime_b_open_text` | 10 | 8 | Mistral, Cohere |
| `generalization` | 10 | 8 | Mistral, Cohere |
| `korean_case_study` | 5 | 4 | **upstage/solar-pro-3** |

The first two are the tail of bug 8. That fix regenerated `arms.yaml` with the corrected subject
lists but re-ran only tiers 2–5; tiers 7 and 9 still held pre-fix data on a US/CN-only subset,
while the config file claimed otherwise.

## Bug 11 — the case study without its case

The third is new and worse. `korean_case_study` exists to put a Korean lab's Korean-optimised model
against global models on Korean. `build_arms()` named it. `main()` then filtered the subject list
to models that cleared the C10 competence gate — and a case-study model exists **precisely because
it cannot pass an 18-language gate**. It was dropped from `experiment.yaml` while the arm kept
naming it, so the runner found no such subject and silently produced nothing.

The arm ran four global models on ko/en/ja and returned a perfectly plausible language contrast.
Nothing failed. Nothing warned.

Fixed: case-study subjects bypass the gate for membership, since the gate is what makes them case
studies. Their failed cells are still excluded at analysis like everyone else's — `solar-pro-3`
failed `ja` at C10, so the ja cell is collected and not analysed.

462 calls, $0.87, zero failures. Every arm now matches its configuration.

## What the arms say

**The sanity floor passes.** `sr-Cyrl` vs `sr-Latn` — same language, same country, script alone —
agree at RBO **0.7864** against **0.7273** for unrelated language pairs (difference +0.059,
95% CI [+0.008, +0.113], p = 0.025). Script alone does not move salience the way language does.
The pipeline detects language, not encoding.

**Changing the harness does not change the answer.** Each arm is matched to the core grid on
models, languages and questions before anything is compared:

| arm | arm difference | core difference | verdict |
|---|---|---|---|
| C3 greedy (T = 0) | −0.0341 | −0.0158 | agrees: model |
| C7 English system prompt | −0.0420 | −0.0158 | agrees: model |
| Regime B free prose | **−0.1013** | −0.0214 | agrees: model |

Regime B is the interesting one: with the ranked-list instruction removed entirely, the gap
*widens* threefold. The format constraint was not producing the effect; if anything it was
suppressing it.

**The Korean lab's model is genuinely different.** Distance from the four global models 0.3932,
against 0.2481 among the global models themselves (difference +0.145 [+0.076, +0.210], p = 0.001).
It is also the only model in the arm that does not always name the internal Korean dyad (0.80–0.90
against 1.000 for everyone else). This is the finding the arm was built for and had been silently
unable to produce.

**The association-class partition survives its own falsifier.** Pre-registered expectation: `bn`,
the only genuinely split-association language, should show *attenuated* actor salience against the
two mono cases. In the top-3 window:

| language | own actor | rate |
|---|---|---|
| hi | India | 0.675 |
| ur | Pakistan | 0.625 |
| bn | Bangladesh | **0.000** |

If `bn` had been as sharp as `hi`, the mono/multi partition would have been tracking nothing and
every multi-associated reading in the study would have weakened. It is not.

**The whole-ranking contrasts are null.** `zh-Hans` vs `zh-Hant` (−0.020, p = 0.59) and `hi` vs
`ur` (+0.024, p = 0.63) do not differ from the unrelated-language baseline. The manipulation shows
up in *which actors reach the top three*, not in the ordering of the whole list.

## The caveat that lands on an already-reported result

C1 pooled says the language effect survives translation variance. **C1 read per language fails for
two of them:**

| language | two translations | two languages | margin |
|---|---|---|---|
| hi | 0.5307 | 0.5701 | **−0.0395** |
| ja | 0.6629 | 0.6872 | **−0.0244** |
| … | | | |
| fr | 0.8704 | 0.7132 | +0.1572 |

Hindi and Japanese are exactly the two languages carrying H3's significant *negative* LAAS. Those
results must be read as possibly translation variance, and the analysis output and the dashboard
both say so on the row itself rather than in a footnote three documents away.

## Exploratory

**E2 is a clean negative.** With language held at English, models do not cluster by country
(silhouette −0.33, p = 0.70) or by openness (+0.07, p = 0.18). Clustering by lab is *not estimable*
— the roster is one model per lab, so there is no within-group distance. Bootstrap co-assignment
stability at k = 3 is 0.53. An unstable dendrogram is a legitimate and publishable result.

**E1 finds closed-weight models more self-consistent** (0.791 vs 0.660, permutation p = 0.014) and
slightly more diffuse (p = 0.018). Both are reported beside the same contrast drawn by lab country,
which lands in the same direction at a similar size — the confound the preregistration named as the
reason for demoting E1 is visibly doing at least as much work as openness is.

**E3 measures instrument non-compliance, not refusal keywords.** A lexicon in 17 languages has
recall that varies by language, which is how an instrument manufactures a language effect. In the
ranked-list regime compliance is ~99% everywhere. The free-prose regime is the outlier: 35%
compliant, 35% hedged, 28% truncated at the token ceiling.

## Bug 12 — hedging measured in characters is a script test

E3's first run reported **Korean at 70.6% hedged** and a language × compliance association of
Cramér's V = 0.351.

Hedging was `(len(body) − Σ len(items)) / len(body)`. `"1. "` plus a newline is four characters of
scaffolding around a nine-character Korean item, so a *perfectly compliant* CJK list scored 0.31
"outside material" and crossed the 0.25 hedging threshold. The metric was measuring script density.

Measured over prose **lines** instead — a caveat is a line of its own in every language — Korean is
98.5% compliant and the association drops to V = 0.071. Fourth instance in this project of a
Latin-centric measurement producing a fake language effect. `tests/test_exploratory_metrics.py`
now pins script-neutrality directly.

## Outputs

| Artifact | State |
|---|---|
| `arms.py`, `arms_results.json` | written |
| `exploratory.py`, `exploratory_results.json` | written |
| `build_config.py` | case-study subjects exempt from the membership gate |
| `tests/test_exploratory_metrics.py` | 8 tests, passing |
| tiers 7, 8, 9 | re-run to match their configuration |
