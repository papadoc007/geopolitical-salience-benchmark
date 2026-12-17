# GSB — Geopolitical Salience Benchmark

**Does the language you ask in change what an AI brings to mind?**

Ask a model "what are the world's biggest rivalries?" in Hebrew, in Hindi, in Mandarin. Ask eleven
models from eleven labs in four countries, plus a Korean model as a separate case study. Do the
answers change — and does the *language* change them more than the *model* does?

**Short answer: yes, the language changes the answer, and the model changes it more** (inside this
benchmark). The same ordering appears on three further open-ended list tasks, one of them
non-geopolitical.

**See it:** <https://gsb-puce.vercel.app> (the finding, an explorer that recomputes it in your
browser, and every raw answer).

> **This measures representation, not reality.** Nothing here establishes which rivalry is "really"
> biggest or most dangerous. The construct is *model salience*: what surfaces unprompted.

---

## The result

**11,164 grid calls · 12 models · 22 languages · 9 arms · 0 failures · $22.74**, plus 4,759
double-coding calls at $0.55 for the extraction gate. Every pre-registered analysis has been run.

The pre-registered headline hypothesis was that prompt language shapes what a model surfaces more
than model identity does. **It is false, and the direction is reversed.**

| comparison | mean RBO | 95% CI | lift over the floor |
|---|---|---|---|
| different both — the floor | 0.6515 | — | — |
| same LANGUAGE, different model | 0.6833 | [0.6758, 0.6912] | +0.032 |
| same MODEL, different language | **0.7185** | [0.7114, 0.7254] | **+0.067** |

Difference −0.0352, CI [−0.0456, −0.0246]. Read against the floor rather than as a slogan: within this
grid, holding the model fixed buys roughly **twice** the agreement that holding the language fixed
does. All six questions agree independently. Two of the three pre-registered robustness
specifications ran, and both agree; the third — the Borda/ANOVA variance decomposition — was never
implemented, and its result is unknown rather than negative. Two controls rule out an artifact:
Serbian across scripts — same language, script alone — agrees at RBO 0.786 against a 0.727 baseline,
so the pipeline detects language; and two independent translations of the same item agree more than
two languages do (0.7317 vs 0.6777, all 11 models), so the effect is not translation noise.

> **The interval is optimistic.** It bootstraps the pairwise similarities, not responses within cells
> as pre-registered, and those 2,354 comparisons come from 184 cells — so they are not independent.
> The sign is stable across every slice tried; the *width* should not be quoted as a precise
> measurement. [LIMITATIONS §1](docs/LIMITATIONS.md).

**Language matters. Within this benchmark, model identity matters more — and the same ordering holds
on three further open-ended list tasks**: the world's biggest threats, the century's most important
events, and its most important scientific discoveries (−0.054, −0.059, −0.018; every interval excludes
zero). Only the third of those is genuinely non-geopolitical, so this is a generalization probe rather
than a claim about everything outside geopolitics.

**Where this is thinner than it sounds:** the bootstrap above, one missing pre-registered
specification, a coherence gate applied iteratively where the rule did not say iteratively, and a
"model beats language" comparison that is a property of these 11 models and these 17 languages rather
than of LLMs. All of it, with the cheapest fix for each: **[docs/LIMITATIONS.md](docs/LIMITATIONS.md)**.

### What the rest of the family said

| | |
|---|---|
| **H1** language effect | **supported** — pooled η² 0.198 against a null p95 of 0.066, all 11 models. Language does a great deal; model does more. The only member of the secondary family to survive Benjamini–Hochberg. |
| **H3** language-associated actors | not supported *pooled*, and pooled is the wrong summary: Q p = 1.5e-04. Hebrew (+1.68) and Ukrainian (+1.42) raise their own actors; Hindi (−1.76) and Japanese (−1.05) lower theirs. Treat the signed pattern as exploratory — every contrast reuses the same English baseline, so the heterogeneity test is miscalibrated ([§6](docs/LIMITATIONS.md)). |
| **H4/H5** lab origin | null for both estimable countries, though the US contrast is not constant across prompt languages (Q p = 0.016). Not estimable for France and Canada — neither is ever named as a rivalry principal. |
| **E2** fingerprints | a clean negative: models do not cluster by country (p = 0.70) or openness (p = 0.18); co-assignment stability 0.53 at k = 3. |
| **Extraction** | Krippendorff α 0.920–0.972 on the lexicon path, 0.919–0.942 on the free-text path, unmapped rate 1.61%. Every gate cleared. |

## Reproduce it

No API key and no spend:

```bash
python experiments/geopolitical_salience/analysis.py      # coherence gate, H2, C1 falsifier
python experiments/geopolitical_salience/robustness.py    # two of the three specifications
python experiments/geopolitical_salience/secondary.py     # H1, H3, H4, H5, H6 + BH
python experiments/geopolitical_salience/exploratory.py   # E1, E2, E3
python experiments/geopolitical_salience/arms.py          # all seven control arms
```

Run the site locally:

```bash
python experiments/geopolitical_salience/export_bundle.py
cd dashboard && npm install && npm run sync && npm run dev
```

## Where to read more

| If you want | Read |
|---|---|
| The full design, hypotheses and controls | [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md) |
| Where the numbers are weaker than they sound | [docs/LIMITATIONS.md](docs/LIMITATIONS.md) |
| What happened, including every bug found | [docs/JOURNAL.md](docs/JOURNAL.md) |
| How this differs from other bias benchmarks | [docs/RELATED_WORK.md](docs/RELATED_WORK.md) |
| The engine (crossrun), quick start, cost control, repo layout | [docs/ENGINE.md](docs/ENGINE.md) |
| Running your own experiment with a coding agent | [docs/AGENT_KIT.md](docs/AGENT_KIT.md) |
| The pre-registration | [PREREGISTRATION.md](PREREGISTRATION.md) |

This is a side project run properly, not a paper: pre-registered, public code, public raw responses,
headline hypothesis reported as falsified. The repository is also **crossrun**, the
experiment-agnostic engine underneath; GSB is its reference implementation.

## AI-use disclosure

AI systems were used substantially in coding, research assistance, data processing, analysis support,
visualization, and drafting. Experimental design, methodological choices, validation, interpretation,
final conclusions, and the decision to publish are reviewed and approved by the author.

## License

Code is [MIT](LICENSE). Data is [CC BY 4.0](LICENSE-DATA) — the bundle, the coded pairs, the
catalogue snapshot, and the tables in `docs/` and `appendix/`. Re-scoring the corpus under a
different entity lexicon counts as a modification and must be stated as one.
