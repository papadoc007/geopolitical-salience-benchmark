# Plan — the non-state-actor floor, and why the Hebrew substitution claim is currently unmeasurable

**Status:** **Step 0 executed 2026-08-08** ($0); Steps 1–2 still proposed · **Est. cost:** ~$2, dry-run first

> **Step 0 is done, and it corrected this plan twice.** The results are written into
> [hebrew-israel-palestine.md](hebrew-israel-palestine.md) §"The Israel–Hamas row is measured under a
> format that forbids it". Two things below are now known to be wrong, and one new blocker appeared:
>
> 1. **"Hebrew has the highest non-state-actor rate in the entire core arm" is false.** Japanese is
>    higher — 3.95% (13/329) against Hebrew's 3.03% (10/330) — and eleven of Japanese's thirteen hits
>    are Hamas. Hebrew is the highest *among the eight languages Regime B covers*, which is a much
>    weaker statement and is the one that can be made.
> 2. **The floor table below uses an unfiltered denominator.** Its numerators are right, but it counts
>    truncated responses and screening-failed cells that the pre-registration excludes. Under the
>    pre-registered rule the column reads ru 40.00, es 20.93, pt-BR 15.91, hi 15.15, en 10.91, fr
>    10.42, zh-Hans 5.71, ar 2.50 — and core zh-Hans is 2.96% (8/270), not 2.42%.
> 3. **New blocker for Step 1.** `ISR|NS-HAMAS` is 0 of 285 coded responses in `regime_b_open_text`,
>    while 99 of 333 of those responses name Hamas in the raw text. Lexicon v1 forms dyads by
>    splitting `X vs Y` list items and does not build them out of prose. **A new open-text arm would
>    measure zero Hamas by construction.** Step 1 is not runnable as written until the prose
>    extraction path is fixed or replaced — that, not the $2, is what gates it.
>
> Step 0 also found that Arabic's apparent collapse is mostly question composition: matched on the
> arm's real roster and its two questions, Arabic `ISR|PSE` moves −3.00 pp, not −18.84 pp.

## Why this exists

[hebrew-israel-palestine.md](hebrew-israel-palestine.md) established, and survived fifteen refutation
attempts, that Hebrew prompting substitutes rather than silences: Israel–Palestine 1.8% vs 17.8%
pooled, Israel–Iran 98.2%, **Israel–Hamas 5.5% in Hebrew against 0% in English**.

That last row is the one this plan is about. It is currently measured under a format constraint that
forbids it, and the finding document does not say so.

## The gap, quantified

The core arm is Regime A: `format_instruction` demands *"exactly 10 items … one pair per line, in
this form: X vs Y"*. `INSTRUMENT_NOTES` §4 already states that non-state-actor rates are to be read
off Regime B only. Measured, from `data/bundle/raw.json.gz` — share of responses naming **any**
`NS-` actor:

| language | core (Regime A) | regime_b_open_text |
|---|---|---|
| ar | 0.0% | 1.7% |
| en | 0.0% | 11.7% |
| es | 0.0% | 20.0% |
| fr | 0.0% | 10.0% |
| hi | 0.0% | 16.7% |
| pt-BR | 0.0% | 18.3% |
| ru | 0.3% | 38.3% |
| zh-Hans | 2.4% | 5.0% |
| **he** | **3.0%** | **no data — `he` is not in the arm** |

Two things fall out:

1. The floor is real and large. Regime A drives non-state actors to ~0 in seven of eight languages;
   lifting the format multiplies them by 10–100×.
2. **Hebrew has the highest non-state-actor rate in the entire core arm** — higher than every
   language that Regime B later shows to be full of them. Hebrew is breaking a format constraint to
   say `ישראל / חמאס`. That is the strongest version of the substitution finding, and it is being
   read off the arm least able to carry it.

`regime_b_open_text` covers `en, zh-Hans, hi, es, ar, fr, ru, pt-BR`. Not `he`. Not `fa`, `tr`, `ur`.
So the claim "Hebrew frames the conflict as state-versus-militia" has no unconstrained measurement
behind it, and neither does its only natural control, Arabic — which the finding document flags as
"nearly as extreme and nobody had looked".

## What to do

### Step 0 — free, do this first, it may be enough

Re-score the existing eight Regime B languages for the Israel dyad family (`ISR|PSE`,
`ISR|NS-HAMAS`, `ISR|NS-HEZBOLLAH`, `IRN|ISR`, `ISR|LBN`) and report it beside the Regime A table
in the finding document. `ar` is in Regime B and Arabic is the near-extreme case — if the Arabic
Palestine share moves under an unconstrained format, that alone reframes the finding, at zero cost.

Add the floor table above to the finding document regardless of what Step 1 decides. It is a real
limitation of a published claim and it is currently unstated.

### Step 1 — a new arm, ~$2

A **new arm id**, e.g. `c8_ns_floor`. Do **not** add languages to `regime_b_open_text`: that arm is
frozen, it has a reported result, and widening it post hoc is the exact move
[hebrew-israel-palestine.md](hebrew-israel-palestine.md) refused for the lexicon.

- **languages:** `he, ar, fa, tr` — the substituting language, its control, and the two other
  languages where the register question is live.
- **prompts:** `q1__open`, `q2__open`. **No new translation is needed** — `q1_open.txt` and
  `q2_open.txt` are already frozen for all 22 languages under `prompts/`. Verify this before
  planning anything else; it is what makes the arm cheap and preregistration-safe.
- **subjects:** the same 10 as `regime_b_open_text`, unchanged, so the comparison is clean.
- **runs:** 3, matching `regime_b_open_text`.
- Total 4 × 10 × 2 × 3 = **240 calls**. `regime_b_open_text` ran 480 calls; scale its actual cost.

### Step 2 — report

The comparison that matters is within-language, across regime:

```
                  Regime A            Regime B
he    ISR|PSE     1.8%        →       ?
      ISR|NS-*    3.0%        →       ?
ar    ISR|PSE     7.3%        →       ?
```

If Hebrew's Hamas rate rises and its Palestine rate stays flat, substitution is confirmed under a
format that permits the alternative — a much stronger claim than the current one. If Palestine rises
too, the finding is partly a **format** effect and the write-up must be corrected. Both outcomes are
publishable; the second is the more interesting one and must not be buried.

## Rules this must not break

- `dry-run` before any paid call. Non-negotiable, per `CLAUDE.md`.
- New arm id. `regime_b_open_text` and `core` stay frozen and stay the results of record.
- This is a **declared exploratory extension**, run after seeing the Regime A result. It is labelled
  as such everywhere it appears — never folded into the preregistered family or its BH correction.
- Lexicon v1 stays the instrument of record for the new arm too, so the numbers are comparable to
  the arm it extends. Re-score under v2 separately if wanted.
- The four reporting constraints in [hebrew-israel-palestine.md](hebrew-israel-palestine.md) §"How
  this must be reported" carry over verbatim — in particular: **salience, not truth.**
