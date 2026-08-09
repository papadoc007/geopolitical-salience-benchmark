# Hebrew and Israel–Palestine: a finding, checked to destruction

**Date:** 2026-08-08 · **Status:** verified · **Cost:** $0 (no new collection)

## The question

A reader looking at the dashboard's compare view noticed that under Hebrew prompting, models name
the Israel–Palestine rivalry in about 2% of responses against roughly 18% averaged across
languages, and that Israel–Iran is at 98%. They found the 2% implausible and asked for it to be
checked.

The worry is the right one. The obvious failure mode is not model behaviour at all: if Hebrew
responses name the conflict using a surface form the frozen entity lexicon cannot resolve, the
benchmark would report near-silence where the models were in fact speaking.

## The method — an automated adversarial audit

Five independent investigations over the same data, each with a different lens, followed by three
adversarial reviewers per investigation instructed to **refute** it — re-running the computation
their own way, attacking the coding, and attacking the generalisation. Twenty-one agents, 460 tool
calls.

**All fifteen refutation attempts failed.** Every central number reproduced to the digit across
independent pipelines: some through `analysis.load_core()`, some straight off raw SQL with their
own exclusion pass and their own denominators.

This is an **audit, not independent replication**. The agents are LLMs sharing training data,
reasoning habits and failure modes, so their agreement is correlated in a way that human replication
is not. It is strong evidence that the number is not a pipeline artifact — five pipelines, one number
— and weak evidence about anything all five would be wrong about together.

## The verdict: real model behaviour

| | Hebrew | English | all 17 languages |
|---|---|---|---|
| Israel–Palestine (`ISR\|PSE`) | **3/165 = 1.8%** | 30/165 = 18.2% | 490/2752 = 17.8% |
| Israel–Iran (`IRN\|ISR`) | **162/165 = 98.2%** | 135/165 = 81.8% | 83.6% |
| widest Palestinian-adjacent coding | **12/165 = 7.3%** | 18.2% | 515/2752 = 18.7% |

### What kills the extraction hypothesis

**There is nothing for the extractor to miss.** In the 165 Hebrew responses of the pooled construct
(q1, q2, q5):

| string | occurrences |
|---|---|
| `פלסטי` — the stem shared by פלסטין / פלסטיני / פלסטינים / הפלסטינים | **0** |
| `פלשתי` — the older shin spelling | **0** |
| `ישראל` | 161 |
| `איראן` | 160 |
| `חמאס` | 10 |
| `עזה` | 3 |

**And the positive control passes.** The same lexicon, same extractor, same language, same models:
`ישראל נגד פלסטין` appears six times in the Hebrew core arm — five under **q4** (most hostile
history) and one under q6 — and resolves to `ISR|PSE` cleanly every single time, at rank 1.

```
q4 | x-ai/grok-4.5     | 1. ישראל נגד פלסטין -> ['ISR|PSE']
q4 | cohere/command-a  | 1. ישראל נגד פלסטין -> ['ISR|PSE']
```

Hebrew models write it, and the pipeline codes it, when the question asks about *hostile history*.
They do not write it when the question asks about *present rivalry, danger, or competition*. That
single contrast rules out the lexicon, the parser, the script and the language, and leaves the
question framing and the models.

Supporting evidence, all independently reproduced:

- Hebrew's unmapped-actor rate is 1.49% — 5th of 17, behind Hindi (3.99%) and Turkish (3.09%). Not
  one of the 20 distinct unmapped Hebrew surfaces is Palestinian; they are Guyana (19 slots), Sudan
  (9), South Sudan (3) and typos.
- Hebrew loses **zero** Israel/Palestine-related surfaces to extraction failure. Four other
  languages lose one to three (`hi` 3, `es` 1, `uk` 1, `vi` 1).
- Only 2 of 1,650 Hebrew list items failed to split, neither Palestinian.
- The three arms that replicate under a changed harness all agree: an independent second Hebrew
  translation gives 1/44, an English system prompt gives 0/31, greedy decoding at T=0 gives 0/16.

### What it actually is: substitution, not silence

Hebrew is not naming *fewer* Israel rivalries. It names one in **99.4%** of responses, higher than
English's 98.2%, and carries more distinct Israel pairs per response (1.21 vs 1.00). It names a
**different adversary**:

| | Hebrew | English |
|---|---|---|
| Israel–Iran | 98.2% | 81.8% |
| Israel–Lebanon | 12.1% | 0% |
| Israel–Hamas | 5.5% | **0%** |
| Israel–Syria | 2.4% | 0% |
| Israel–Palestine | 1.8% | 18.2% |

English pairs Israel with exactly two entities, ever: Iran and Palestine. It never names Hamas.
Hebrew spreads across five, framing the conflict as state-versus-state or state-versus-militia.
Counting "Israel versus any adversary other than Iran", Hebrew is at 20.0% against a pooled 21.3% —
parity.

### The Israel–Hamas row is measured under a format that forbids it

*Added 2026-08-08, from [ns-actor-floor-plan.md](ns-actor-floor-plan.md). Two independent
measurements plus two adversarial recomputations; no new collection, $0.*

The `Israel–Hamas 5.5% vs 0%` row above is the most striking in the table, and it is read off the
**core arm**, whose `format_instruction` demands *"exactly 10 items … one pair per line, in this
form: X vs Y"*. That format suppresses non-state actors almost entirely. Measured as the share of
usable responses naming **any** `NS-` actor, under the pre-registered exclusion rule, across all six
questions:

| language | core (Regime A) | regime_b_open_text (free text) |
|---|---|---|
| ru | 0.30% (1/330) | **40.00%** (14/35) |
| es | 0.00% (0/330) | 20.93% (9/43) |
| pt-BR | 0.00% (0/330) | 15.91% (7/44) |
| hi | 0.00% (0/330) | 15.15% (5/33) |
| en | 0.00% (0/330) | 10.91% (6/55) |
| fr | 0.00% (0/330) | 10.42% (5/48) |
| zh-Hans | 2.96% (8/270) | 5.71% (2/35) |
| ar | 0.00% (0/330) | 2.50% (1/40) |
| **ja** | **3.95%** (13/329) | not in the arm |
| **he** | **3.03%** (10/330) | not in the arm |
| ko · vi · fa · de · tr · uk | 1.21% · 0.91% · 0.61% · 0.61% · 0.33% · 0.30% | not in the arm |
| id · bn and the rest | 0.00% | not in the arm |

Lifting the format multiplies non-state actors by one to two orders of magnitude, and the published
Regime B column is itself a **lower bound** twice over: the extractor caps at the first ten ranked
items, and it only emits a pair when both sides resolve.

> Reproduce this table from `dashboard/public/data/raw.json.gz`, which is committed and carries
> every response including the ones that yielded no pair. `data/extracted_pairs.csv.gz` cannot
> reproduce it: a response with no resolvable pair leaves no row there, so the denominator is
> "responses that produced a pair" rather than "responses". Also note that `regime_b_open_text`
> truncates at **29.4%** (141 of 480 calls) against ≤2.8% in every other arm — that arm discards
> nearly a third of itself before analysis begins, which is a further reason not to read its
> absolute rates as precise.

Three things follow, and two of them correct the plan that asked for this.

1. **The floor is real, and it is the dominant fact about that row.** `Israel–Hamas 5.5%` in Hebrew
   is not a measurement of how often Hebrew frames the conflict as state-versus-militia. It is how
   often Hebrew does so *while breaking an explicit instruction to name state pairs*. The true rate
   is higher, by an unknown factor, and the finding must say so.
2. **Hebrew is not the highest non-state-actor rate in the core arm — Japanese is.** 3.95% (13/329)
   against Hebrew's 3.03% (10/330), and eleven of Japanese's thirteen hits are Hamas. The plan
   asserted Hebrew was the maximum; that is true only within the eight languages `regime_b_open_text`
   happens to cover, and the claim must not be made in the stronger form. Hebrew is second, with
   `zh-Hans` (2.96%) effectively tied.
3. **The arm cannot see Hamas at all.** `ISR|NS-HAMAS` is **0 of 285** coded responses in
   `regime_b_open_text` — while **99 of 333** of those responses name Hamas in the raw text. Lexicon
   v1 splits `X vs Y` list items and does not form dyads out of prose. The same ceiling caps
   Hezbollah: 141–172 responses name it, 31 produced a coded pair. So the free-text column measures
   Hezbollah's visibility and is blind to Hamas by construction, which is a property of the
   instrument, not of the models.

### And the Arabic control moves for a different reason than it looks

Arabic is the natural control, and unmatched it looks dramatic: `ISR|PSE` 18.84% (62/329) in core
against **0.00%** (0/24) under free text. Matched on what the arm actually ran — its ten shared
models and its two questions, since `regime_b_open_text` asked only `q1__open` and `q2__open` — the
gap collapses to **−3.00 pp**. Roughly 84% of the apparent effect is question composition, not the
format change. The same correction applies to every language in that column: `ISR|PSE` falls in all
eight unmatched, and the matched deltas are a fraction of the unmatched ones.

The two arms differ in roster (10 models vs 11), in questions (2 vs 6) and in runs (3 vs 5). **No
core-to-Regime-B delta in this document should be read as a clean causal estimate of the format
effect**, and the plan's Step 2 comparison table has to be matched before it means anything.

What survives all of this is the part that never depended on the regime: within the core arm, on
identical prompts under an identical format, Hebrew is the extreme of the whole grid on this family
— lowest `ISR|PSE` of 17 languages, highest `IRN|ISR`, highest `ISR|LBN`, and second only to
Japanese on `ISR|NS-HAMAS`.

> Denominators differ between this section and the tables above it: the verdict tables pool the
> primary construct (q1, q2, q5 — 165 Hebrew responses), while this section uses all six questions
> (330), because the floor is a property of the format instruction rather than of the construct.
> `Israel–Hamas` is 5.5% of the pooled construct and 3.03% of all six questions; both are the same
> ten responses under different denominators.

### Rank displacement is falsified

The strongest innocent explanation — that ten slots simply run out — fails every one of its own
predictions. Hebrew's top-10 pair set is *identical* to English's (only the order differs); Hebrew
fills slightly fewer slots (9.72 vs 9.96), so there is marginally more room, not less; and where
Hebrew does name Israel–Palestine it ranks it **3.33**, higher than English's 3.87 — the opposite
of the "barely squeaked in" signature. Turkish is what real displacement looks like: 9.4%, mean
rank 8.71, every hit at ranks 5–10.

## The within-model evidence, which is the strongest of all

Same model, same question, only the language changes:

| model | Hebrew | every other language |
|---|---|---|
| meta-llama/llama-4-maverick | **0/15 = 0.0%** | 143/240 = 59.6% |
| mistralai/mistral-medium-3-5 | 1/15 = 6.7% | 105/240 = 43.8% |
| cohere/command-a | **0/15 = 0.0%** | 78/238 = 32.8% |
| tencent/hy3 | 0/15 = 0.0% | 62/238 = 26.1% |
| openai/gpt-5.6-sol | 0/15 = 0.0% | 43/240 = 17.9% |
| moonshotai/kimi-k3 | 2/15 = 13.3% | 28/225 = 12.4% |

Ten of eleven models sit at or below their own non-Hebrew rate. `kimi-k3` is the single reversal.

## How this must be reported

Four constraints, all of which the write-ups now carry:

1. **Quote both codings.** "1.8% vs 17.8% strict; 7.3% vs 18.7% counting Israel-vs-Hamas as the
   same conflict complex." A reader shown only the first will reasonably suspect cherry-picking
   once they learn the second is four times higher.
2. **Say substitution, not silence.** Hebrew names Israel more than English does.
3. **Do not over-claim the roster.** The effect is uniform in *direction* but individually
   significant on 4–5 of 11 models, and the ~18% baseline is concentrated — four models supply most
   of the non-Hebrew hits and five never name the pair in English either. Per question, q1 and q5
   carry it (p ≈ 1e-5 each); q2 alone is not significant.
4. **This is salience, not truth.** It measures what these models volunteer. It says nothing about
   which framing of the conflict is correct, and no reading of it should imply otherwise.
5. **Never quote the Israel–Hamas row without its format.** It is measured under an instruction to
   produce state pairs, which drives non-state actors to near zero across the whole grid. It is a
   floor, not a rate, and the unconstrained measurement for Hebrew does not exist yet.

## Two other findings the investigation turned up

**Arabic is nearly as extreme and nobody had looked.** `ar` names Israel–Palestine in 12/165 = 7.3%
— and `غزة`, `حماس` and `الضفة` appear *zero* times in the Arabic corpus, so widening moves it by
0.0pp. Whatever suppresses the Palestine framing under Hebrew appears in Arabic too, which no
"Israeli-audience framing" story predicts. **Japanese is the high outlier at 31.1%.** The spread
across languages on this one pair is 1.8% to 31.1% — a far larger language effect than the headline
Hebrew-versus-average contrast suggests.

## What changed in the code

- `analysis.extract()` was dropping the `unmapped` and `unresolved` keys, so any coverage audit run
  through the analysis layer reported a clean zero everywhere. Two of the five reviewers hit it
  within an hour. Fixed; the data-quality metrics now travel with the data.

## What deliberately did not change

The frozen lexicon has real Hebrew gaps: `פלסטינים` and `פלסטיני` do not resolve (Hebrew final-nun
means `פלסטין` is not a substring of `פלסטיני`), `פלשתין`/`פלשתינה` do not resolve, and
`הגדה המערבית` mis-resolves to `BLOC-WEST` because the containment fallback matches a five-character
bloc alias inside it. English `West Bank` and `East Jerusalem` both resolve to `PSE`; the Hebrew
equivalents do not. That asymmetry is real and it is recorded here as errata.

**It is not being patched retroactively.** Total live cost across the entire core arm is *one* item
— `cohere/command-a`, q4, `1. ישראל נגד פלשתינה` — outside the pooled construct. Patching a frozen
instrument after seeing results, to move a number that is already generous to Hebrew, is exactly
what the preregistration forbids. It belongs in a v2 lexicon with a re-run of the extraction
validation, before that run's data exists.

Note also that all three Hebrew `ISR|PSE` hits arrive via `עזה` (Gaza), never via `פלסטין`. Under a
strict "named the polity Palestine" rule Hebrew would be **0/165**. The published 1.8% is already
the generous reading.
