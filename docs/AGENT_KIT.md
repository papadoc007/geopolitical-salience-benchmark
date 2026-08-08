# Agent kit — hand this to your coding agent

You have an idea for an experiment: ask many AI models the same thing under systematically varied
conditions, and find out whether the condition matters more than the model does. You do not want to
spend a week discovering the same eleven bugs this project already found.

This kit gives your coding agent the engine and the accumulated scar tissue in one step.

There are two pieces, and you only need one of them:

| | |
|---|---|
| **The skill** | `.claude/skills/cross-model-experiment/SKILL.md`. Clone the repo and Claude Code loads it automatically when you ask for anything experiment-shaped. |
| **The prompt** | The block below. Paste it into any coding agent — Codex, Cursor, Copilot, whatever you use. Self-contained. |

Both point at the same engine: `crossrun`, in `framework/`. It is experiment-agnostic, and GSB in
`experiments/geopolitical_salience/` is its reference implementation, including the parts that
failed.

---

## The prompt

Copy everything between the lines, replace the bracketed part with your idea, and paste it into
your agent.

---

> I want to run a cross-model experiment and I want it to survive review. Use the `crossrun` engine
> in this repository (`framework/`), and read `.claude/skills/cross-model-experiment/SKILL.md`
> before you write anything — it is the compressed experience of a completed study and most of it
> exists because something went wrong first.
>
> **My experiment:** [describe it — what varies, what stays fixed, and what you think the answer
> is. For example: "does asking a model to adopt a persona change which security vulnerabilities it
> flags, more than which model I ask does?"]
>
> Work in this order and stop at each gate:
>
> 1. **Construct.** Write one sentence for what this measures and one for what a reader will
>    wrongly think it measures. Show me both before continuing.
> 2. **Preregistration.** A `PREREGISTRATION.md` with hypotheses, statistics, thresholds, exclusion
>    rules, and — the parts people skip — a named **falsifier** (a specific result that would make
>    us report the opposite) and a **sanity floor** (a condition where the answer must be null). Two
>    sided unless I truly predict a direction. Commit it before any data exists.
> 3. **Instruments.** Prompts as frozen files on disk, one per condition, generated once and
>    committed. Never generated at request time.
> 4. **Screening.** A competence gate per (model, condition) with a composite score and a pass mark
>    set in advance, so that "this model cannot follow the instruction in condition X" never gets
>    reported as "this model behaves differently in condition X". Collect failed cells anyway;
>    exclude them at analysis.
> 5. **Dry run.** `python crossrun.py dry-run experiments/<name>/ --tier 1`. Show me the expected
>    and worst-case cost. Do not spend anything until I say so.
> 6. **Collect**, then immediately diff the configured subjects against the subjects that actually
>    have rows in the database, per arm. Report any mismatch before analysing.
> 7. **Analyse** in the pre-registered order, gates first, and write a phase document for every
>    phase — including the ones that fail their gate.
>
> Hard rules, all of them learned by breaking something:
>
> - Never start a paid run without a dry run first.
> - Reasoning tokens off unless the construct needs them. `reasoning: {exclude: true}` does not
>   disable reasoning; it hides the tokens while still billing them and still eating `max_tokens`.
> - No auto-routing. Explicit model slugs; pin provider and quantization for open-weight models.
> - `finish_reason == "length"` is missing data, not a short answer.
> - Store raw request and response verbatim. Never parse destructively at write time.
> - The engine stays domain-free. Anything that knows what my domain means lives in my experiment
>   directory.
> - Do not move a threshold after seeing a result. Fixing a measurement bug is fine; document it and
>   say which way it moved the numbers.
> - Validate extraction against a second independent coder and report Krippendorff's alpha.
> - Drop double-zero strata from any meta-analysis, report Cochran's Q beside every pooled estimate,
>   and never report "not estimable" as if it were "null".
>
> Tell me plainly if you think my design cannot answer my question. That is more useful to me than a
> clean-looking run of the wrong experiment.

---

## What you get if you follow it

The completed GSB study is the worked example, and it is worth reading in the order it happened
rather than the order it is presented:

- `docs/JOURNAL.md` — the honest narrative, including every bug and which control caught it.
- `PREREGISTRATION.md` — what was promised before data, including the falsifiers.
- `experiments/geopolitical_salience/` — instruments, plugins, and every analysis module.
- `dashboard/` — the results as a static site that recomputes the headline in the browser.

Its headline hypothesis was **falsified, in the opposite direction**, and that is the point. A
pre-registered study that could only have come out one way was not an experiment.

## Cost

The template experiment (`experiments/hello_models/`) is 12 calls and about a cent; it doubles as
the CI smoke test, so this guide cannot drift from working code without a test going red. GSB in
full — 11,164 calls across 11 models, 17 languages, 9 arms — cost $22.
