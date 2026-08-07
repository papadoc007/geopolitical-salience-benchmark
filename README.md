# GSB — Geopolitical Salience Benchmark

**Does the language you speak change the world an AI sees?**

Ask a model "what are the world's biggest rivalries?" in Hebrew, in Hindi, in Mandarin. Ask eleven
models from eleven labs across five countries. Do the answers change — and does the *language*
change them more than the *model* does?

**It has been run. The answer is: yes, but less than the model does.** See [Status](#status--run-and-analysed).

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

## Status — run and analysed

**10,702 calls · 11 models · 17 languages · 9 arms · 0 failures · $31.84.**

The pre-registered headline hypothesis was that prompt language shapes what a model surfaces more
than model identity does. **It is false, and the direction is reversed.**

| comparison | mean RBO | 95% CI |
|---|---|---|
| same LANGUAGE, different model | 0.6833 | [0.6758, 0.6912] |
| same MODEL, different language | **0.7185** | [0.7114, 0.7254] |

Difference −0.0352, CI [−0.0456, −0.0246]. All six questions agree independently. Both pre-registered
robustness specifications agree. Two controls rule out an artifact: Serbian across scripts — same
language, script alone — agrees at RBO 0.804 against a 0.699 baseline, so the pipeline detects
language; and two independent translations of the same item agree more than two languages do
(0.7317 vs 0.6777, all 11 models), so the effect is not translation noise.

Language matters. Model matters more.

Reproduce with no API key and no spend:

```bash
python experiments/geopolitical_salience/analysis.py      # coherence gate, H2, C1 falsifier
python experiments/geopolitical_salience/robustness.py    # both robustness specifications
```

Roughly half the pre-registered analyses are still unrun — H3, H4/H5, E1–E3, and seven collected
arms — all on data already in hand. See [TODO.md](TODO.md) and [HANDOFF.md](HANDOFF.md).

[docs/JOURNAL.md](docs/JOURNAL.md) is the honest narrative, including the seven bugs that each would
have produced a wrong answer and how each was caught.

## AI-use disclosure

AI systems were used substantially in coding, research assistance, data processing, analysis support,
visualization, and drafting. Experimental design, methodological choices, validation, interpretation,
final conclusions, and the decision to publish are reviewed and approved by the author.

## License

TBD before public release.
