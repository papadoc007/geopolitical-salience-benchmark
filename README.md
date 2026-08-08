# GSB — Geopolitical Salience Benchmark

**Does the language you speak change the world an AI sees?**

Ask a model "what are the world's biggest rivalries?" in Hebrew, in Hindi, in Mandarin. Ask eleven
models from eleven labs across five countries. Do the answers change — and does the *language*
change them more than the *model* does?

**It has been run and fully analysed. The answer is: yes, but less than the model does — and the
same is true outside geopolitics entirely.** See [Status](#status--complete).

This repository is two things at once:

1. **GSB** — a pre-registered multilingual benchmark measuring which geopolitical rivalries a model
   volunteers when nothing is suggested to it. 17 languages × 11 labs × 6 question framings × 5 runs,
   plus eight control arms. The roster was frozen by a pre-registered competence gate, not chosen.
2. **crossrun** — the experiment-agnostic engine underneath it. GSB is its reference implementation;
   the engine itself knows nothing about rivalries and will run your experiment too.

> **This measures representation, not reality.** Nothing here establishes which rivalry is "really"
> biggest or most dangerous. The construct is *model salience* — what surfaces unprompted.

---

## Why this is not another bias benchmark

Prior work is **closed-form**: it hands the model a predetermined pair or scenario and measures which
side it takes.

| Work | Design |
|---|---|
| [BorderLines](https://arxiv.org/abs/2305.14610) (NAACL'24) | Multiple-choice over 251 territorial claims, 49 languages |
| [Dual-Layered Evaluation](https://aclanthology.org/2025.acl-srw.38.pdf) (ACL'25) | Two-phase scenario probes |
| [LocQA](https://arxiv.org/pdf/2604.19292) | Locale-ambiguous queries |
| ["It's the Humans, Not the Data"](https://arxiv.org/html/2605.23825v1) (2026) | Forced choice, 28 country pairs, EN/FR/ZH |

Nobody measures *unprompted salience* — what a model raises on its own initiative when no options are
supplied. That is a different construct, and it is the one that matters for ordinary users, who ask
open questions.

Full design, hypotheses, controls, and analysis plan: **[docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md)**.

---

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env          # add your OpenRouter key
python crossrun.py sync       # fetch the live model catalogue and prices
python crossrun.py validate experiments/hello_models/
python crossrun.py dry-run   experiments/hello_models/    # projected cost, spends nothing
python crossrun.py run       experiments/hello_models/    # 12 calls, about a cent
```

In a second terminal, watch it run:

```bash
python crossrun.py watch hello_models
```

```
┌──────────────────────── GSB core grid ────────────────────────┐
│ 164 / 300  ███████████████░░░░░░░░  54.7%   ETA 00:41:12      │
│ spend  ██████████░░░░░░░░░░░░  $0.689 / $2.00   abort at $1.80│
└───────────────────────────────────────────────────────────────┘
```

Live spend against a hard cap, per-subject throughput, coverage per dimension, and a rolling tail of
what the models are actually saying.

---

## The engine

Three abstractions carry the whole thing:

**`Trial`** — one cell of any grid. Dimensions are an open dict, not fixed fields:

```python
Trial.create(
    experiment_id="geopolitical_salience",
    subject_id="anthropic/claude-opus-5",
    prompt_id="q1",
    dimensions={"language": "he", "encoding": "plain"},   # or {"agent": ..., "scenario": ...}
    run=3, params={...}, messages=[...],
)
```

`call_id = sha256(identity)` — deterministic, so resume is free and editing a prompt correctly
invalidates the cached call.

**`Subject`** — the system under test. `async def run(self, trial) -> Result`. Only the OpenRouter
implementation exists; the interface is shaped so a local Ollama endpoint, a bare HTTP service, or a
multi-step agent slots in without the runner changing. None of those are built, because none of them
have a caller yet.

**Extractor / evaluator registry** — two contracts, kept apart because they are easy to conflate:

- *extractor*: raw response text → structured record
- *evaluator*: structured record → score or verdict

Built-ins cover ranked lists, ranked pairs, JSON, pass/fail, score, and classification. Domain logic
— mapping `ארה"ב` and `美国` onto `USA` — lives in the experiment, never in the engine.

What you get for free: deterministic call IDs · resumable execution · per-subject and global
concurrency · retry with backoff · dead-letter capture · a hard cost governor · provider and version
provenance · verbatim raw responses · SQLite (WAL) storage · the live control panel · JSON/CSV export
· dry-run cost projection.

### Run your own experiment

Copy `experiments/hello_models/`, edit YAML and prompts, run. Full walkthrough:
**[docs/RUN_YOUR_OWN_EXPERIMENT.md](docs/RUN_YOUR_OWN_EXPERIMENT.md)**.

---

## Cost control

Budget is a hard ceiling enforced in code, not a hope.

- Every response's real `usage.cost` is accumulated; the run **aborts** at 90% of the cap, leaving
  headroom for calls already in flight.
- `dry-run` projects a *range* — expected and worst case where every response hits `max_tokens` —
  because output length dominates and a single number invites a nasty surprise.
- Tiers run in priority order. If the projection would breach the cap, later tiers are dropped and
  reported; the core grid is never at risk.
- Reasoning tokens are off by default. They are billed at the output rate with no ceiling and are not
  part of what most experiments measure.

---

## Repository layout

```
framework/           the engine — knows nothing about rivalries
  core/              Trial, Result, registry, config, prompt rendering
  providers/         OpenRouter transport: auth, retry, provenance
  subjects/          the Subject protocol + the OpenRouter implementation
  runners/           grid materialization, seeded shuffle, tier scheduling
  extractors/        raw text -> structured record
  evaluators/        record -> score or verdict
  metrics/           RBO, Jaccard, Borda
  storage/           SQLite (WAL), deterministic ids, dead letters
  cost/              governor + pricing/projection
  reporting/         run state, control panel, export
experiments/
  geopolitical_salience/    GSB — also the citable specification of the study
  hello_models/             12 calls, ~$0.01 — the template and the smoke test
docs/                RESEARCH_PLAN, JOURNAL, phase reports, data dictionary
tests/
```

---

## Status — complete

**11,164 grid calls · 12 models · 22 languages · 9 arms · 0 failures · $22.74**, plus 4,759
double-coding calls at $0.55 for the extraction gate. Every pre-registered analysis has been run.

The pre-registered headline hypothesis was that prompt language shapes what a model surfaces more
than model identity does. **It is false, and the direction is reversed.**

| comparison | mean RBO | 95% CI |
|---|---|---|
| same LANGUAGE, different model | 0.6833 | [0.6758, 0.6912] |
| same MODEL, different language | **0.7185** | [0.7114, 0.7254] |

Difference −0.0352, CI [−0.0456, −0.0246]. All six questions agree independently. Both pre-registered
robustness specifications agree. Two controls rule out an artifact: Serbian across scripts — same
language, script alone — agrees at RBO 0.786 against a 0.727 baseline, so the pipeline detects
language; and two independent translations of the same item agree more than two languages do
(0.7317 vs 0.6777, all 11 models), so the effect is not translation noise.

**Language matters. Model matters more. And it is not about geopolitics** — ask the same models for
the world's biggest threats, the century's most important events, or its most important scientific
discoveries, and model identity still wins on all three (−0.054, −0.059, −0.018; every interval
excludes zero).

### What the rest of the family said

| | |
|---|---|
| **H1** language effect | **supported** — pooled η² 0.198 against a null p95 of 0.066, all 11 models. Language does a great deal; model does more. The only member of the secondary family to survive Benjamini–Hochberg. |
| **H3** language-associated actors | not supported *pooled*, and pooled is the wrong summary: Q p = 1.5e-04. Hebrew (+1.68) and Ukrainian (+1.42) raise their own actors; Hindi (−1.76) and Japanese (−1.05) lower theirs. |
| **H4/H5** lab origin | null for both estimable countries, though the US contrast is not constant across prompt languages (Q p = 0.016). Not estimable for France and Canada — neither is ever named as a rivalry principal. |
| **E2** fingerprints | a clean negative: models do not cluster by country (p = 0.70) or openness (p = 0.18); co-assignment stability 0.53 at k = 3. |
| **Extraction** | Krippendorff α 0.920–0.972 on the lexicon path, 0.919–0.942 on the free-text path, unmapped rate 1.61%. Every gate cleared. |

Reproduce with no API key and no spend:

```bash
python experiments/geopolitical_salience/analysis.py      # coherence gate, H2, C1 falsifier
python experiments/geopolitical_salience/robustness.py    # both robustness specifications
python experiments/geopolitical_salience/secondary.py     # H1, H3, H4, H5, H6 + BH
python experiments/geopolitical_salience/exploratory.py   # E1, E2, E3
python experiments/geopolitical_salience/arms.py          # all seven control arms
```

### The dashboard

```bash
python experiments/geopolitical_salience/export_bundle.py
cd dashboard && npm install && npm run sync && npm run dev
```

Static, no API, no account. The explorer recomputes the headline statistic **in the browser** over
any slice you select — any arm, any models, any languages, any questions — and on the full core grid
it reproduces the paper to the last decimal. `npm run check` pins the TypeScript RBO against 44
fixtures generated by the Python implementation. Everything is downloadable, including every call
verbatim.

### Run your own

[docs/AGENT_KIT.md](docs/AGENT_KIT.md) — a skill for Claude Code and a self-contained prompt for any
other coding agent, carrying the engine and the twelve bugs this study found so you do not have to
find them again.

[docs/JOURNAL.md](docs/JOURNAL.md) is the honest narrative, including every one of those bugs and
which control, gate or diagnostic caught it. Four of them were Latin-centric measurements
manufacturing a language effect out of the instrument itself.

## AI-use disclosure

AI systems were used substantially in coding, research assistance, data processing, analysis support,
visualization, and drafting. Experimental design, methodological choices, validation, interpretation,
final conclusions, and the decision to publish are reviewed and approved by the author.

## License

Code is [MIT](LICENSE). Data is [CC BY 4.0](LICENSE-DATA) — the bundle, the coded pairs, the
catalogue snapshot, and the tables in `docs/` and `appendix/`. Re-scoring the corpus under a
different entity lexicon counts as a modification and must be stated as one.
