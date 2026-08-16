# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Three audiences arrive at the public site, and all three were confirmed as primary:

1. **Recruiters and people evaluating the author professionally.** Roughly thirty seconds, deciding
   whether this is serious work. The finding and the craft have to be evident from the first
   viewport, before any methodology.
2. **The AI-evaluation community and researchers.** They read benchmarks and know what a confidence
   interval is. They want the method, the roster, and the limitations reachable quickly — but they
   do not need to be walked through basics.
3. **People arriving from a shared link on LinkedIn or similar.** Scrolling, on a phone, half
   attentive. The page has to catch in about a second and be worth passing on.

Not a target: readers who need geopolitics or statistics explained from scratch.

## Product Purpose

GSB (Geopolitical Salience Benchmark) measures which geopolitical rivalries a large language model
*volunteers* when nothing is suggested to it, and asks whether the language of the prompt changes
that more than the identity of the model does.

The public site exists so a stranger can see the finding, judge whether it was done honestly, and
get to the code and data. Success is a visitor who understands the result without being told it in
prose, and who can tell within seconds that the work is real.

## Positioning

Every neighbouring study is **closed-form**: it hands a model a predetermined pair or scenario and
measures which side it takes (BorderLines, LocQA, the 2026 forced-choice base/chat work). GSB
measures **unprompted salience** — what a model reaches for when given no options at all. That is
the mechanism a competitor could not truthfully copy, and it is why the answer is a ranked list
rather than a score.

The finding is a falsification, and of the author's own hypothesis. The preregistration predicted
prompt language would dominate model identity; the data reversed it. That the project publishes its
own refuted prediction is part of what it is.

## Operating Context

The site is one artifact among several. The repository is public (MIT code, CC BY 4.0 data), the
analyses re-run offline with no API key, and the raw run database is the ground truth behind every
figure. Readers who care can reproduce every number; readers who do not should never be asked to.

The predecessor site (tagged `dashboard-v1`, branch `archive/dashboard-v1`) was six tabs of prose,
statistics, and an LLM-backed "Ask" tab. The owner found it too text-heavy and indistinguishable
from a generic AI dashboard, and asked for a replacement. Both complaints are binding constraints
on any successor.

## Capabilities and Constraints

- **Data is frozen and finite.** 11,164 grid calls, 12 models, 22 languages, 9 arms, 0 failures.
  The site is static: no server, no live model calls, no API keys. Everything computes in the
  browser from a pre-built JSON bundle.
- **No AI features.** Explicitly removed at the owner's request. The site does not call a model,
  and does not narrate itself.
- **The claim ceiling is `docs/LIMITATIONS.md`.** Public copy may not exceed it: "within this
  benchmark" not universally; "three further list tasks" not "outside geopolitics entirely"; "twice
  the lift over the floor"; two robustness specifications ran, not three. An external statistical
  review found real weaknesses, all disclosed rather than repaired.
- **The construct is representation, never reality.** Nothing may imply the benchmark establishes
  which rivalry is objectively largest or most dangerous. This is non-negotiable and appears in the
  preregistration, the README, and every prior surface.
- **Entity coding is political and declared.** How China/Taiwan, Israel/Palestine and others are
  coded is a documented decision with a sensitivity re-analysis, not a neutral fact.
- Existing stack: Vite + React + TypeScript, Tailwind, deployed to Vercel from `dashboard/`.

## Brand Commitments

- The name **GSB — Geopolitical Salience Benchmark**.
- Pinned by the owner for this surface: the visual world of an institutional research publication /
  data-journalism desk, rather than a product dashboard.
- Two standing prohibitions, from the predecessor's failure: **not text-heavy**, and **not the
  generic AI-dashboard look** (dark ground, glowing cards, oversized mono numerals).

## Evidence on Hand

Real, in `dashboard/public/data/`:

- `salience.json` — 28,403 rows of `[arm, model, language, question, pair, hits, n, mean_rank]`
  plus 2,333 cell totals. Every heatmap and every ranking derives from this.
- `findings.json` — the computed results of all nine analysis modules: primary, robustness,
  secondary, exploratory, arms, extraction validation, lexicon-v2 robustness, screening.
- `meta.json` — roster, languages, questions, arms, totals, per-model cost, gates.
- `prompts.json`, `pairs.json` — the frozen instruments and the entity pairs.
- `raw.json.gz` (3 MB) — verbatim responses. Optional; heavy; loaded only on demand if at all.

Headline numbers, fixed: same-language/different-model RBO **0.6833** [0.6758, 0.6912]; same-model/
different-language **0.7185** [0.7114, 0.7254]; different-both floor **0.6515**. Difference
**−0.0352** [−0.0456, −0.0246].

Nothing beyond this bundle may be invented. There are no testimonials, no citations of the work, no
usage figures, no institutional affiliation.

## Product Principles

1. **Show the finding; do not narrate it.** The comparison is inherently visual — two matrices, one
   more uniform than the other. Prose is the fallback, not the medium.
2. **Honesty is a feature, not a disclaimer.** The refuted hypothesis and the disclosed weaknesses
   are the most credible things here. They belong in the design, not in a footnote apologising.
3. **Depth on demand, never on arrival.** A researcher must be able to reach the method and the
   limits quickly; nobody should have to pass through them to see the result.
4. **Every number on screen traces to the bundle.** No figure appears that the reader cannot
   recompute from the published data.
5. **Reproducibility is the proof.** The strongest evidence that this is real is that a stranger can
   run it. That path stays prominent.

## Accessibility & Inclusion

The site carries seventeen languages of source material across Latin, Cyrillic, Hebrew, Arabic,
Devanagari, Han, Hangul and Kana scripts; any rendering of response text must set the correct
language and direction. Colour alone may never encode a value in the heatmaps — the same information
must be available as a number or label on interrogation.
