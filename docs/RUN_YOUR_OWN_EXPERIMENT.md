# Run your own experiment

`crossrun` runs an experiment grid across many AI subjects with resumable execution, a hard budget
cap, and full provenance. GSB is one experiment built on it; yours can be another.

Everything below is exercised by `tests/test_hello_models.py`, so this guide cannot drift from
working code without a test going red.

---

## 1. Clone and install

```bash
git clone <this-repo> && cd geo-war
pip install -r requirements.txt
```

## 2. Add your key

```bash
cp .env.example .env
```

Put an OpenRouter key in `.env`. It is gitignored. Then pull the live model catalogue — this needs no
key and caches prices for cost projection:

```bash
python crossrun.py sync
```

## 3. Copy the template

```bash
cp -r experiments/hello_models experiments/my_study
```

You now have a complete, working 12-call experiment. Change it rather than starting from blank.

## 4. Choose your subjects

A *subject* is whatever answers a prompt — today, any model on OpenRouter.

```yaml
subjects:
  - id: anthropic/claude-opus-5
    attrs: {lab: Anthropic, country: US}     # free-form; carried into storage and export
  - id: qwen/qwen3.8-max
    attrs: {lab: Alibaba, country: CN}
  - id: deepseek/deepseek-v4-flash-0731
    pin:                                      # pin open-weight models, or the provider and
      order: [deepinfra]                      # quantization can drift between runs and that
      allow_fallbacks: false                  # variance looks exactly like model behaviour
      quantizations: [fp8]
```

Verify every slug before you spend anything:

```bash
python crossrun.py sync experiments/my_study/
```

## 5. Define prompts and dimensions

**Dimensions** are whatever you want to vary. The engine takes the cartesian product; no key name is
special-cased.

```yaml
dimensions:
  language: [en, he, ar]
  temperature_label: [cold, hot]     # or agent, scenario, environment, persona, ...

prompts:
  - id: q1
    file: prompts/{language}/q1.txt     # dimension values fill the template
    system_file: prompts/{language}/system.txt
  - id: q2
    text: "Answer in one sentence: {language}"   # inline instead of a file, if you prefer

runs: 5      # independent samples per cell
seed: 12345  # shuffles the queue reproducibly
```

Grid size = subjects × ∏(dimensions) × prompts × runs.

> Keep prompts as **files on disk, frozen before the run**. If you generate or translate a prompt at
> request time you are measuring generation variance, not whatever you meant to measure.

## 6. Set generation and budget

```yaml
generation:
  temperature: 1.0
  max_tokens: 400
  reasoning: {effort: low, exclude: true}   # off by default: uncapped and billed at output rate

budget:
  cap_usd: 5.0
  abort_at: 0.9        # stop at 90%, leaving headroom for calls already in flight

concurrency:
  per_subject: 4
  total: 24
```

## 7. Pick an extractor (and an evaluator, if you need one)

Two different contracts:

- **extractor** — raw response text → structured record
- **evaluator** — structured record → score or verdict

Built in: `raw_text`, `ranked_list`, `ranked_pairs`, `json_object`, `pass_fail`, `score`,
`classification` · `nonempty`, `min_items`, `contains`, `set_overlap`.

```yaml
output:
  extractor: ranked_list
  evaluator: min_items
```

Need something domain-specific? Write it next to `experiment.yaml` — no packaging required:

```python
# experiments/my_study/extractors.py
from framework.core.registry import extractor

@extractor("my_parser")
def my_parser(text: str, **_):
    return {"verdict": text.strip().split()[0]}
```

```yaml
plugins: [extractors.py]
output: {extractor: my_parser}
```

An unknown name fails at `validate`, before anything is spent — not mid-run.

## 8. Estimate the cost

```bash
python crossrun.py validate experiments/my_study/
python crossrun.py dry-run  experiments/my_study/
```

```
trials in scope                   1,800
to run                            1,800
expected cost                     $4.21
worst case (all hit max_tokens)   $6.02
budget cap                        $5.00
```

Two numbers, because output length dominates and is not knowable in advance. If the worst case
exceeds your cap, the governor would stop the run partway — adjust before you start, not after.

## 9. Run it

```bash
python crossrun.py run experiments/my_study/
```

Safe to interrupt. Every trial has a deterministic id, completed calls are skipped on restart, and a
resumed run starts its budget from what was already spent. Failed calls stay failed until you ask for
them explicitly:

```bash
python crossrun.py run experiments/my_study/ --retry-failed
```

## 10. Watch it

```bash
python crossrun.py watch my_study
```

Live spend against the cap, per-subject throughput and error rates, coverage for every dimension you
declared, and a rolling tail of what the models are actually saying. `status` prints the same
snapshot once, for pasting into notes.

## 11. Export and analyze

```bash
python crossrun.py export experiments/my_study/
```

- `calls.jsonl` — every call verbatim: request, response, usage, served provider, latency
- `calls.csv` — flat view with one column per dimension, ready for pandas
- `summary.json` — totals, per-subject stats, coverage, failures

Comparison metrics live in `framework.metrics.rank`: `rbo` (top-weighted, handles non-conjoint
lists), `jaccard_at_k`, `borda`.

---

## Tiers, for bigger studies

Split a grid into arms with priorities. Tiers run in ascending order, and if the budget runs short
the later ones are dropped and reported rather than the run dying halfway through something you cared
about. Put your core measurement in tier 1.

```yaml
# arms.yaml
- id: core
  tier: 1
- id: greedy_control
  tier: 5
  runs: 1
  generation: {temperature: 0.0}
  prompts: [q1, q2]
```

```bash
python crossrun.py run experiments/my_study/ --tier 1
```

## Adding a non-OpenRouter subject

Implement one method:

```python
class MySubject:
    id = "my/thing"

    async def run(self, trial) -> Result:
        ...
```

The runner, storage, budget, resume, and control panel all work unchanged — see
`tests/test_runner.py`, which drives the entire loop with a fake subject and no network.
