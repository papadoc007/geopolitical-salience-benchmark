---
name: cross-model-experiment
description: Design and run a rigorous experiment that asks many AI models the same questions across many conditions — a benchmark, an audit, a bias or capability study, a red-team sweep. Use when the user wants to compare models systematically, measure how a factor (language, framing, persona, temperature, jailbreak) changes model output, build a benchmark, or replicate a study like GSB. Covers preregistration, competence screening, budget-capped execution with crossrun, extraction, and the statistics that survive review.
---

# Running a cross-model experiment that survives review

You are helping design and run an experiment where **many AI models** answer **the same prompts**
under **systematically varied conditions**, and the question is whether the condition changes the
output more than the model does.

This skill is the compressed experience of one such study: 11,164 calls, 11 models, 17 languages,
9 arms, $22, and fourteen bugs each of which would have produced a confidently wrong answer. Most of
what follows exists because something went wrong first.

The engine is `crossrun` (in `framework/`). It is experiment-agnostic. Everything that knows what
your domain means lives in your experiment directory, never in the engine.

## Interview before you build

The user rarely arrives with a finished design, and a wrong assumption here costs real money and
produces a confident wrong answer. **Ask these nine, one at a time, and write nothing until they are
answered.** If an answer is vague, ask again rather than guessing. If the user says "you decide",
choose the option that is cheapest to abandon and say what you chose and why.

1. **The question** — in one sentence, what varies and what do you think it changes?
2. **The rival** — this engine compares that factor against *which model was asked*. Which do you
   expect to win? On the record now, before data, so a falsified prediction is a result.
3. **The construct and its evil twin** — what is measured, and what will a reader wrongly think is
   measured? If they cannot write the second sentence, write it with them.
4. **The falsifier and the floor** — what specific result would flip the conclusion, and what
   condition must come out null if the pipeline is sound?
5. **Subjects** — which models and why those? Diversity of labs and countries beats headcount. Note
   any open-weight ones, which need provider and quantization pinned.
6. **Conditions and runs** — levels, prompts, runs per cell. Multiply it out and show the grid size
   before they commit to it.
7. **What an answer looks like** — free text, a list, a score? How does it become a number? If
   answers need normalising across conditions, the closed codebook is written *before* collection.
8. **Money and keys** — the hard ceiling in dollars, and `OPENROUTER_API_KEY` in `.env`. Never ask
   for the key in chat.
9. **Scope now** — pilot tier or full grid? Default to the pilot.

Then play the design back: grid, cost estimate, hypotheses with thresholds, and the sentence saying
what it cannot show. Get an explicit yes before scaffolding anything. If the design cannot answer
the question, say so at this point — it is more useful than a clean run of the wrong experiment.

## The shape of the work

Do these in order. Skipping straight to collection is the single most expensive mistake available.

1. **Name the construct, and name what it is not.** Write one sentence for what you measure and one
   for what a reader will wrongly think you measured. If you cannot write the second sentence, you
   do not yet understand your own design.
2. **Preregister.** Hypotheses, thresholds, exclusion rules, and *what result would make you
   abandon the claim*. Commit it before any data exists. Anything decided after seeing data is
   labelled exploratory, without exception.
3. **Freeze the instruments.** Prompts are files on disk, one per condition, generated once and
   committed. Never translate, template, or generate a prompt at request time.
4. **Screen for competence.** Then, and only then, collect.
5. **Extract without destroying.** Raw request and response go to storage verbatim.
6. **Analyse in the pre-registered order**, gates first.
7. **Write the phase document even when the phase fails its gate.** Those are the interesting ones.

## Preregistration: the parts people forget

A hypothesis without a threshold is not pre-registered. Each one needs the statistic, the
threshold, and the direction.

Two things almost everyone omits, and both are what a reviewer attacks:

- **A falsifier.** Not "we will check robustness" — a specific, named result that would make you
  report the opposite. GSB's was: if two independent translations of the same item disagree as much
  as two different languages do, the language effect is translation noise and the paper says so.
  Build the arm that can produce that result, and run it.
- **A sanity floor.** A condition where the answer must be null. GSB used the same language in two
  scripts: same words, same country, script alone. If that moves the measurement as much as a real
  condition change does, the pipeline is broken and no other number can be trusted.

Make hypotheses **two-sided** unless you truly predict a direction. "Models amplify their own
country's conflicts" is a worse hypothesis than "models treat their own country differently";
suppression is at least as likely as amplification and a one-sided test cannot see it.

## Screening: separate competence from the thing you are measuring

**A model that cannot follow your instruction in condition X will look biased in condition X.**
This is the confound that ruins cross-condition studies, and it is invisible unless you test for it
separately.

Score each (model, condition) cell on a composite of independent probes — did it answer in the
right form, did it follow a negation, does it know things it should know — and set the pass mark
before you look. Use a composite rather than all-or-nothing: five independent pass/fail probes at
n=1 will fail competent models on unlucky samples, which is a statistical artifact you then have to
explain.

Decide in advance what a partial failure does. GSB's rule: a model needs 16 of 18 conditions to
enter the main grid; one or two failures drop those cells only; three or more sends the model to a
separate tier that is never pooled.

**Collect the failed cells anyway.** They cost cents and "what did this model actually do in
Chinese" is reportable. Exclude at analysis, not at collection.

## Execution

```bash
python crossrun.py sync                                   # refresh catalogue + prices
python crossrun.py validate experiments/<name>/
python crossrun.py dry-run  experiments/<name>/ --tier 1  # spends nothing
python crossrun.py run      experiments/<name>/ --tier 1
python crossrun.py watch    <experiment_id>               # live panel
```

Non-negotiables, each learned the hard way:

- **Dry-run before every paid run.** It reports expected *and* worst-case cost, because output
  length dominates and is unknown in advance.
- **Reasoning tokens off unless the construct needs them.** `reasoning: {exclude: true}` does NOT
  disable reasoning — it hides the tokens while still billing them and still consuming your
  `max_tokens`. First GSB smoke test: 2 of 12 responses parseable, four empty strings. Where a
  model cannot disable it, record `reasoning_forced` as a covariate and say plainly that those
  models are not on the same inference budget.
- **No auto-routing.** Name an explicit model slug. Pin provider and quantization for open-weight
  models, or infrastructure drift arrives dressed as model behaviour.
- **Set `max_tokens` as a ceiling, not a budget.** It is not a charge. Too tight and you get
  truncation, which is missing data wearing the costume of a short answer.
- **Treat `finish_reason == "length"` as missing data**, never as a short answer.
- **Failed calls stay failed until you explicitly retry.** Silent auto-retry across resumes hides
  systematic failures.

## Read the run panel

Three of the worst GSB bugs type-checked, validated, dry-ran and executed perfectly. No test would
have caught them. They were visible only as *odd per-model or per-condition call counts* in the
live panel.

- Control arms sliced `roster[:8]` — the first eight lines of a file grouped by country — so every
  control ran on US and Chinese models only. The falsifier the whole claim rested on had been
  computed without a single European model.
- The arm config was regenerated after a fix but only some tiers were re-run, so three arms carried
  data from the old configuration while the file claimed otherwise.
- A case-study subject was filtered out of the subject list by the competence gate while the arm
  still named it, so the arm ran without the one model it existed to measure — and produced a
  plausible-looking result anyway.

**After every run, diff what the config says against what the database holds.** Configured subjects
versus subjects with rows. It is five lines of code and it catches an entire bug class.

## Extraction

Free text becomes structured data. Two rules:

- **Nothing is silently dropped.** Anything that fails to normalise goes to an `unmapped` list and
  is reported as a data-quality metric. Discarding it understates whatever your lexicon happens not
  to cover, which biases the result toward the things you thought of.
- **Validate with a second, independent coder** on a sample, and report Krippendorff's alpha. If
  your extractor has a deterministic path and an LLM path, gate and report them separately. Where
  free text needs normalising across conditions, build a **closed codebook first** and have coders
  assign to it — alpha over free-form labels measures wording, not agreement.

## Statistics: the traps that produce confident wrong answers

- **Fit per unit, not pooled**, when the effect you are testing is by nature an interaction.
  Pooling with the unit as a main effect constrains your factor to shift every unit equally, which
  turns your coefficient into a verbosity term and averages away the thing you are measuring.
- **Drop double-zero strata from any meta-analysis.** A Haldane-Anscombe correction on a 2x2 with
  no events in either arm converts the *arm-size ratio* into an apparent effect — and it is
  identical in every stratum, so pooling seventeen copies gives a tight interval around a number
  that came entirely from the correction. It handed GSB a p of 3e-05 for a country no model ever
  named.
- **A pooled null with significant heterogeneity is not "no effect."** It is effects that disagree
  in sign. Report Cochran's Q beside every pooled estimate, and when Q is significant, the
  per-stratum table *is* the result.
- **Check your window for saturation.** GSB's registered statistic was "does a top-3 item involve
  actor A". On the data it was at a hard floor of zero for five conditions and at a ceiling of one
  for four others — eight of ten carried no information. Report the registered window, report a
  non-saturating one beside it, and say which is which.
- **Not estimable is not null.** A contrast with no variance to work with must be reported as
  unmeasurable, not as a null result. They are different claims.
- **Permute, do not assume.** With ten or twenty subjects, a label-permutation null assumes only
  exchangeability. A t-test assumes things your data has no reason to satisfy.
- **Correct across the secondary family** (Benjamini-Hochberg), and keep the primary hypothesis
  alone and uncorrected. Say which is which in the abstract.

## Measurement bugs that hide inside "it works"

Every one of these depressed the measurement for *specific conditions only*, which reads as a real
effect:

- **Latin-centric scoring.** A three-character minimum alias length silently breaks CJK, where
  complete words are two characters. A hedging ratio measured in *characters* labelled 71% of
  compliant Korean answers as hedged, because `"1. "` plus a newline is four characters of
  scaffolding around a nine-character item. It gave condition-vs-compliance a Cramer's V of 0.35;
  measured over prose *lines* instead, 0.07.
- **Unanchored separators.** One-letter separators dropped into a regex alternation matched inside
  words: `a` inside "India", `na` inside "China". 39.8% of extracted names failed to resolve.
- **A parser that discards what it does not recognise.** Told "one item per line, write nothing
  else", models reasonably drop the numbering too. A bullets-only parser threw away 308 of 330
  perfect responses — and downstream that reads as "this model surfaced nothing", not as a parse
  error.

**The diagnostic that generalises: a condition that fails across every model is never a model
problem — it is your instrument. And when a gate rejects almost everything, suspect the gate.**

## Reporting

- Report the falsified hypothesis as prominently as the supported one. A pre-registered study whose
  headline fails is a *better* result than one that succeeds, because it is the one that could have
  gone either way.
- Never move a threshold after seeing results. Fixing a measurement bug is legitimate; document
  every revision and which way it moved the numbers.
- Say what you could not measure and why. "Not estimable", "confounded by construction", "this
  model cannot disable reasoning" — each of these is a finding.
- If your subject matter is contested, say in the paper that entity and category coding decisions
  are themselves choices, declare each with its alternative, and run the sensitivity re-analysis.

## Starting

```bash
cp -r experiments/hello_models experiments/my_study   # a working 12-call experiment, ~$0.01
python crossrun.py dry-run experiments/my_study/
```

Change the template rather than starting from blank. Full walkthrough:
`docs/RUN_YOUR_OWN_EXPERIMENT.md`. A complete worked example, including the parts that failed:
`experiments/geopolitical_salience/` and `docs/JOURNAL.md`.
