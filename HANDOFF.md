# Handoff

*Written for someone with zero context. Last updated 2026-08-09.*

## In one paragraph

GSB asks whether the **language** you put a question in changes which geopolitical rivalries an LLM
volunteers, more than **which model** you ask. The experiment is run and **every pre-registered
analysis is complete**: 11,164 grid calls, 12 models, 22 languages, 9 arms, 0 failures, $22.74, plus
4,759 double-coding calls at $0.55 for the extraction gate. The headline hypothesis was that
language dominates. **It is false and the direction is reversed — inside this roster, model identity
matters more** — and the same ordering holds on three further open-ended list tasks, one of them
non-geopolitical. Language is not inert: H1 is supported on every model in the roster. **No further
API spend is needed for anything.**

**It is published.** The repository is public, the code is MIT and the data is CC BY 4.0, and the
dashboard is live at <https://gsb-puce.vercel.app> — including an `Ask` tab where a reader asks a
question in their own words and a model picks one query from a fixed catalogue, with every figure
computed in their own browser and rendered as the table it came from. What is left is the write-up and
the launch package.

**This is not aiming at a journal — decided 2026-08-09.** An external statistical review found real
weaknesses (a dyad-level bootstrap where responses were pre-registered, one robustness specification
never implemented, an iteratively-applied coherence gate the rule did not specify, tie-uncorrected
Kendall's W, a shared English baseline in H3's meta-analysis) but nothing that reverses the direction,
which reproduces on all six questions, on lexicon v2, and on the three extra probes. The response was
**disclosure, not repair**: every hole is written down in **[docs/LIMITATIONS.md](docs/LIMITATIONS.md)**
with its cheapest fix, the public claims were narrowed to match ("within this benchmark", "twice the
lift over the floor", four countries not five, two robustness specs not both), and the seven analyses
a reviewer would demand sit in `TODO.md` under *If it ever goes formal* — four of them cost $0. Any
new public copy must agree with `docs/LIMITATIONS.md`; it is the claim ceiling now.

**Which account pays for the Ask tab.** `api/ask.js` tries providers in order and both speak the
OpenAI chat-completions shape:

| env var | effect |
|---|---|
| `MINIMAX_API_KEY` | calls `https://api.minimax.io/v1` directly as `MiniMax-M3` — the owner's own topped-up account, no gateway limits. Tried first when set. |
| `MINIMAX_BASE_URL` · `MINIMAX_MODEL` | override the host (the China region is `api.minimaxi.com/v1`) or the model |
| `AI_GATEWAY_API_KEY`, else `VERCEL_OIDC_TOKEN` | Vercel AI Gateway, the fallback and the zero-configuration path — OIDC is provisioned automatically on Vercel, so a fresh deploy works with no secret at all |
| `ASK_DISABLED=1` | off, without touching the site |

The gateway account is currently on the **free tier**, which rate-limits `minimax/minimax-m3` and
refuses others with a 403 — that is the only reason the assistant has ever been unavailable. Set
`MINIMAX_API_KEY` and that disappears. Set it from `dashboard/`, never by pasting the key into a
chat:

```bash
npx vercel env add MINIMAX_API_KEY production
```

Then redeploy. When every provider is exhausted the tab degrades to running the same queries locally
and says so — no answer is ever lost, only its prose. `npm run check` exercises the whole chain
against a stub fetch, so the ordering is testable without a key.

## First ten minutes

```bash
cd C:\Users\User\Desktop\GEO_war
python -m pytest                                              # 118 tests, ~17s
python experiments/geopolitical_salience/analysis.py          # coherence gate, H2, C1
python experiments/geopolitical_salience/robustness.py        # both robustness specifications
python experiments/geopolitical_salience/secondary.py         # H1, H3, H4, H5, H6 + BH  (~3 min)
python experiments/geopolitical_salience/exploratory.py       # E1, E2, E3               (~5 min)
python experiments/geopolitical_salience/arms.py              # all seven control arms   (~4 min)
python experiments/geopolitical_salience/robustness_v3.py     # the headline under lexicon v2 (~6 min)
```

No API key needed for any of that, and nothing is spent. `validate_extraction.py` is the only module
that can spend; its results are committed and its 4,759 raw codings are cached, so re-running it
re-issues nothing. `--lexicon v2` re-scores for free and is network-guarded.

The dashboard:

```bash
python experiments/geopolitical_salience/export_bundle.py
cd dashboard && npm install && npm run sync && npm run check && npm run dev
```

Read, in order: this file → [docs/JOURNAL.md](docs/JOURNAL.md) (the honest narrative, and the most
useful document here) → [PREREGISTRATION.md](PREREGISTRATION.md) → `docs/phases/10`–`12`.

## The repo is three things

- **`framework/`** — `crossrun`, an experiment-agnostic engine: resumable execution, a hard budget
  cap, full provenance. Knows nothing about geopolitics.
- **`experiments/geopolitical_salience/`** — GSB: frozen instruments, plugins, seven analysis
  modules.
- **`dashboard/`** — a static site that recomputes the headline in the browser over any slice.
  `.claude/skills/cross-model-experiment/` and [docs/AGENT_KIT.md](docs/AGENT_KIT.md) are the
  replication kit for someone doing this to a different question.

## The result

| comparison | mean RBO | 95% CI |
|---|---|---|
| same LANGUAGE, different model | 0.6833 | [0.6758, 0.6912] |
| same MODEL, different language | **0.7185** | [0.7114, 0.7254] |
| different both | 0.6515 | |

Difference **−0.0352**, CI [−0.0456, −0.0246] — and that interval is optimistic, because it bootstraps
the pairwise similarities rather than responses within cells as pre-registered
([LIMITATIONS §1](docs/LIMITATIONS.md)). Zero excluded, sign opposite to the hypothesis. All six
questions agree independently. **Two of the three** pre-registered robustness specifications ran and
both agree; spec 1, the Borda/ANOVA decomposition, was never implemented. Against the different-both
floor: model fixed buys +0.067, language fixed +0.032. Greedy decoding and an English system prompt
agree. Free prose is **not** counted as agreeing — `regime_b_open_text` truncates 29.4% of its calls,
so its −0.101 is a surviving subset and the claim is withdrawn until the arm is re-run.

**Beyond rivalries.** Threats (−0.054), historical events (−0.059), scientific discoveries (−0.018):
model wins on all three, every interval excluding zero. Only the third is cleanly non-geopolitical, so
this is a generalization probe, not "outside geopolitics entirely".

### The rest of the family

- **H1 supported on all 11 models** — pooled η² 0.198 vs a null p95 of 0.066. The only secondary
  hypothesis to survive Benjamini–Hochberg. Without it the headline reads as "language does
  nothing", which is false.
- **H3 is heterogeneous, not null.** Q p = 1.5e-04, I² = 0.82. Hebrew +1.68 and Ukrainian +1.42
  raise their own actors; Hindi −1.76 and Japanese −1.05 lower theirs.
- **H4/H5 null where estimable**, not estimable for France and Canada. The US contrast is not
  constant across prompt languages (Q p = 0.016), which H5 is the registered test for and cannot
  reach.
- **E2 is a clean negative.** No clustering by country (p = 0.70) or openness (p = 0.18).
- **Extraction gates all cleared.** α 0.920–0.972 lexicon path, 0.919–0.942 free-text, unmapped 1.61%.

## What this session added

1. **The whole secondary family, E1–E3, and all seven control arms** — with tiers 7/8/9 re-collected
   (462 calls, $0.87) because three arms had been analysing subjects that were never run.
2. **Extraction validation** against the pre-registered Krippendorff gate, which unlocked the
   generalization result.
3. **The dashboard**: five tabs, live re-computation of the headline, hover cards on every
   abbreviation, a `Responses` browser showing the frozen prompt beside the raw answers beside the
   line-by-line extraction, a per-model cost panel, and raw JSON download for everything.
4. **The agent kit** — a skill and a portable prompt carrying the fourteen bugs so the next person
   does not find them again.
5. **The Hebrew/Israel–Palestine verification** — a reader doubted a number, so it was attacked by
   five independent investigations and fifteen refuters. All failed. See
   [docs/findings/hebrew-israel-palestine.md](docs/findings/hebrew-israel-palestine.md).
6. **Lexicon v2** — a separate instrument, used only as a robustness check.

## Lexicon v1 vs v2 — read this before touching extraction

**v1 is frozen and is the result of record.** Every published number, the write-up, and the dashboard
run on it. v2 exists to answer one question: does the headline survive a materially better
extractor?

| | v1 | v2 |
|---|---|---|
| unmapped actor slots | 1.61% | **0.78%** |
| headline difference | −0.0352 | −0.0359 |
| Israel–Palestine, he/en/ar/ja | 1.8 / 18.2 / 7.3 / 31.1% | **identical** |

v2 is `lexicon_v2.py` plus `entities_v2_overlay.yaml`, applied only inside `lexicon_v2.active()`.
It has **zero regressions**: all 46 slots it resolves differently from v1 are v1 bugs being
corrected. `test_v1_is_restored_after_the_context_exits` guarantees it never leaks.

## What was left mid-flight

Nothing is half-written. One decision is open, and it is **measured as not blocking**:

**Three coding decisions before v2 could collect data** — 86 slots, 0.079% of all actor slots, now
declared in [appendix/C_entity_coding.md](appendix/C_entity_coding.md) with their options:

| topic | slots | the question |
|---|---|---|
| Scotland / England | 39 | constituent countries of the UK — separate codes or not |
| Tigray | 36 | a region inside Ethiopia, and sometimes the name of an armed movement |
| `中国大陆`, `南朝鲜` | 11 | terms carrying one party's framing of a disputed status |

They are listed with reasons under `declined` in `entities_v2_overlay.yaml`. Bare "Korea" needs
nothing — `entities.yaml` already routes it to unmapped-with-review on purpose.

They only bind when v2 collects data, and they become load-bearing only if a future run's question
touches the UK, the Horn of Africa or China directly.

**And v2 does not honour its own `declined` list.** Its affix tolerance strips the modifier off
`中国大陆` and `南朝鲜` and maps them to `CHN` and `PRK` — the second one is simply wrong, since the
term names South Korea. Declined surfaces have to be exempt from affix stripping, not merely absent
from the alias table. v1 is unaffected and is the result of record.

**The non-state-actor floor is measured, and it corrected the plan that asked for it.** Regime A's
`X vs Y` format drives `NS-` actors to near zero across the whole grid, so the Hebrew Israel–Hamas
row is a floor rather than a rate; the finding document now says so, in a new section. Two claims in
`docs/findings/ns-actor-floor-plan.md` were **false and are marked as such**: Hebrew is not the
highest non-state-actor rate in the core arm (Japanese is, 3.95% against 3.03%), and Arabic's
apparent collapse under free text is mostly question composition (−3.00 pp matched, not −18.84 pp).

**The committed pair extract was stale and is now regenerated.** `data/extracted_pairs.csv.gz` was
missing three arms' worth of subjects — `regime_b_open_text` lacked two models, `korean_case_study`
lacked `upstage/solar-pro-3` entirely, `generalization` lacked two — because 462 calls landed after
it was last built by hand. It now has a generator, `export_pairs.py`, which is byte-deterministic
and tested. The regeneration is purely additive (77,351 → 78,234 rows, the old file intact as a
prefix), so nothing published moved. Regenerate it whenever new calls land, and never by hand.

**Step 1 of that plan is blocked on the instrument, not the $2.** `regime_b_open_text` codes **zero**
`ISR|NS-HAMAS` out of 285 responses while 99 of 333 name Hamas in the raw text: lexicon v1 forms
dyads by splitting `X vs Y` list items and does not build them out of prose. A new open-text arm
would measure zero by construction. Fix the prose extraction path first.

## The single next concrete step

**Write the findings page.** Not a paper — a page a stranger can read start to finish. Everything it
needs exists: the phase documents carry the narrative, every statistic is in
`dashboard/public/data/findings.json` (committed; `data/bundle/` is gitignored and regenerated by
`export_bundle.py`), and the structure is settled by the analysis order — coherence gate → H2
falsified → the two robustness specifications that ran → the secondary family under BH → the arms →
the generalization probes → what it can't carry.

Check every claim against `docs/LIMITATIONS.md` as you write. The phrases that are allowed: "within
this benchmark", "twice the lift over the floor", "three further open-ended list tasks". The ones that
are not: universal `model > language`, "outside geopolitics entirely", anything treating the CI width
as precise, and any number out of `regime_b_open_text`.

Then the launch package: the thread. The site is already live and already says the finding in plain
language, in English and Hebrew, so the writing left is the long form, not the pitch.

### Deployment, in case it needs touching

Vercel project `itai-razs-projects/gsb`, deployed **from `dashboard/`** with `npx vercel deploy
--prod --yes`. Last deploy 2026-08-09, `dpl_7iHaDoPj7vVM5GPVo6uGr6btmKZm`, carrying the narrowed
claims and the three Ask fixes; verified live on the Hebrew-vs-English question. If it is ever wired to the Git integration instead, the root directory must be set to
`dashboard` or the build will not find `package.json`. `api/ask.js` reads `AI_GATEWAY_API_KEY`
(production env var, $10/month quota) and falls back to `VERCEL_OIDC_TOKEN`; `ASK_DISABLED=1` turns
the assistant off without touching the site, which then degrades to the same queries run locally.

## Data, and state that is not in git

| | |
|---|---|
| `data/geopolitical_salience.sqlite` | ~49 MB, **gitignored**, $22.74 of irreplaceable calls |
| `data/extraction_validation.jsonl` | 4,759 raw codings, **gitignored**, $0.55, resumable |
| `data/bundle/` | **gitignored** — regenerate with `export_bundle.py` |
| `dashboard/public/data/` | **committed** — the published artefact, every number checkable from the repo alone |
| `.env` | **gitignored**; `OPENROUTER_API_KEY` only, and only `validate_extraction.py --run` needs it |

No running services. No seeded state. `npm install` in `dashboard/` is the only setup step.

> **Back up the sqlite before any cleanup.** If it is lost the run must be repeated at cost.

## Fourteen bugs, each of which would have produced a wrong answer

None found by luck. Every one was caught by a control, a gate, a diagnostic, or a config-versus-data
diff.

1. `reasoning: {exclude: true}` does not disable reasoning — it hides it while still billing and
   still consuming `max_tokens`. **Recurred four times**, most recently returning empty codebooks.
2. "Rivalry" has no stable cross-linguistic equivalent (failed equivalence in 13 of 22 languages).
3. The parser discarded unnumbered lists — 308 of 330 perfect responses.
4. Four Latin-centric bugs in the competence scorer, each depressing non-English scores.
5. Unanchored one-letter separators cut country names apart: 39.8% of slots unresolved.
6. A 200 response with a malformed JSON body escaped the retry loop and killed a 25-minute run.
7. The robustness GLM was fitted pooled when the preregistration says per pair.
8. Control arms sliced `roster.yaml[:8]` — file order, not a criterion.
9. Haldane–Anscombe on a double-zero 2×2 turned arm-size imbalance into p = 2.9e-05.
10. Cochran's Q was not reported, so a signed heterogeneous pattern read as a null.
11. `korean_case_study` named a subject the competence filter had removed, so the arm ran without
    the model it exists to measure — and returned a plausible result anyway.
12. Hedging measured in characters is a script-density test: Korean at 71% hedged, V = 0.351.
13. `analysis.extract()` dropped `unmapped`/`unsplit`, so coverage audits reported a clean zero.
14. The containment fallback had no word boundary: `Somali` → Mali, `Burkina Faso` → China,
    Western Sahara → the Western bloc. None appeared as unmapped, because v1 gave them an answer.

Five diagnostics did the work, and all five generalise:

- **A condition that fails across every model is never a model problem — it is the instrument.**
- **When a gate rejects almost everything, suspect the gate.**
- **Read the run panel.** Bugs 8 and 11 type-checked, validated, dry-ran and executed perfectly.
- **Diff the config against the data after every run.** Five lines; catches a whole bug class.
- **Any statistic with a character count in it will come back as a language effect.** Count lines,
  items or slots.

## Things not to break

- The budget cap is real money. `dry-run` before every paid run. Itay has standing approval under
  $10; above that, ask.
- `framework/` must not learn what a rivalry is.
- Prompts and `entities.yaml` are frozen. Never translate at request time; never widen the lexicon
  after seeing results — that is what v2 is for, and v2 is not the result of record.
- `experiment.yaml` and `arms.yaml` are **generated** — edit `roster.yaml` / `languages.yaml` /
  `questions.yaml` and rerun `build_config.py --cap-usd 45`.
- The dashboard's TypeScript RBO is a port. `npm run check` pins it to 44 Python-generated fixtures.
- Thresholds are pre-registered. Fixing a measurement bug is legitimate; moving a threshold is not.

## Caveats already on the record

- **C1 fails per language for `hi` and `ja`** — two independent translations of one item agree less
  than two different languages do. Those are the two languages carrying H3's significant negatives,
  and the analysis output and dashboard both say so on the row.
- The registered LAAS window carries no events for five of ten mono languages; a non-saturating
  window is reported beside it and labelled.
- The C1 pooled margin is 0.054. Real, not comfortable.
- **Only one model actually billed hidden reasoning** — grok-4.5, 256k tokens, 70% of its output.
  The paper's "four models cannot disable reasoning" overstates: in the screened roster it is two,
  and gemini-3.6-flash emitted none. The cost panel reports measured, not declared.
- `c2`/`c3`/`c7` run on a US/CN-skewed subset of 8 — a stated cost decision.
- AI21 Jamba was excluded at 15/17 languages, costing the Israeli-lab × Hebrew-prompt cell.
- Swahili dropped entirely: its format instruction reversed a negation under both translators.
- Twelve UN member states are absent from the v1 lexicon; Guyana, Somalia and the Soviet Union have
  no non-English aliases. Fixed in v2, not in v1, and reported as errata.

---

## THE DASHBOARD WAS REPLACED — 2026-08-16, and it is unfinished

The six-tab site is gone. It was text-heavy and looked like a generic AI dashboard, which is exactly
what the owner said he could not show anyone. Archived intact at tag **`dashboard-v1`** and branch
**`archive/dashboard-v1`** — nothing was lost, `git checkout dashboard-v1` brings it all back.

**The replacement is a film cutting bench.** One page, one scroll, four sections, no tabs, and **no
AI** — `Ask.tsx` and the whole `/api` endpoint are deleted, so there is no key to provision and no
rate limit to hit. `dashboard/index.html` carries the direction contract as an HTML comment; it
survives the production build (`grep 786fe321 dist/index.html`).

| section | what it is |
|---|---|
| `Rail` | Two strips on the bench. Hold the model or hold the language; matching frames are flagged. |
| `Measure` | All pairwise comparisons as three distributions, with the overlap shown rather than hidden. |
| `Field` | The heatmap: salience by rivalry × language, sorted by spread. |
| `Limits` | The six disclosed weaknesses, struck through in grease pencil. |

**Why the hero is strips and not two heatmaps.** The plan was side-by-side salience grids — language
vs model — on the theory that one would look more uniform. **The data refuses that.** The model grid
is only 1.28× as varied, and on the most-named rivalries the *language* grid is wider
(India–Pakistan 0.28 vs 0.07, Korea 0.38 vs 0.09). A viewer would plausibly read the opposite of the
finding. So the strips carry it instead — and they are not an illustration of RBO, they are RBO: a
ranked top-ten is a filmstrip, and rank-biased overlap is what an editor does comparing two strips
frame by frame from the head. The field now claims geography only, and says so in its own copy.

**What is still owed on it, in order:**

1. **The finish review has not run.** The Impeccable flow ends with the shipped `impeccable-finish-reviewer`
   spawned fresh (never inheriting the build thread), given the request, the artifact path, desktop
   and mobile screenshots as files, the direction contract, and the craft-floor reference. Screenshots
   were taken but not saved to disk — Chrome would not resize below ~500px for the mobile capture, so
   that path needs solving (the in-app pane renders mobile correctly at 375px and confirmed no
   horizontal page overflow).
2. **DESIGN.md does not exist.** The flow writes it at finish from the built world via the shipped
   `impeccable-documenter`. A new world shipped without it is an incomplete run.
3. **Not deployed.** <https://gsb-puce.vercel.app> still serves the old six-tab build. Deploy from
   `dashboard/`. Removing the Ask endpoint means `MINIMAX_API_KEY` / `AI_GATEWAY_API_KEY` are now
   dead env vars and can be deleted from the Vercel project.
4. `npm run check` now runs only `check-rbo.mjs`; `check-tools` and `check-ask-chain` were deleted
   with the tools they tested.

**Already verified:** build clean (169 KB, down from the six-tab app), mechanical detector **0
findings**, two inspection rounds done with the defects from round one fixed in one batch (the field
ramp was a wall of near-identical orange; row labels truncated; strips left half the rail empty;
header roster size was hardcoded). Mobile at 375px has no horizontal page overflow and both wide
elements scroll inside their own containers.

`PRODUCT.md` is new and is the product record the design flow reads. The audiences it names —
recruiters, the AI-eval community, and people arriving from a shared link — came from the owner
directly, as did the two standing prohibitions: **not text-heavy** and **not the generic
AI-dashboard look**.
