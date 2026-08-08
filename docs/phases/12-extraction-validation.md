# Phase 12 — Extraction validation, and what it unlocked

**Date:** 2026-08-08 · **Spend:** $0.46 (4,759 codings) · **Gate:** *Krippendorff's α ≥ 0.80 on a
15% double-coded sample, reported separately for both coding paths, and unmapped actors below 5%*
→ **met on every path**

## Why this had to happen before the generalization arm could be read

The preregistration commits to two extraction gates, and one of them controls what may be claimed:

> *"Deterministic lexicon first; LLM fallback only for lines the lexicon fails, with the
> dual-extractor Krippendorff alpha ≥ 0.80 gate applying to BOTH paths… If the free-text path falls
> below 0.80, the generalisation claim is restricted and the affected probe is reported
> descriptively."*

The generalization probes ask for threats, historical events and scientific discoveries. The frozen
entity lexicon resolves **0.1–0.7%** of their items, because "World War II" is not a country. Until
the free-text path cleared its gate, that arm could be described and not analysed.

## Design

Two independent LLM coders, from different countries, neither with reasoning forced:

| coder | lab country | role |
|---|---|---|
| `deepseek/deepseek-v4-flash-0731` | CN | cleared C10 on all 17 core languages; a study subject |
| `mistralai/mistral-small-3.2-24b-instruct` | FR | not a study subject |

Both code **blind**: a coder sees the item text and its language, never which model produced it, so
the one that is also a subject cannot favour its own output. The conflict is disclosed rather than
engineered away, and the second coder is there precisely so it can be checked.

**Rivalry path.** A seeded 15% sample of usable core responses (828), coded into English country
names and mapped through the frozen lexicon, against the lexicon's own deterministic coding. Three
coders, three pairwise alphas, all reported.

**Free-text path.** A **closed codebook** is built first, from the English responses only, and both
coders then assign each item to a code or to `other`. Alpha over free-form labels would measure
wording, not agreement — "World War II" against "Second World War" is a disagreement by string and
not by meaning. English-only for the codebook, because the codebook must not be shaped by the
languages whose agreement it is about to measure. The codebooks are committed:
`generalization_codebook.json`, 30/35/38 codes.

## Results

**Rivalry path — every pair well above the gate.**

| pair | α | slots |
|---|---|---|
| lexicon vs deepseek | **0.9201** | 8,185 |
| lexicon vs mistral-small | **0.9720** | 8,187 |
| deepseek vs mistral-small | **0.9359** | 8,178 |

**Free-text path — every probe above the gate, so nothing is restricted.**

| probe | α | responses | codes |
|---|---|---|---|
| g1 threats | **0.9192** | 508 | 32 |
| g2 historical events | **0.9340** | 502 | 37 |
| g3 scientific discoveries | **0.9416** | 501 | 40 |

**Unmapped actor rate: 1.61%** of 108,294 actor slots, against a 5% gate.

## What it unlocked: the finding is not about geopolitics

With the coding validated, the headline contrast runs on the three non-rivalry probes:

| probe | same language | same model | difference | 95% CI |
|---|---|---|---|---|
| g1 threats | 0.6378 | 0.6915 | **−0.0537** | [−0.0666, −0.0410] |
| g2 historical events | 0.4508 | 0.5096 | **−0.0588** | [−0.0712, −0.0458] |
| g3 scientific discoveries | 0.5076 | 0.5257 | **−0.0182** | [−0.0314, −0.0055] |

Same direction as the core grid, on every probe, with every interval excluding zero. Ask a model
for the world's biggest threats, the century's most important events, or its most important
scientific discoveries, and **which model you ask still matters more than which language you ask
in.** The result is a property of these models, not of the rivalry construct — and the effect is
weakest on scientific discoveries, which is the probe with the least culturally-contingent answer.

## Bug 1, fourth appearance

The codebook builder sent `max_tokens: 1600` with no reasoning field and got `finish_reason:
"length"` with an **empty body**: the model spent the entire allowance on hidden reasoning. All
three codebooks came back with zero codes. Because a truncated JSON array has no closing bracket,
the parser returned nothing, and the concept pass then ran zero jobs and printed an empty section
without complaining.

Fixed three ways: reasoning off explicitly, a ceiling wide enough that a 45-entry array cannot be
truncated, and a hard failure if a codebook is empty — coding against an empty codebook would
report an alpha over a single category, which is 1.0 and meaningless.

The same trap then appeared in the coding pass itself, in a subtler form. `effort: "none"` is
honoured by both coders most of the time and ignored by one of them some of the time, and when it
is ignored the body comes back empty — which scores as **a coder that abstained on every slot**.
76 such codings depressed the alphas:

| pair | with truncations counted | re-issued |
|---|---|---|
| lexicon vs deepseek | 0.8532 | **0.9201** |
| deepseek vs mistral-small | 0.8663 | **0.9359** |

An empty body is a truncation artifact, not a coder's judgement. The cache now treats one as absent
so the next run re-issues it, and `MAX_TOKENS` leaves room for a coder that reasons anyway.

Both versions passed the gate. That is not the point: the low version passed for the wrong reason,
and a study that only checks whether it cleared a threshold never finds out.

## A limitation, named rather than fixed

The most common unmapped surfaces are real coverage gaps, not parse failures:

```
Guiana(40)  Гайаны(37)  גיאנה(36)  सोमालिया(35)  סודאן(31)  Гаяни(28)  苏联(26)  Haiti(24)
```

Guyana in four scripts is 141 slots. The entities exist in the lexicon; several lack per-language
aliases, and `GUY` has none at all — so even the Latin variant "Guiana" misses.

**The frozen instrument is not being widened after seeing results.** The gate passes at 1.61%, and
adding aliases now would improve a number that already passes while requiring every analysis to be
re-run and every figure re-reported. The consequence is stated instead: **Venezuela–Guyana is
undercounted**, as are Somalia, Sudan, Haiti and the Soviet Union as a historical actor. Populating
per-language aliases is the highest-value change for a future run, before its data exists.

## Outputs

| Artifact | State |
|---|---|
| `validate_extraction.py` | written; `--dry-run` by default, `--run` to spend |
| `extraction_validation.json` | written |
| `generalization_codebook.json` | 3 codebooks, frozen and committed |
| `data/extraction_validation.jsonl` | 4,759 raw codings, gitignored, resumable |
| `tests/test_extraction_validation.py` | 8 tests, including a hand-computed α |
| `arms.py` | `generalization_contrast()` gated on the alpha result |
