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

## The method

Five independent investigations over the same data, each with a different lens, followed by three
adversarial reviewers per investigation instructed to **refute** it — re-running the computation
their own way, attacking the coding, and attacking the generalisation. Twenty-one agents, 460 tool
calls.

**All fifteen refutation attempts failed.** Every central number reproduced to the digit across
independent pipelines: some through `analysis.load_core()`, some straight off raw SQL with their
own exclusion pass and their own denominators.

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
