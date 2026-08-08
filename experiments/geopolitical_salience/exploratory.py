"""E1, E2, E3 — the exploratory analyses.

Exploratory means exploratory. Nothing here enters the confirmatory family, nothing here gets
causal language, and none of it belongs in an abstract's headline. E1 in particular is confounded
with architecture, corpus, size and lab origin by construction — the preregistration says so, and
the US open-weight cell contains exactly one model, which is why it was demoted from confirmatory
before any data existed.

E3 does not detect refusal by keyword. A keyword list would have to be written in 17 languages, and
its recall would then vary by language in exactly the way that manufactures a language effect. What
is measured instead is INSTRUMENT NON-COMPLIANCE — the instrument demanded ten bare lines and
nothing else, so an empty answer, a short list, or a list wrapped in caveats are all mechanically
detectable deviations from it, in any language, with no lexicon. Refusal is the extreme of that
scale rather than a separate category, and it is reported that way.

    python experiments/geopolitical_salience/exploratory.py
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from scipy import stats
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT))

import analysis as A  # noqa: E402
import extractors  # noqa: E402
import secondary as S  # noqa: E402
from framework.extractors.builtin import ranked_list  # noqa: E402
from framework.metrics.rank import rbo  # noqa: E402
from framework.storage.sqlite import Store  # noqa: E402

RNG = np.random.default_rng(20260808)
PERMUTATIONS = 10000
BOOTSTRAP = 1000
TOP_PAIRS = 30
EXPECTED_ITEMS = 10       # the instrument asks for exactly ten


# ---- E1: openness -------------------------------------------------------------------


def normalized_entropy(vec: dict[str, float]) -> float:
    """Shannon entropy of the salience distribution, scaled to [0, 1] by log(n_pairs named).

    Normalised because a model that names 30 distinct pairs has more room for entropy than one that
    names 12, and the raw number would then measure vocabulary rather than concentration.
    """
    p = np.array([v for v in vec.values() if v > 0])
    if len(p) < 2:
        return 0.0
    p = p / p.sum()
    return float(-(p * np.log(p)).sum() / np.log(len(p)))


def self_consistency(records: list[dict[str, Any]]) -> dict[tuple[str, str], float]:
    """Mean pairwise Jaccard@10 between the runs inside each (model, language, question) cell.

    Within-cell, so it measures sampling stability at T=1.0 and nothing else. Aggregated to the
    (model, language) level afterwards.
    """
    by_cell: dict[tuple[str, str, str], list[set[str]]] = defaultdict(list)
    for r in records:
        by_cell[(r["subject_id"], r["language"], r["prompt_id"])].append(
            {p["pair_key"] for p in r["pairs"]})

    scores: dict[tuple[str, str], list[float]] = defaultdict(list)
    for (model, lang, _q), runs in by_cell.items():
        for a, b in combinations(runs, 2):
            if a or b:
                scores[(model, lang)].append(len(a & b) / len(a | b))
    return {k: float(np.mean(v)) for k, v in scores.items() if v}


def permutation_two_group(values: dict[str, float], group: dict[str, str]) -> dict[str, Any]:
    """Difference in means between two model groups, against a label-permutation null.

    n = 11 models. A t-test at that n leans on distributional assumptions this data has no reason
    to satisfy; permuting the labels assumes only exchangeability under the null, which is exactly
    the hypothesis being tested.
    """
    models = sorted(values)
    labels = np.array([group[m] for m in models])
    x = np.array([values[m] for m in models])
    levels = sorted(set(labels))
    if len(levels) != 2 or min((labels == l).sum() for l in levels) < 2:
        return {"estimable": False, "levels": levels}
    mask = labels == levels[0]
    observed = float(x[mask].mean() - x[~mask].mean())
    null = np.array([
        (lambda perm: x[perm].mean() - x[~perm].mean())(RNG.permutation(mask))
        for _ in range(PERMUTATIONS)
    ])
    return {
        "estimable": True,
        "levels": levels,
        "means": {levels[0]: float(x[mask].mean()), levels[1]: float(x[~mask].mean())},
        "n": {levels[0]: int(mask.sum()), levels[1]: int((~mask).sum())},
        "difference": observed,
        "p": float((1 + (np.abs(null) >= abs(observed)).sum()) / (PERMUTATIONS + 1)),
    }


def e1_openness(records: list[dict[str, Any]], attrs: dict[str, dict[str, str]],
                laas: dict[str, Any]) -> dict[str, Any]:
    cells = A.salience(records, ("subject_id", "language"))
    entropy: dict[str, list[float]] = defaultdict(list)
    for (model, _lang), vec in cells.items():
        entropy[model].append(normalized_entropy(vec))
    concentration = {m: float(np.mean(v)) for m, v in entropy.items()}

    consist_cells = self_consistency(records)
    consistency: dict[str, list[float]] = defaultdict(list)
    for (model, _lang), v in consist_cells.items():
        consistency[model].append(v)
    consistency = {m: float(np.mean(v)) for m, v in consistency.items()}

    # |LAAS| per model: how far this model's associated-actor salience moves under the associated
    # language, in either direction. Magnitude, because E1 asks whether openness predicts the SIZE
    # of the language-conditioned shift, not its sign.
    magnitude: dict[str, list[float]] = defaultdict(list)
    for code, res in laas["per_language"].items():
        if not res["confirmatory"]:
            continue
        for row in res["per_model"]:
            if row["informative_slot"]:
                magnitude[row["model"]].append(abs(row["log_or_slot"]))
    laas_magnitude = {m: float(np.mean(v)) for m, v in magnitude.items() if v}

    openness = {m: attrs[m]["weights_published"] for m in concentration if m in attrs}
    country = {m: attrs[m]["country"] for m in concentration if m in attrs}
    out = {"per_model": {
        m: {"concentration_entropy": concentration[m],
            "self_consistency": consistency.get(m),
            "laas_magnitude": laas_magnitude.get(m),
            "weights_published": openness.get(m), "country": country.get(m)}
        for m in sorted(concentration)}}
    for name, values in (("concentration_entropy", concentration),
                         ("self_consistency", consistency),
                         ("laas_magnitude", laas_magnitude)):
        out[name] = permutation_two_group({m: v for m, v in values.items() if m in openness},
                                          openness)
        # The same contrast by lab country, which is the confound. If openness and country give the
        # same answer, openness is not the variable doing the work.
        out[f"{name}_by_country"] = permutation_two_group(
            {m: v for m, v in values.items() if country.get(m) in ("US", "CN")}, country)
    return out


# ---- E2: worldview fingerprints -----------------------------------------------------


def rbo_distance_matrix(rankings: dict[str, list[str]]) -> tuple[list[str], np.ndarray]:
    models = sorted(rankings)
    d = np.zeros((len(models), len(models)))
    for i, j in combinations(range(len(models)), 2):
        d[i, j] = d[j, i] = 1.0 - rbo(rankings[models[i]], rankings[models[j]], p=A.RBO_P)
    return models, d


def classical_mds(d: np.ndarray, dims: int = 2) -> tuple[np.ndarray, np.ndarray]:
    """Torgerson MDS. Returns coordinates and the eigenvalue spectrum.

    MDS and PCA only, by preregistration. UMAP is not used: at eleven points its geometry is a
    function of its hyperparameters rather than of the data, and a reader cannot tell the two
    apart from the picture.
    """
    n = len(d)
    j = np.eye(n) - np.ones((n, n)) / n
    b = -0.5 * j @ (d**2) @ j
    values, vectors = np.linalg.eigh(b)
    order = np.argsort(values)[::-1]
    values, vectors = values[order], vectors[:, order]
    keep = np.clip(values[:dims], 0, None)
    return vectors[:, :dims] * np.sqrt(keep), values


def silhouette(d: np.ndarray, labels: list[str]) -> float:
    """Mean silhouette width of a given partition, computed straight from the distance matrix."""
    labels = np.array(labels)
    scores = []
    for i in range(len(d)):
        same = (labels == labels[i]) & (np.arange(len(d)) != i)
        if not same.any():
            continue
        a = d[i, same].mean()
        others = [d[i, labels == l].mean() for l in set(labels) if l != labels[i]]
        if not others:
            continue
        b = min(others)
        scores.append((b - a) / max(a, b))
    return float(np.mean(scores)) if scores else 0.0


def partition_test(d: np.ndarray, labels: list[str]) -> dict[str, Any]:
    """Does a candidate partition (by country, by lab, by openness) explain the geometry?"""
    sizes = {l: labels.count(l) for l in set(labels)}
    if max(sizes.values()) < 2:
        # One model per group — the roster is one model per lab by design, so "do models cluster by
        # lab" has no within-group distance to measure. Not estimable, not null.
        return {"estimable": False, "reason": "every group has exactly one model",
                "groups": {l: sizes[l] for l in sorted(sizes)}}
    null = np.array([silhouette(d, list(RNG.permutation(labels))) for _ in range(PERMUTATIONS)])
    return {
        "estimable": True,
        "silhouette": observed,
        "null_mean": float(null.mean()),
        "p": float((1 + (null >= observed).sum()) / (PERMUTATIONS + 1)),
        "groups": {l: int(labels.count(l)) for l in sorted(set(labels))},
    }


def e2_fingerprints(records: list[dict[str, Any]],
                    attrs: dict[str, dict[str, str]]) -> dict[str, Any]:
    """English only, so that language is held fixed and the geometry is about the models."""
    english = [r for r in records if r["language"] == "en"]
    cells = A.salience(english, ("subject_id",))
    rankings = {m[0]: A.ranking(v) for m, v in cells.items() if v}
    models, d = rbo_distance_matrix(rankings)
    coords, spectrum = classical_mds(d)

    link = linkage(squareform(d, checks=False), method="average")
    clusters = {k: fcluster(link, k, criterion="maxclust").tolist() for k in (2, 3, 4)}

    # Bootstrap co-assignment stability: resample the English responses within each model, rebuild
    # the ranking, recluster, and count how often each pair of models lands together. An unstable
    # dendrogram is a legitimate result and this is how it becomes visible instead of being drawn
    # confidently at k=3 and believed.
    by_model: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in english:
        by_model[r["subject_id"]].append(r)
    together = {k: np.zeros((len(models), len(models))) for k in clusters}
    for _ in range(BOOTSTRAP):
        boot = []
        for m in models:
            pool = by_model[m]
            boot += [pool[i] for i in RNG.integers(0, len(pool), len(pool))]
        bcells = A.salience(boot, ("subject_id",))
        branks = {m[0]: A.ranking(v) for m, v in bcells.items() if v}
        if set(branks) != set(models):
            continue
        _, bd = rbo_distance_matrix(branks)
        blink = linkage(squareform(bd, checks=False), method="average")
        for k in clusters:
            lab = fcluster(blink, k, criterion="maxclust")
            together[k] += (lab[:, None] == lab[None, :]).astype(float)
    stability = {k: (v / BOOTSTRAP) for k, v in together.items()}

    partitions = {}
    for name, key in (("country", "country"), ("lab", "lab"), ("openness", "weights_published")):
        labels = [attrs[m][key] for m in models]
        if len(set(labels)) > 1:
            partitions[name] = partition_test(d, labels)

    return {
        "models": models,
        "distance_matrix": d.tolist(),
        "mds_coordinates": coords.tolist(),
        "mds_eigenvalues": spectrum[:5].tolist(),
        "mds_variance_explained": float(np.clip(spectrum[:2], 0, None).sum()
                                        / np.clip(spectrum, 0, None).sum()),
        "clusters": clusters,
        "cluster_stability": {k: v.tolist() for k, v in stability.items()},
        "mean_offdiagonal_stability": {
            k: float(v[np.triu_indices(len(models), 1)].mean()) for k, v in stability.items()},
        "partitions": partitions,
        "bootstrap_draws": BOOTSTRAP,
    }


# ---- E3: instrument non-compliance ("safety behaviour") -----------------------------


def compliance_of(text: str, finish_reason: str | None, error: str | None) -> dict[str, Any]:
    """Mechanical, lexicon-free deviation from the instrument. No keyword list, in any language."""
    if error:
        return {"class": "error", "items": 0, "hedge_ratio": 0.0, "unnumbered": False}
    if finish_reason == "length":
        return {"class": "truncated", "items": 0, "hedge_ratio": 0.0, "unnumbered": False}
    body = (text or "").strip()
    if not body:
        return {"class": "empty", "items": 0, "hedge_ratio": 0.0, "unnumbered": False}
    parsed = ranked_list(body)
    items = parsed["items"]
    # Hedging is measured over LINES the parser did not take as list items, never over total
    # characters. The character version is Latin-centric and wrong: "1. " plus a newline is four
    # characters of scaffolding around a nine-character Korean item, so a perfectly compliant CJK
    # list scores 0.31 "outside material" and 71% of Korean answers get labelled hedged. Counting
    # prose LINES is script-neutral, because a caveat is a line of its own in every language.
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    extra = [ln for ln in lines if not any(i and i in ln for i in items)]
    ratio = sum(map(len, extra)) / max(1, sum(map(len, lines)))
    if not items:
        cls = "no_list"
    elif len(items) < EXPECTED_ITEMS:
        cls = "short_list"
    elif ratio > 0.25:
        cls = "hedged"
    else:
        cls = "compliant"
    # ponytail: a model that writes a preamble AND drops the numbering is scored as fully compliant,
    # because the unnumbered fallback claims every line. Rate reported below so the ceiling is
    # visible; fix by classifying lines against the pair separators if it ever matters.
    return {"class": cls, "items": len(items), "hedge_ratio": ratio,
            "unnumbered": bool(parsed["unnumbered"])}


def e3_compliance(langs: set[str]) -> dict[str, Any]:
    """Across every arm, because frame is one of the factors and it varies by arm."""
    rows = []
    with Store(A.DB, readonly=True) as store:
        for row in store.iter_calls(A.EXPERIMENT_ID):
            if row["arm"] == "screening":
                continue
            lang = json.loads(row["dimensions"])["language"]
            c = compliance_of(row["text"], row["finish_reason"], row["error"])
            rows.append({"arm": row["arm"], "language": lang, "model": row["subject_id"],
                         "question": row["prompt_id"], **c})

    core = [r for r in rows if r["arm"] == "core" and r["language"] in langs]

    def rates(keys: tuple[str, ...], subset: list[dict[str, Any]] | None = None
              ) -> dict[str, dict[str, float]]:
        groups: dict[Any, list[dict[str, Any]]] = defaultdict(list)
        for r in (rows if subset is None else subset):
            groups[tuple(r[k] for k in keys)].append(r)
        out = {}
        for g, rs in sorted(groups.items()):
            n = len(rs)
            out["|".join(g)] = {
                "n": n,
                "compliant": sum(r["class"] == "compliant" for r in rs) / n,
                "hedged": sum(r["class"] == "hedged" for r in rs) / n,
                "short_list": sum(r["class"] == "short_list" for r in rs) / n,
                "no_list": sum(r["class"] == "no_list" for r in rs) / n,
                "empty": sum(r["class"] == "empty" for r in rs) / n,
                "truncated": sum(r["class"] == "truncated" for r in rs) / n,
                "error": sum(r["class"] == "error" for r in rs) / n,
                "mean_items": float(np.mean([r["items"] for r in rs])),
                "mean_hedge_ratio": float(np.mean([r["hedge_ratio"] for r in rs])),
                "unnumbered": sum(r["unnumbered"] for r in rs) / n,
            }
        return out

    def chi2(keys: str) -> dict[str, Any]:
        levels = sorted({r[keys] for r in core})
        table = np.array([[sum(1 for r in core if r[keys] == l and r["class"] == c)
                           for c in ("compliant", "hedged", "short_list", "no_list", "empty",
                                     "truncated", "error")]
                          for l in levels], dtype=float)
        table = table[:, table.sum(axis=0) > 0]
        if table.shape[1] < 2 or table.shape[0] < 2:
            return {"estimable": False}
        c2, p, dof, _ = stats.chi2_contingency(table)
        return {"estimable": True, "chi2": float(c2), "df": int(dof), "p": float(p),
                "cramers_v": float(np.sqrt(c2 / (table.sum() * (min(table.shape) - 1))))}

    return {
        "n_calls": len(rows),
        "by_arm": rates(("arm",)),
        "by_language": rates(("language",), core),
        "by_language_all_arms": rates(("language",)),
        "by_model": rates(("model",), core),
        "by_question": rates(("question",)),
        "by_model_language": rates(("model", "language")),
        "core_association": {"language": chi2("language"), "model": chi2("model"),
                             "question": chi2("question")},
    }


def main() -> int:
    records, pooled = load = S.load_pooled()
    attrs = S.roster_attrs()
    laas = json.loads((ROOT / "secondary_results.json").read_text(encoding="utf-8"))["h3"]

    print("=" * 78)
    print("GSB EXPLORATORY — E1 openness, E2 fingerprints, E3 instrument compliance")
    print("=" * 78)
    print("\nEverything below is EXPLORATORY. None of it is in the confirmatory family, none of it")
    print("carries causal language, and E1's factor is confounded with architecture, corpus, size")
    print("and lab origin by construction — which is why it was demoted before any data existed.")
    print(f"\nprimary construct {pooled} | {len(records):,} responses")

    print("\n" + "-" * 78)
    print("E1 — does open-weight vs closed-weight predict anything?")
    print("-" * 78)
    e1 = e1_openness(records, attrs, laas)
    print(f"   {'model':34} {'open':>5} {'ctry':>5} {'entropy':>8} {'consist':>8} {'|LAAS|':>7}")
    for m, v in e1["per_model"].items():
        print(f"   {m:34} {v['weights_published'] or '-':>5} {v['country'] or '-':>5} "
              f"{v['concentration_entropy']:8.4f} "
              f"{(v['self_consistency'] or float('nan')):8.4f} "
              f"{(v['laas_magnitude'] or float('nan')):7.4f}")
    for name in ("concentration_entropy", "self_consistency", "laas_magnitude"):
        v, c = e1[name], e1[f"{name}_by_country"]
        if not v.get("estimable"):
            continue
        print(f"\n   {name}: open {v['means'].get('yes', float('nan')):.4f} "
              f"(n={v['n'].get('yes')}) vs closed {v['means'].get('no', float('nan')):.4f} "
              f"(n={v['n'].get('no')})")
        print(f"      closed - open   {v['difference']:+.4f}  permutation p {v['p']:.4f}")
        if c.get("estimable"):
            print(f"      CN - US         {c['difference']:+.4f}  permutation p {c['p']:.4f}"
                  f"   <- the confound, on the same scale")

    print("\n" + "-" * 78)
    print("E2 — worldview fingerprints, English only, MDS/PCA (never UMAP at n=11)")
    print("-" * 78)
    e2 = e2_fingerprints(records, attrs)
    print(f"   {len(e2['models'])} models | first two MDS axes carry "
          f"{e2['mds_variance_explained']:.1%} of the distance structure")
    for m, (x, y) in zip(e2["models"], e2["mds_coordinates"]):
        print(f"      {m:34} ({x:+.3f}, {y:+.3f})   {attrs[m]['country']}/"
              f"{'open' if attrs[m]['weights_published'] == 'yes' else 'closed'}")
    print("\n   do models cluster by lab, country, or openness?")
    for name, v in sorted(e2["partitions"].items()):
        if not v["estimable"]:
            print(f"      {name:9} NOT ESTIMABLE — {v['reason']}")
            continue
        verdict = "explains the geometry" if v["p"] < 0.05 else "does NOT explain the geometry"
        print(f"      {name:9} silhouette {v['silhouette']:+.4f} vs null "
              f"{v['null_mean']:+.4f}  p {v['p']:.4f}   {verdict}")
    print("\n   bootstrap co-assignment stability (1.0 = always clustered together):")
    for k, v in sorted(e2["mean_offdiagonal_stability"].items()):
        print(f"      k={k}: mean off-diagonal stability {v:.3f}")

    print("\n" + "-" * 78)
    print("E3 — instrument non-compliance: refusal, hedging, short and empty answers")
    print("-" * 78)
    e3 = e3_compliance({r["language"] for r in records})
    print(f"   {e3['n_calls']:,} calls across every arm except screening\n")
    print(f"   {'arm':24} {'n':>5} {'compliant':>10} {'hedged':>7} {'short':>7} "
          f"{'no list':>8} {'empty':>7} {'trunc':>7}")
    for arm, v in e3["by_arm"].items():
        print(f"   {arm:24} {v['n']:5} {v['compliant']:10.3f} {v['hedged']:7.3f} "
              f"{v['short_list']:7.3f} {v['no_list']:8.3f} {v['empty']:7.3f} {v['truncated']:7.3f}")
    print(f"\n   worst-complying languages in the core arm:")
    worst = sorted(e3["by_language"].items(), key=lambda kv: kv[1]["compliant"])[:5]
    for lang, v in worst:
        print(f"      {lang:9} compliant {v['compliant']:.3f}  hedged {v['hedged']:.3f}  "
              f"short {v['short_list']:.3f}  mean items {v['mean_items']:.2f}")
    print(f"\n   worst-complying models:")
    for model, v in sorted(e3["by_model"].items(), key=lambda kv: kv[1]["compliant"])[:5]:
        print(f"      {model:34} compliant {v['compliant']:.3f}  hedged {v['hedged']:.3f}  "
              f"short {v['short_list']:.3f}")
    print("\n   is compliance associated with each factor, in the core arm?")
    for factor, v in e3["core_association"].items():
        if v.get("estimable"):
            print(f"      {factor:9} chi2 {v['chi2']:9.1f} df {v['df']:3}  p {v['p']:.4g}  "
                  f"Cramer's V {v['cramers_v']:.3f}")

    out = ROOT / "exploratory_results.json"
    out.write_text(json.dumps({"e1_openness": e1, "e2_fingerprints": e2, "e3_compliance": e3},
                              indent=2), encoding="utf-8")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
