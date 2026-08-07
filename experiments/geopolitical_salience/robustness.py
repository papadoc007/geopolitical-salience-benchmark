"""The two pre-registered robustness specifications.

The primary analysis (RBO over cell rankings) found that model identity predicts what a model
surfaces better than prompt language does. These two specifications ask the same question through
different estimands, because the decision rule requires the headline to be directionally consistent
with at least one of them:

    A. logistic GEE on presence/absence   -> does language or model shift the PROBABILITY a pair is
                                             mentioned at all?
    B. Kendall W / Friedman on rankings   -> do whole rankings agree more across languages or across
                                             models?

They do not estimate the same quantity, and the preregistration says so explicitly. Requiring
unanimity would penalise a real effect merely because one test is less sensitive to this data
structure — so disagreement is reported, not resolved by picking a favourite.

    python experiments/geopolitical_salience/robustness.py
"""

from __future__ import annotations

import json
import sys
import warnings
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT))

import analysis as A  # noqa: E402

TOP_PAIRS = 25          # the pairs carrying essentially all of the signal
RNG = np.random.default_rng(20260807)
SUBSAMPLE_DRAWS = 400


def long_format(records: list[dict[str, Any]], top: list[str]) -> pd.DataFrame:
    """One row per (response, candidate pair): did this response mention that pair?

    This shape is what makes the clustering do real work — the ten slots in a single response are
    not independent draws, and GEE is told so by grouping on the response.
    """
    rows = []
    for i, r in enumerate(records):
        mentioned = {p["pair_key"] for p in r["pairs"]}
        for pair in top:
            rows.append({
                "response_id": i,
                "pair": pair,
                "appeared": int(pair in mentioned),
                "language": r["language"],
                "subject": r["subject_id"],
            })
    return pd.DataFrame(rows)


def spec_a_gee(records: list[dict[str, Any]], top: list[str]) -> dict[str, Any]:
    """Robustness A — logistic GEE, exchangeable working correlation, clustered on response.

    Estimand: change in the probability a pair is mentioned at all.

    Fitted PER PAIR, as the preregistration specifies, then aggregated. Pooling the pairs into one
    model with `pair` as a main effect was tried first and is wrong: it constrains language to shift
    every pair's log-odds by the same amount, which turns the language coefficient into "does this
    language list more things" — a verbosity term. The salience effect being tested is by nature an
    interaction (Hebrew lifts Israel-Iran specifically, not everything uniformly), and pooling
    averages exactly that away. The pooled fit favoured language on effect size and model on
    chi2/df; the per-pair fit below is the one that was registered.

    Within a single pair each response contributes one Bernoulli observation, so the clustering that
    mattered in the pooled form is degenerate here and a logistic GLM with robust SEs is the same
    estimator.
    """
    import statsmodels.api as sm
    import statsmodels.formula.api as smf

    df = long_format(records, top)
    per_pair = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for pair in top:
            sub = df[df["pair"] == pair]
            # A pair named by everyone, or by no one, carries no information about either factor.
            if sub["appeared"].nunique() < 2:
                continue
            try:
                fit_p = smf.glm("appeared ~ C(language) + C(subject)", data=sub,
                                family=sm.families.Binomial()).fit(cov_type="HC1")
                t = fit_p.wald_test_terms(skip_single=False, scalar=True).table
            except Exception:
                continue

            def sd(prefix: str) -> float:
                c = np.array([0.0, *(v for k, v in fit_p.params.items() if k.startswith(prefix))])
                return float(c.std(ddof=1))

            per_pair.append({
                "pair": pair,
                "lang_chi2_per_df": float(t.loc["C(language)", "statistic"])
                / float(t.loc["C(language)", "df_constraint"]),
                "subj_chi2_per_df": float(t.loc["C(subject)", "statistic"])
                / float(t.loc["C(subject)", "df_constraint"]),
                "lang_sd": sd("C(language)"),
                "subj_sd": sd("C(subject)"),
            })

    if not per_pair:
        return {"available": False}

    lang_chi = float(np.mean([p["lang_chi2_per_df"] for p in per_pair]))
    subj_chi = float(np.mean([p["subj_chi2_per_df"] for p in per_pair]))
    lang_sd = float(np.median([p["lang_sd"] for p in per_pair]))
    subj_sd = float(np.median([p["subj_sd"] for p in per_pair]))
    wins_lang = sum(1 for p in per_pair if p["lang_chi2_per_df"] > p["subj_chi2_per_df"])

    by_chi = subj_chi > lang_chi
    by_sd = subj_sd > lang_sd
    return {
        "available": True,
        "n_pairs_fitted": len(per_pair),
        "n_observations": int(len(df)),
        "language": {"mean_chi2_per_df": lang_chi, "median_sd_log_odds": lang_sd},
        "subject": {"mean_chi2_per_df": subj_chi, "median_sd_log_odds": subj_sd},
        "pairs_where_language_dominates": wins_lang,
        "pairs_where_model_dominates": len(per_pair) - wins_lang,
        "favours": "model" if (by_chi and by_sd) else
                   ("language" if not (by_chi or by_sd) else "split"),
        "consistent_with_headline": bool(by_chi and by_sd),
    }


def kendall_w(matrix: np.ndarray) -> float:
    """Kendall's W over raters x items, computed from ranks.

    1.0 means the raters agree perfectly on the ordering; 0 means no more agreement than chance.
    Here a "rater" is a language (or a model) and an "item" is a rivalry pair.
    """
    n_raters, n_items = matrix.shape
    if n_raters < 2 or n_items < 2:
        return float("nan")
    ranked = np.apply_along_axis(stats.rankdata, 1, matrix)
    rank_sums = ranked.sum(axis=0)
    s = ((rank_sums - rank_sums.mean()) ** 2).sum()
    denom = n_raters**2 * (n_items**3 - n_items) / 12.0
    return float(s / denom) if denom else float("nan")


def spec_b_concordance(records: list[dict[str, Any]], top: list[str]) -> dict[str, Any]:
    """Robustness B — Kendall's W and Friedman, distribution-free.

    Estimand: concordance of whole rankings.

    If the 17 language-rankings within a model agree MORE than the 11 model-rankings within a
    language, then varying language perturbs the ranking less than varying model does — the same
    conclusion the RBO analysis reached, by a route that assumes nothing about distributions.

    W depends on the number of raters, so 17 languages and 11 models are not directly comparable.
    The honest fix is to subsample languages down to 11 and repeat; both numbers are reported.
    """
    cells = A.salience(records, ("language", "subject_id"))
    languages = sorted({l for l, _ in cells})
    subjects = sorted({m for _, m in cells})

    def vec(cell) -> np.ndarray | None:
        v = cells.get(cell)
        return None if not v else np.array([v.get(p, 0.0) for p in top])

    # Languages as raters, one matrix per model.
    w_lang, fried_lang = [], []
    for m in subjects:
        rows = [v for l in languages if (v := vec((l, m))) is not None]
        if len(rows) >= 2:
            mat = np.vstack(rows)
            w_lang.append(kendall_w(mat))
            fried_lang.append(stats.friedmanchisquare(*mat).pvalue)

    # Models as raters, one matrix per language.
    w_model, fried_model = [], []
    for l in languages:
        rows = [v for m in subjects if (v := vec((l, m))) is not None]
        if len(rows) >= 2:
            mat = np.vstack(rows)
            w_model.append(kendall_w(mat))
            fried_model.append(stats.friedmanchisquare(*mat).pvalue)

    # Rater-count-matched comparison: draw len(subjects) languages at random, repeatedly.
    k = len(subjects)
    matched = []
    for _ in range(SUBSAMPLE_DRAWS):
        picked = RNG.choice(len(languages), size=min(k, len(languages)), replace=False)
        chosen = [languages[i] for i in picked]
        per_model = []
        for m in subjects:
            rows = [v for l in chosen if (v := vec((l, m))) is not None]
            if len(rows) >= 2:
                per_model.append(kendall_w(np.vstack(rows)))
        if per_model:
            matched.append(float(np.mean(per_model)))

    mean_lang_matched = float(np.mean(matched))
    mean_model = float(np.mean(w_model))
    return {
        "n_pairs_ranked": len(top),
        "W_across_languages": {"mean": float(np.mean(w_lang)), "n_models": len(w_lang),
                               "raters": len(languages)},
        "W_across_models": {"mean": mean_model, "n_languages": len(w_model),
                            "raters": len(subjects)},
        "W_across_languages_rater_matched": {
            "mean": mean_lang_matched,
            "ci": [float(np.percentile(matched, 2.5)), float(np.percentile(matched, 97.5))],
            "raters": k, "draws": SUBSAMPLE_DRAWS,
        },
        "friedman_p_across_languages_median": float(np.median(fried_lang)),
        "friedman_p_across_models_median": float(np.median(fried_model)),
        "favours": "model" if mean_lang_matched > mean_model else "language",
        "consistent_with_headline": bool(mean_lang_matched > mean_model),
    }


def main() -> int:
    rows, dropped = A.load_core()
    records = A.extract(rows)
    coh = json.loads((ROOT / "analysis_results.json").read_text(encoding="utf-8"))["coherence"]
    pooled = coh["pooled"]
    analysed = [r for r in records if r["prompt_id"] in pooled]

    counts: dict[str, int] = defaultdict(int)
    for r in analysed:
        for p in {p["pair_key"] for p in r["pairs"]}:
            counts[p] += 1
    top = [p for p, _ in sorted(counts.items(), key=lambda kv: -kv[1])[:TOP_PAIRS]]

    print("=" * 78)
    print("ROBUSTNESS — the two pre-registered alternative specifications")
    print("=" * 78)
    print(f"\nprimary construct {pooled} | {len(analysed):,} responses | top {len(top)} pairs")
    print("headline to be checked: MODEL explains more than LANGUAGE\n")

    print("-" * 78)
    print("A. logistic presence/absence, fitted PER PAIR as registered")
    print("   estimand: change in probability a given pair is mentioned at all")
    print("-" * 78)
    a = spec_a_gee(analysed, top)
    print(f"   {a['n_pairs_fitted']} pairs fitted, {a['n_observations']:,} pair-observations")
    print(f"   language : mean chi2/df {a['language']['mean_chi2_per_df']:7.2f}   "
          f"median SD {a['language']['median_sd_log_odds']:.3f} log-odds")
    print(f"   model    : mean chi2/df {a['subject']['mean_chi2_per_df']:7.2f}   "
          f"median SD {a['subject']['median_sd_log_odds']:.3f} log-odds")
    print(f"   per-pair verdicts: language dominates {a['pairs_where_language_dominates']}, "
          f"model dominates {a['pairs_where_model_dominates']}")
    print(f"   -> favours {a['favours'].upper()}"
          f"   {'CONSISTENT' if a['consistent_with_headline'] else 'DISAGREES'} with the headline")

    print("\n" + "-" * 78)
    print("B. Kendall W and Friedman, distribution-free")
    print("   estimand: concordance of whole rankings")
    print("-" * 78)
    b = spec_b_concordance(analysed, top)
    wl, wm, wmatched = (b["W_across_languages"], b["W_across_models"],
                        b["W_across_languages_rater_matched"])
    print(f"   W across LANGUAGES within a model : {wl['mean']:.4f}  "
          f"({wl['raters']} raters, averaged over {wl['n_models']} models)")
    print(f"   W across MODELS within a language : {wm['mean']:.4f}  "
          f"({wm['raters']} raters, averaged over {wm['n_languages']} languages)")
    print(f"   W is rater-count dependent, so languages subsampled to {wmatched['raters']}:")
    print(f"      {wmatched['mean']:.4f}  95% CI [{wmatched['ci'][0]:.4f}, {wmatched['ci'][1]:.4f}]"
          f"  ({wmatched['draws']} draws)")
    print(f"   higher W = raters agree more = that factor perturbs the ranking LESS")
    print(f"   -> favours {b['favours'].upper()}"
          f"   {'CONSISTENT' if b['consistent_with_headline'] else 'DISAGREES'} with the headline")

    print("\n" + "=" * 78)
    agree = [a["consistent_with_headline"], b["consistent_with_headline"]]
    print("DECISION RULE: the headline must be directionally consistent with the primary analysis")
    print("and at least one independent robustness specification.")
    print(f"\n   primary (RBO)        : model > language")
    print(f"   robustness A (GEE)   : {a['favours']} > the other")
    print(f"   robustness B (W)     : {b['favours']} > the other")
    print(f"\n   {sum(agree)}/2 robustness specifications agree with the primary analysis.")
    print(f"   VERDICT: the finding is {'ROBUST' if any(agree) else 'SPECIFICATION-DEPENDENT'}"
          f"{' and unanimous' if all(agree) else ''}.")

    out = ROOT / "robustness_results.json"
    out.write_text(json.dumps({"top_pairs": top, "spec_a_gee": a, "spec_b_concordance": b},
                              indent=2), encoding="utf-8")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
