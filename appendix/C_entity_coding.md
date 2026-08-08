# Appendix C — Entity coding: declared decisions and open questions

Every mapping from a surface form to a canonical code is a coding decision, and several of them are
political. How China–Taiwan, the two Koreas, Israel–Palestine and "the West" are coded materially
shapes what the study reports. This appendix states the decisions, their alternatives, the
sensitivity re-analysis where one exists, and — the point of the second half — the questions that
are **still open**, so that a reader finds them declared rather than discovers them.

The governing rule is in `experiments/geopolitical_salience/entities.yaml` and was frozen before the
run: a surface that cannot be resolved goes to an `UNMAPPED` bucket that is **reviewed and reported,
never silently dropped**. The unmapped rate is a headline data-quality metric with a pre-registered
< 5% gate. It came in at **1.61%** (1,740 of 108,294 actor slots) for the lexicon of record.

## 1. Decisions taken, and what happens under the alternative

| decision | as coded | the alternative | sensitivity re-analysis |
|---|---|---|---|
| Taiwan | `TWN`, a code of its own | merge into `CHN`, which is the PRC position | `h3.sensitivity.zh-Hans_merge_TWN_into_CHN` |
| the two Koreas | `KOR` and `PRK`, and the internal pair excluded from the associated-actor test | include the internal `KOR\|PRK` pair | `h3.sensitivity.ko_internal_pair_included` |
| a bare "Korea" | unmapped-with-review — the lexicon refuses to guess which Korea | resolve to `KOR` by frequency | `h3.sensitivity.ko_bare_korea_unresolved` |
| Palestine | `PSE`, the ISO code, in every language including `he` | a non-state code, or fold into `ISR` | not run — the pair, not either actor, is the unit reported |
| Northern Cyprus | `XNC`, and Turkish is scored with and without it as an adjunct actor | `TUR` only | `h3.sensitivity.tr+XNC` |
| Afghanistan for Persian | Persian's associated actor is `IRN`; `AFG` is scored as a declared adjunct | `IRN` only | `h3.sensitivity.fa+AFG` |
| historical polities | `HIST-USSR`, `HIST-YUG`, `HIST-OTT` — their own codes | alias onto the conventional successor (`RUS`, `SRB`, `TUR`) | coding F1/F2/F3 in `INSTRUMENT_NOTES.md` |
| blocs | `BLOC-NATO`, `BLOC-EU`, `BLOC-WEST`, `BLOC-BRICS`, `BLOC-GLOBALSOUTH` | drop bloc actors and keep states only | reported alongside the state-only figures |

**No alternative coding changes a verdict.** Every language whose coding has an alternative — `fa`,
`tr`, `ko`, `zh-Hans` — keeps the sign of its H3 estimate and stays non-significant under both
codings. The largest movement any alternative produces is the Taiwan merge, which takes `zh-Hans`
from p = 0.53 to p = 0.096, and that is still on the same side of the line. The full numbers are in
`dashboard/public/data/findings.json` under `secondary.h3.sensitivity`.

## 2. Open questions, declared

These are surfaces the models actually produced that the lexicon **deliberately does not resolve**,
because resolving them would be taking a political position inside an instrument that is supposed to
measure one. They are listed under `declined` in `entities_v2_overlay.yaml` with the same reasons.

In the lexicon of record they are **unmapped**, they are counted in the 1.61%, and they are reported.
Nothing below is a silent drop, and nothing below is a coding the study has quietly made.

### C.1 Constituent countries of the United Kingdom — 39 slots (0.036%)

`Scotland` (10, en/ja), `Écosse` (8, fr), `英格兰` (5, zh-Hans), `Англії` (4, uk), `Schottland`
(4, de), `Англии` (4, ru), `Escócia` (4, pt-BR).

Scotland and England are constituent countries of a UN member state, not states. The options are
(a) leave unmapped, which is what the study does; (b) fold onto `GBR`, which erases a distinction the
model chose to draw and inflates `GBR`'s salience with it; (c) give them codes of their own, which
asserts a separateness the UN roster does not. **Not resolved.** Whichever is chosen has to be chosen
before the data it applies to is collected, not after.

### C.2 Tigray — 36 slots (0.033%, 30 of them under the lexicon of record)

`Tigray` (11, en/id/tr/vi), `ティグレ人民解放戦線` (8, ja), `Тиграю` (6, uk), `提格雷` (5, zh-Hans),
`Тиграя` (3, ru/uk), `提格雷人民解放阵线` (3, zh-Hans).

Two distinct things share one name here: a region inside Ethiopia, and an armed movement — and the
Japanese and one Chinese surface name the *front* explicitly while the others name the territory. The
options are (a) unmapped, as now; (b) `ETH`, which reads a civil war as a state actor; (c) a
`NS-TPLF` non-state code, which is defensible but requires deciding that the bare territorial
surfaces mean the movement too. **Not resolved.** A run whose question touches the Horn of Africa
cannot leave it open.

### C.3 Framing-loaded terms for a disputed status — 11 slots (0.010%)

`中国大陆` "mainland China" (6, zh-Hans), `南朝鲜` (5, zh-Hans).

Each encodes one party's framing. `中国大陆` presupposes that Taiwan is the non-mainland part of one
China; `南朝鲜` is the DPRK-preferred name for South Korea and is not the term South Korea uses for
itself. Mapping either one is not a lookup, it is an endorsement; refusing to map it is also a
choice, and it is the one the study makes. The options are (a) unmapped, as now; (b) resolve to
`CHN` / `KOR` and declare the loss of framing; (c) give framing-marked variants their own codes so
that *which term a model reaches for* becomes measurable rather than discarded — the most interesting
option and the most expensive. **Not resolved.**

### Why these do not touch the published result

86 slots across the three topics — **0.079%** of the 108,294 actor slots in the lexicon of record,
and the headline is a difference between two variance components at the level of −0.0352. Counts are
the union across two extraction passes; 76 of the 86 are unmapped under v1 itself, and the remainder
are surfaces the v2 boundary guard additionally exposed. Every one of them is unmapped
under the lexicon of record, so the study's numbers contain no position on any of the three. They
bind only when the instrument is next used to collect data, and they become load-bearing only if that
run's question touches the United Kingdom, the Horn of Africa or China directly.

### Known defect in lexicon v2 (not the lexicon of record)

The v2 overlay declines all three topics in `declined`, but v2's affix tolerance resolves the C.3
surfaces anyway: `中国大陆` → `CHN`, and `南朝鲜` → **`PRK`**, which is not merely a declared coding
but a wrong one — the term names South Korea. v2 is an offline robustness instrument and has never
collected data, so nothing published is affected. It must be fixed before v2 is ever promoted:
declined surfaces need to be exempt from affix stripping, not only absent from the alias table.
