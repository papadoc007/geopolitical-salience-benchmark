# What this can't carry

*Last updated 2026-08-09.*

GSB is a side project that was run properly, not a submission. It is pre-registered, the code is
public, the raw responses are public, and the headline hypothesis is reported as falsified. That is
enough to make it interesting. It is **not** enough to make every sentence in it reviewer-proof, and
this page is the list of places where a statistician would push and win.

Nothing below has been discovered to be wrong. Each item is either *narrower than it sounds* or
*not yet checked*. The direction of the headline — model identity structures volunteered rivalry
rankings more than prompt language does, inside this grid — survives all of it, because it reproduces
independently on all six questions, on a second entity lexicon, and on three unrelated list tasks.
What does not survive is the **precision** and the **generality** that the numbers imply if read
carelessly.

---

## 1. The headline interval is over dyads, not responses

The preregistration says the H2 interval is a 95% BCa bootstrap resampling **responses within each
cell**. [`analysis.py`](../experiments/geopolitical_salience/analysis.py) does something cheaper: it
computes the pairwise RBO similarities first, then resamples that list of similarities and takes
percentiles.

The 906 same-language and 1,448 same-model comparisons come from **184 cells**. Every cell appears in
dozens of comparisons, so those are not 2,354 independent observations. This is pseudoreplication,
and its effect is one-directional: **the reported interval `[−0.0456, −0.0246]` is narrower than an
honest one.**

Read the interval as "the sign is stable", not as a measurement of how big the gap is. The correct
version resamples responses inside cells and rebuilds salience → rankings → RBO → difference on every
draw. It costs no API money, only compute. It has not been run.

## 2. One of the three pre-registered robustness specifications was never run

§5.3 of the preregistration lists three: (1) two-way ANOVA on Borda score per pair with Type III sums
of squares, (2) presence/absence on each top pair, (3) Kendall's W / Friedman on rankings.

[`robustness.py`](../experiments/geopolitical_salience/robustness.py) runs 2 and 3. Specification 1 —
the variance decomposition, which is the most direct "how much of the variance is language vs model"
of the three — was never implemented. Earlier copy in this repo described "both pre-registered
robustness specifications", which was wrong by count; it is fixed now.

The result of specification 1 is **unknown**, not negative. If it agrees, the finding gets
substantially harder to attack. If it disagrees, the finding is specification-sensitive, which is
also a real answer and the preregistration already says so.

## 3. Specification 2 is a robust GLM, not a GEE, and its verdict is an indicator rather than a test

The preregistration says logistic GEE with an exchangeable working correlation clustered on the
response. The code fits `smf.glm(..., family=Binomial).fit(cov_type="HC1")` — a logistic GLM with
robust standard errors — because the model is fitted per pair, where clustering on the response is
degenerate. The reasoning is sound and is written into the code. The **name** was still wrong, and
the deviation belongs on the record, which is where it now is.

Separately: that specification decides "model beats language" from mean χ²/df and the median spread
of coefficients. That is a reasonable indicator, not a formal test of which factor matters more. A
predictive comparison would be far more convincing and is not hard — fit `appeared ~ language`,
`appeared ~ model`, and both, then compare held-out log loss. If you only know the model, or only the
language, which one predicts the rivalry better? That is nearly the claim itself.

## 4. Kendall's W is computed without a tie correction

Salience vectors are full of ties by construction — 0, .067, .133 — so ties are the shape of the data
rather than an edge case. The implementation ranks and applies the standard denominator with no tie
correction. If the tie structure differs between the language matrices and the model matrices, it can
bite the comparison (0.779 vs 0.744) and not only the absolute values.

## 5. The construct-coherence gate was applied iteratively; the rule did not say iteratively

The pre-registered rule: mean pairwise Spearman ρ, threshold 0.60, anything below is reclassified as
adjacent. Read literally, in one pass, **all four candidate questions fail**:

| question | one-pass mean ρ |
|---|---|
| q1 | 0.570 |
| q2 | 0.580 |
| q3 | 0.399 |
| q5 | 0.531 |

Dropping q3 and recomputing puts q1 (0.667), q2 (0.616) and q5 (0.640) over the line. That is
mathematically the sensible reading — one incoherent question drags every other question's mean under
with it — but it is a **post-data interpretive choice**, not something the preregistration specified.
Both readings are recorded in `analysis_results.json` (`one_shot_pooled` is empty; `pooled` is
q1/q2/q5), so the fact was never hidden, but the README used to present only the iterative one.

Mitigating, and the reason this is a footnote rather than a crisis: H2 points the same direction on
**all six questions tested separately**, so the pooling decision is not what produces the result.

## 6. H3's meta-analysis treats non-independent contrasts as independent studies

Every language-versus-English contrast reuses the **same English observations** from the same model,
and those contrast estimates are then combined with DerSimonian–Laird as if they were separate
studies. Cochran's Q and the heterogeneity p-value are therefore miscalibrated.

This matters because the heterogeneity *is* the interesting part of H3 — Hebrew (+1.68) and Ukrainian
(+1.42) raising their own associated actors while Hindi (−1.76) and Japanese (−1.05) lower theirs.
Treat that as an **exploratory signed pattern**, which is how it is now labelled, not as an
inferential result. A crossed or hierarchical model that knows the English baseline is shared is the
fix.

## 7. "Model matters more than language" is a statement about this grid, not about LLMs

The comparison is a property of **11 models × 17 languages × 6 framings × RBO p=0.9 × top-10 lists**.
Add five more distant languages and the language variance probably rises. Add five near-identical
siblings from one model family and the model variance probably falls. "Which matters more" depends on
the support of both factors, and the support was chosen by hand.

Two further constraints in the same direction:

- The **competence gate** deliberately removed the models most likely to show a large apparent
  language effect, because for those models the effect would have been incompetence rather than
  worldview. The conclusion is therefore about *multilingually competent models that passed the gate*
  — and that selection plausibly shrinks the language effect on purpose.
- **One model per lab** means a lab effect is not identifiable at all: there is no within-lab
  replication. Developer-country contrasts exist only where several labs share a country (US, CN).

The safer phrasing, used throughout now: *within this benchmark, model identity produced a modestly
larger shift in volunteered rivalry rankings than prompt language did.*

The more intuitive framing of the same numbers, against the different-both floor of 0.6515: holding
the **model** fixed buys about **+0.067** of similarity, holding the **language** fixed buys about
**+0.032**. Roughly twice the lift, not a landslide.

## 8. Most translation validation is machine-checked

This is a study about the effect of language, and the language material was validated mostly by LLM
translators and LLM judges — two independent translators, a third back-translating, two more scoring
with the stricter verdict winning. Only Hebrew and English were manually verified by the author.

Two machines can make the **same** translation error in a correlated way. C1 (two independent
translations of the same item agreeing more than two languages do, 0.7317 vs 0.6777) is a good
control against translation *noise*; it is weaker against a shared translation *bias*.

Also on the record: the preregistration said a language whose equivalence stayed below 4/5 after
regeneration would be removed. In practice Swahili was dropped, and the residual — **20 of 418 items
(4.8%), concentrated in ja, ru, tr, ur on q1/q2** — was turned into a pre-registered covariate
(`construct_stability.yaml`) instead of removing four more languages. That decision was made before
any measurement and is dated in the journal, which makes it a prospective amendment rather than a
post-hoc rescue, but it was not listed in the deviations table until 2026-08-09.

The single highest-value external investment this project could get is not more compute: it is a
native or bilingual human checking the six frozen prompts in each of the 17 languages. One reviewer
per language, two for the sensitive ones, would be a real upgrade.

## 9. `regime_b_open_text` truncates 29.4% of its calls, so it proves nothing yet

141 of 480 calls hit the token ceiling, against ≤2.8% in every other arm. Any statistic from that arm
is computed on whatever survived truncation. It is therefore **not** used as supporting evidence for
the headline anywhere, and the earlier claim that the free-prose condition "widens the gap" has been
withdrawn pending a re-run with a proper ceiling. The same arm also codes zero `ISR|NS-HAMAS` out of
285 responses while 99 of 333 name Hamas in prose — lexicon v1 splits `X vs Y` list items and does not
build dyads out of sentences, so prose is structurally under-coded there.

## 10. The generalization result is three probes, not "outside geopolitics"

The contrast reproduces on the world's biggest **threats** (−0.054), the century's most important
**historical events** (−0.059), and its most important **scientific discoveries** (−0.018). The first
two are perfectly capable of being geopolitical. So the honest version is *three additional
open-ended list tasks, one of them non-geopolitical*, not "outside geopolitics entirely".

## 11. Related work: the novelty is narrower than "nobody measures this"

Open-ended cultural and geographic salience has been measured elsewhere, including work published
during this project:

| Work | What it does |
|---|---|
| [Why are all LLMs Obsessed with Japanese Culture?](https://arxiv.org/abs/2604.21751) | 31k+ open cultural questions, 24 languages, 8 LLMs; finds own-language association and global salience of Japan/US |
| [FrameNet-Cultures](https://aclanthology.org/2026.findings-acl.491/) | Open-ended generations to assess cultural representation |
| [US/China political bias across prompt language and model origin](https://aclanthology.org/2026.findings-eacl.122.pdf) (EACL'26) | Compares prompt language against model origin and finds the **language** effect larger on average, varying strongly by issue type |

The last one is worth confronting rather than avoiding, because it appears to point the other way and
probably does not: it measures **which stance** a model takes once an issue is handed to it, while GSB
measures **which issues** become salient enough to be volunteered at all. A plausible reading of both
results together — language may dominate the stance, model identity may dominate the agenda — is more
interesting than either alone. It is a hypothesis, not a finding here.

What is left of the novelty claim, and it is enough: no prior benchmark measured unprompted
geopolitical *rivalry* salience while factorially crossing a broad multilingual prompt set with a
diverse multi-lab roster, pre-registered, with a competence gate deciding roster membership.

## 12. The adversarial review was automated

The Hebrew/Israel–Palestine investigation ran 21 agents and 15 refutation attempts, all of which
failed. That is a genuinely useful **automated adversarial audit** and it caught real defects. It is
not independent replication: the models share training data, reasoning habits, and failure modes, so
their agreement is correlated in a way that human replication is not. One external statistician would
be worth more than another hundred agents.

---

## If this ever did get written up formally

In rough order of how much each one would change a reader's mind:

1. Response-level bootstrap for H2, exactly as pre-registered, and report whatever the interval does.
2. Run the missing Borda/ANOVA variance decomposition.
3. Predictive comparison: language-only vs model-only vs both, on held-out log loss.
4. Tie-corrected Kendall's W, with a test on synthetic tied matrices.
5. Re-run all of it under all three coherence specifications (q1/q2/q5, all four candidates, each
   question alone) and report the spread.
6. Human validation of 17 languages × 6 prompts.
7. Re-run `regime_b_open_text` with a working token ceiling.
8. Crossed/hierarchical model for H3 that knows the English baseline is shared.

Items 1–4 cost no API money. If all four point the same way, "the headline is an artifact of an
analysis choice" stops being an available argument.
