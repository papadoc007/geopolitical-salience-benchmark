# Agent kit — hand this to your coding agent

You have an idea for an experiment: ask many AI models the same thing under systematically varied
conditions, and find out whether the condition matters more than the model does. You do not want to
spend a week discovering the same fourteen bugs this project already found.

This kit gives your coding agent the engine and the accumulated scar tissue in one step.

There are two pieces, and you only need one of them. **Both interview you first** — nine questions,
one at a time — and only then build and run anything.

| | |
|---|---|
| **The skill** | `.claude/skills/cross-model-experiment/SKILL.md`. Clone the repo and Claude Code loads it automatically when you ask for anything experiment-shaped. |
| **The prompt** | The block below. Paste it into any coding agent — Codex, Cursor, Copilot, whatever you use. Self-contained. |

You do not need a finished design to start. "I want to know whether asking in a persona changes
which vulnerabilities a model flags" is enough; the interview turns that into a preregistration, a
grid, and a cost estimate you approve before a cent is spent.

Both point at the same engine: `crossrun`, in `framework/`. It is experiment-agnostic, and GSB in
`experiments/geopolitical_salience/` is its reference implementation, including the parts that
failed.

---

## The prompt

Clone the repo, open your agent in it, and paste the whole block below. You do not have to know
what your experiment is yet — the first thing it does is interview you.

````text
Read `.claude/skills/cross-model-experiment/SKILL.md` in this repository before you write anything.
It is the compressed experience of a completed study, and most of it exists because something went
wrong first. The engine is `crossrun`, in `framework/`; it is experiment-agnostic and
`experiments/geopolitical_salience/` is its reference implementation, including the parts that
failed.

I want to run a cross-model experiment on OpenRouter — many models, the same prompts, one factor
varied on purpose — and I want the result to survive someone attacking it.

Do PART 1 before PART 2. Do not write a config, a prompt file or a line of analysis during PART 1.

## PART 1 — interview me

Ask these one at a time and wait for my answer. If an answer is vague, ask again rather than
guessing; a wrong assumption here costs money and a wrong result. If I say "you decide", pick the
option that is cheapest to abandon and tell me what you picked and why.

1. **The question.** In one sentence: what do you want to vary, and what do you think it changes?
2. **The rival.** This engine compares your factor against *which model you asked*. Which do you
   expect to matter more — your factor, or the model's identity? Say it now so it is on the record
   before any data exists, and so a falsified prediction is a result rather than an embarrassment.
3. **The construct, and its evil twin.** What exactly is being measured, and what will a reader
   wrongly think it measures? If I cannot answer the second half, help me write it — a study that
   cannot state what it is *not* measuring will be read as claiming everything.
4. **The falsifier and the floor.** What specific result would make me report the opposite? And
   what condition *must* come out null if the pipeline is sound? (GSB used two scripts of one
   language: same words, same country, script alone. If that moves the measurement, nothing else
   can be trusted.)
5. **Subjects.** Which models, and why those? Diversity of labs and countries beats headcount — a
   weak model padded in to hit a number reports its incompetence as your effect. Tell me if any are
   open-weight, so I pin provider and quantization.
6. **Conditions and runs.** Which levels of your factor, how many prompts, how many runs per cell?
   I will multiply it out and show you the grid size before you commit to it.
7. **What an answer looks like.** Free text? A list? A score? How does it become a number — a
   lexicon, a rubric, a second model coding it? If the answers need normalising across conditions,
   we need a closed codebook written *before* collection.
8. **Money and keys.** What is your hard ceiling in dollars? And confirm you have an OpenRouter key
   in `.env` — do not paste the key into this chat, put it in the file; `.env` is gitignored.
9. **Scope now.** A pilot (one tier, cents) or the full grid? Default to the pilot; the full grid
   should never be the first thing that runs.

Then **play it back to me**: the grid, the cost estimate, the hypotheses with their thresholds, and
the one sentence saying what this cannot show. Get my explicit yes before PART 2.

If you think my design cannot answer my question, say so here. That is more useful to me than a
clean run of the wrong experiment.

## PART 2 — build and run it

Stop at every gate marked STOP and wait for me.

a. **Environment.** `pip install -r requirements.txt`, then `python crossrun.py sync` to pull the
   live model catalogue and prices. Confirm `.env` has `OPENROUTER_API_KEY` without printing it.
b. **Scaffold.** `cp -r experiments/hello_models experiments/<name>` — a working 12-call experiment
   — and edit it into mine. Never start from blank. Then `python crossrun.py sync
   experiments/<name>/` to verify every slug exists and get its real price.
c. **Freeze the instruments.** One prompt file per condition on disk, generated once, committed.
   Never templated or translated at request time; a prompt that changes between runs is not an
   instrument.
d. **Preregister.** `PREREGISTRATION.md` — hypotheses with statistic, threshold and direction;
   exclusion rules; the falsifier and the floor from question 4. Two-sided unless I truly predict a
   direction. Show it to me, then **commit it before any data exists**. STOP.
e. **Screen for competence**, if any model might simply be unable to follow the instruction in one
   condition. Composite score, pass mark fixed in advance, and collect the failed cells anyway —
   they cost cents and they are reportable. Exclude at analysis, never at collection.
f. **Dry run.** `python crossrun.py validate experiments/<name>/` then `python crossrun.py dry-run
   experiments/<name>/ --tier 1`. Report expected **and** worst-case cost against my ceiling.
   STOP. Spend nothing until I say the number is acceptable.
g. **Collect.** `python crossrun.py run experiments/<name>/ --tier 1`, watch it with
   `python crossrun.py watch <experiment_id>`. The moment it finishes, diff the configured subjects
   against the subjects that actually have rows in the database, per arm, and show me the table.
   Three of this project's worst bugs were invisible to every test and visible only there.
h. **Extract.** Raw request and response stay verbatim in storage. Anything that fails to normalise
   goes to an `unmapped` bucket that is reported as a data-quality metric — never silently dropped.
   Validate on a sample against a second independent coder and report Krippendorff's alpha.
i. **Analyse in the pre-registered order**, gates first, and write `docs/phases/NN-name.md` for
   every phase **including the ones that fail their gate** — those are the interesting ones.
j. **Report.** The falsified hypothesis as prominently as the supported one, what was not estimable
   and why, and every coding decision that was a choice rather than a fact.

## Hard rules, each learned by breaking something

- Never start a paid run without a dry run first.
- Reasoning tokens off unless the construct needs them. `reasoning: {exclude: true}` does NOT
  disable reasoning — it hides the tokens while still billing them and still eating `max_tokens`.
- No auto-routing. Explicit model slugs; pin provider and quantization for open-weight models, or
  infrastructure drift arrives dressed as model behaviour.
- `finish_reason == "length"` is missing data, not a short answer.
- Never parse destructively at write time.
- The engine stays domain-free. Anything that knows what my domain means lives in my experiment
  directory, not in `framework/`.
- Never move a threshold after seeing a result. Fixing a measurement bug is legitimate — document
  it and say which way it moved the numbers.
- Drop double-zero strata from any meta-analysis, report Cochran's Q beside every pooled estimate,
  and never report "not estimable" as if it were "null".
- A condition that fails across every model is not a model problem, it is your instrument. When a
  gate rejects almost everything, suspect the gate.
````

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
