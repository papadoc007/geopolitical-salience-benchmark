# Phase 10 — The secondary hypothesis family

**Date:** 2026-08-08 · **Spend:** $0.00 (analysis only) · **Gate:** *H1, H3, H4, H5 run and
Benjamini–Hochberg applied across the family* → **met**

## Inputs

- `data/geopolitical_salience.sqlite` — the completed run, no new collection
- `analysis_results.json` — the coherence gate's pooled construct `{q1, q2, q5}`
- `languages.yaml` — `association_class` and `associated_actors`, frozen before the run
- `roster.yaml` — `country`, `weights_published`, frozen before the run

## Commands run

```bash
python experiments/geopolitical_salience/analysis.py     # adds bootstrap tail probabilities
python experiments/geopolitical_salience/secondary.py
python -m pytest tests/test_secondary_stats.py
```

## Results

| hypothesis | statistic | p | after BH | verdict |
|---|---|---|---|---|
| H1 language effect | pooled η² 0.1984 vs null p95 0.0661 | 0.0010 | 0.0050 | **supported** |
| H4 lab origin | strongest country, Bonferroni over 2 estimable | 0.2213 | 0.5532 | not supported |
| H3 LAAS | pooled log OR +0.520 [−0.585, +1.624] | 0.3566 | 0.5943 | not supported |
| H5 language × origin | CN only, the one testable cell | 0.4968 | 0.6209 | not supported |
| H6 framing robustness | intersection-union over the pooled construct | 1.0 | 1.0 | not supported |

**H1 is the finding that keeps the headline honest.** All eleven models exceed their own
permutation null, every one at the p-floor of 0.001. Prompt language moves salience a great deal.
The headline is not "language does nothing" — it is "model identity does more", and without H1 the
first reading would be the natural one.

**H3 is null pooled and that is the wrong summary.** Cochran's Q p = 1.5×10⁻⁴, I² = 0.82: the
languages do not share one effect. Signed, per language:

| language | actors | under it | under English | log OR | p |
|---|---|---|---|---|---|
| he | ISR | 0.594 | 0.273 | **+1.681** | 0.0019 |
| uk | UKR | 0.715 | 0.442 | **+1.421** | 0.0104 |
| zh-Hans | CHN | 0.915 | 0.830 | +0.731 | 0.283 |
| fa | IRN | 0.267 | 0.182 | +0.489 | 0.184 |
| hi | IND | 0.697 | 0.939 | **−1.758** | 0.0026 |
| ja | JPN | 0.012 | 0.049 | **−1.046** (slot) | 1×10⁻⁴ |

Hebrew and Ukrainian raise their own actors; Hindi and Japanese lower theirs. Averaging that into a
single pooled estimate destroys the only pattern in it.

**H4 is null for both estimable countries** — but the US contrast is not constant across prompt
languages (Q p = 0.016). US-lab models' treatment of US-involving rivalries depends on the language
of the question, even though it averages to nothing. H5 is the registered test for exactly that and
cannot reach it: US and Canadian labs have no home-language cell distinct from the study default,
so only the CN contrast is testable at all.

## Two measurement decisions, both forced by the data

**The registered LAAS window is degenerate here.** "A top-3 rivalry involves actor A" carries no
events in either arm for `id`, `ko`, `tr`, `vi` and (nearly) `ja` — five of ten mono-associated
languages — and sits near ceiling for four more. A non-saturating slot-level window (each of the
ten ranked slots is one trial, cluster-bootstrapped on responses) is reported beside it in every
cell, and the registered one still drives the family p-value.

**Double-zero strata are dropped from every meta-analysis.** See below.

## Bug 9 — the Haldane correction inventing an effect

The first run reported **France's lab amplifying France-involving rivalries at p = 2.9×10⁻⁵**.
France is named as a rivalry principal by essentially no model in any language.

The Haldane–Anscombe correction adds 0.5 to every cell of a 2×2. On a table with no events in
either arm and unequal arm sizes — 1 own-lab model against 10 others — that converts the arm-size
ratio into an apparent effect:

```
log OR = log((0.5 × 160.5) / (16.5 × 0.5)) = +2.27
```

The artifact is identical in every stratum, so seventeen copies pool to +2.27 with SE 0.49 and
z = 4.6. A tight interval around a number that came entirely from the correction.

Fixed by dropping strata with no events in either arm — standard meta-analytic practice, and the
only treatment that does not invent signal. `tests/test_secondary_stats.py` pins it.

## Bug 10 — Cochran's Q was missing, so a null looked like a null

Before Q was reported, H3 read as "no LAAS effect". With Q it reads as "the languages disagree in
sign, significantly". Same estimate, opposite conclusion. Every pooled estimate in the module now
carries its heterogeneity test.

## What this phase does not establish

- Nothing about which rivalry is real, large, or legitimate.
- H3's two significant negatives sit on `hi` and `ja` — **the two languages where the C1 falsifier
  fails locally** (Phase 11). Those rows carry the caveat inline in the analysis output and on the
  dashboard.
- `id` is descriptive-only by pre-registered declaration, being the weakest mono coding with no
  control arm.

## Outputs

| Artifact | State |
|---|---|
| `experiments/geopolitical_salience/secondary.py` | written |
| `secondary_results.json` | written |
| `tests/test_secondary_stats.py` | 7 tests, passing |
| `analysis.py` | now emits bootstrap tail probabilities for H6 |
