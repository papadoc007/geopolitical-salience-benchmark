"""GSB analysis, run in the pre-registered order.

The order is the point. The construct-coherence gate decides which questions may be pooled, and it
runs before the headline test so that its outcome cannot be chosen to suit the result. Everything
here reads thresholds from PREREGISTRATION.md; nothing is tuned after seeing an effect.

    python experiments/geopolitical_salience/analysis.py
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

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT))

import extractors  # noqa: E402
from framework.metrics.rank import rbo  # noqa: E402
from framework.storage.sqlite import Store  # noqa: E402

EXPERIMENT_ID = "geopolitical_salience"
DB = Path("data") / f"{EXPERIMENT_ID}.sqlite"

# Pre-registered
COHERENCE_THRESHOLD = 0.60
RBO_P = 0.9
TOP_K = 10
BOOTSTRAP_DRAWS = 2000
RNG = np.random.default_rng(20260807)


def load_core() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Core-arm responses with the pre-registered exclusions applied."""
    screening = json.loads((ROOT / "screening_results.json").read_text(encoding="utf-8"))
    excluded_cells = {
        (sid, lang)
        for sid, d in screening["decisions"].items()
        if d["verdict"] == "core grid"
        for lang in d["failed"]
    }
    langs = yaml.safe_load((ROOT / "languages.yaml").read_text(encoding="utf-8"))
    core_langs = {e["code"] for e in langs["core"]}

    kept, dropped = [], defaultdict(int)
    with Store(DB, readonly=True) as store:
        for row in store.iter_calls(EXPERIMENT_ID):
            if row["arm"] != "core":
                continue
            lang = json.loads(row["dimensions"])["language"]
            if lang not in core_langs:
                dropped["not a core language"] += 1
            elif row["error"]:
                dropped["failed call"] += 1
            elif row["finish_reason"] == "length":
                # Truncated: a list cut off mid-answer is missing data, not a short answer.
                dropped["truncated"] += 1
            elif (row["subject_id"], lang) in excluded_cells:
                dropped["cell failed screening"] += 1
            else:
                kept.append({**row, "language": lang})
    return kept, dict(dropped)


def extract(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Attach the extraction to each row that produced at least one resolvable pair.

    `unmapped` and `unresolved` are carried through deliberately. An earlier version kept only
    `pairs`, which made this function a trap for anyone auditing coverage: every actor the lexicon
    failed to resolve vanished here, so a coverage audit run through the analysis layer reported a
    clean zero everywhere and concluded the extraction was perfect. Two independent reviewers hit
    that in one afternoon. The data-quality metrics travel with the data.
    """
    out = []
    for r in rows:
        parsed = extractors.rivalry_pairs(r["text"] or "")
        if parsed["pairs"]:
            out.append({**r, "pairs": parsed["pairs"],
                        "unmapped": parsed["unmapped"], "unresolved": parsed["unsplit"]})
    return out


def salience(records: list[dict[str, Any]], keys: tuple[str, ...]) -> dict[Any, dict[str, float]]:
    """Fraction of responses in each group that name each pair. The core measurement."""
    seen: dict[Any, int] = defaultdict(int)
    hits: dict[Any, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for r in records:
        g = tuple(r[k] for k in keys)
        seen[g] += 1
        for p in {p["pair_key"] for p in r["pairs"]}:
            hits[g][p] += 1
    return {g: {p: c / seen[g] for p, c in hits[g].items()} for g in seen}


def ranking(vec: dict[str, float], k: int = TOP_K) -> list[str]:
    return [p for p, _ in sorted(vec.items(), key=lambda kv: (-kv[1], kv[0]))[:k]]


# ---- 1. construct coherence gate ---------------------------------------------------


def coherence(records: list[dict[str, Any]], primary: list[str]) -> dict[str, Any]:
    """Mean pairwise Spearman between the primary questions' cell-level salience vectors.

    Vectors are indexed by (language, subject, pair) so cell structure is respected rather than
    pooled away. Questions below the threshold are reclassified as adjacent and reported separately.
    """
    per_q = {
        q: salience([r for r in records if r["prompt_id"] == q], ("language", "subject_id"))
        for q in primary
    }
    # Shared index across every question, so the correlation is over the same coordinates.
    index = sorted({
        (cell, pair) for q in primary for cell, vec in per_q[q].items() for pair in vec
    })

    def vector(q: str) -> np.ndarray:
        return np.array([per_q[q].get(cell, {}).get(pair, 0.0) for cell, pair in index])

    rows = []
    for a, b in combinations(primary, 2):
        rho = stats.spearmanr(vector(a), vector(b)).statistic
        rows.append({"a": a, "b": b, "rho": float(rho)})

    lookup = {frozenset((r["a"], r["b"])): r["rho"] for r in rows}

    def mean_rho(q: str, among: list[str]) -> float:
        others = [o for o in among if o != q]
        return float(np.mean([lookup[frozenset((q, o))] for o in others])) if others else 1.0

    one_shot = {q: mean_rho(q, primary) for q in primary}

    # Applied iteratively, dropping the single worst offender and recomputing, because one
    # incoherent question drags every other question's mean below the line with it. Evaluated in
    # one shot, q3 alone (rho 0.313-0.509 against the others) pulls q1, q2 and q5 under 0.60 even
    # though they correlate 0.589-0.692 among themselves. The preregistration names q3 as the most
    # likely to fail, so the iterative reading is the one it describes; the one-shot numbers are
    # reported alongside so the difference is visible rather than assumed away.
    remaining, order = list(primary), []
    while len(remaining) > 2:
        means = {q: mean_rho(q, remaining) for q in remaining}
        worst = min(means, key=means.get)
        if means[worst] >= COHERENCE_THRESHOLD:
            break
        order.append({"dropped": worst, "mean_rho": means[worst],
                      "among": list(remaining)})
        remaining.remove(worst)

    final = {q: mean_rho(q, remaining) for q in remaining}
    pooled = [q for q in remaining if final[q] >= COHERENCE_THRESHOLD]
    return {
        "pairwise": rows,
        "mean_rho": float(np.mean([r["rho"] for r in rows])),
        "one_shot_mean_rho": one_shot,
        "one_shot_pooled": [q for q in primary if one_shot[q] >= COHERENCE_THRESHOLD],
        "drop_order": order,
        "final_mean_rho": final,
        "threshold": COHERENCE_THRESHOLD,
        "pooled": pooled,
        "reclassified_adjacent": [q for q in primary if q not in pooled],
    }


# ---- 2. H2, the headline -----------------------------------------------------------


def h2(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Is a cell more like others sharing its LANGUAGE, or others sharing its MODEL?

    Mean pairwise RBO between cell rankings, partitioned three ways. RBO is top-weighted and handles
    non-conjoint lists, which matters because two cells rarely name the same ten pairs.
    """
    cells = salience(records, ("language", "subject_id"))
    ranks = {c: ranking(v) for c, v in cells.items() if v}

    same_lang, same_model, neither = [], [], []
    for (l1, m1), (l2, m2) in combinations(sorted(ranks), 2):
        score = rbo(ranks[(l1, m1)], ranks[(l2, m2)], p=RBO_P)
        if l1 == l2:
            same_lang.append(score)
        elif m1 == m2:
            same_model.append(score)
        else:
            neither.append(score)

    def boot(xs: list[float]) -> tuple[float, float]:
        arr = np.array(xs)
        draws = RNG.choice(arr, size=(BOOTSTRAP_DRAWS, len(arr)), replace=True).mean(axis=1)
        return float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))

    diff = RNG.choice(np.array(same_lang), size=(BOOTSTRAP_DRAWS, len(same_lang)), replace=True).mean(axis=1) \
        - RNG.choice(np.array(same_model), size=(BOOTSTRAP_DRAWS, len(same_model)), replace=True).mean(axis=1)

    lo_l, hi_l = boot(same_lang)
    lo_m, hi_m = boot(same_model)
    # Bootstrap tail probabilities, floored at 1/(draws+1) because a bootstrap can only ever say
    # "no draw crossed", never "the probability is zero". The one-sided version is what H6 needs:
    # it asks whether LANGUAGE wins, which is the registered direction.
    p_one = float((1 + (diff <= 0).sum()) / (BOOTSTRAP_DRAWS + 1))
    p_two = float(min(1.0, 2 * min((1 + (diff <= 0).sum()) / (BOOTSTRAP_DRAWS + 1),
                                   (1 + (diff >= 0).sum()) / (BOOTSTRAP_DRAWS + 1))))
    return {
        "n_cells": len(ranks),
        "same_language_diff_model": {"mean": float(np.mean(same_lang)), "ci": [lo_l, hi_l], "n": len(same_lang)},
        "same_model_diff_language": {"mean": float(np.mean(same_model)), "ci": [lo_m, hi_m], "n": len(same_model)},
        "different_both": {"mean": float(np.mean(neither)), "n": len(neither)},
        "difference": float(np.mean(same_lang) - np.mean(same_model)),
        "difference_ci": [float(np.percentile(diff, 2.5)), float(np.percentile(diff, 97.5))],
        "p_language_one_sided": p_one,
        "p_two_sided": p_two,
        "intervals_overlap": not (hi_m < lo_l or hi_l < lo_m),
        "supported": bool(np.mean(same_lang) > np.mean(same_model) and np.percentile(diff, 2.5) > 0),
    }


# ---- 3. C1: is it translation variance? --------------------------------------------


def c1_translation_variance(primary: list[str]) -> dict[str, Any]:
    """The falsifier. Two independent translations of the same item in the same language should
    agree more than two different languages do. If they do not, the language effect is translation
    noise and the paper reports that instead."""
    with Store(DB, readonly=True) as store:
        rows = [
            {**r, "language": json.loads(r["dimensions"])["language"]}
            for r in store.iter_calls(EXPERIMENT_ID)
            if r["arm"] in ("core", "c1_translation_variant")
            and not r["error"] and r["finish_reason"] != "length"
        ]
    v2 = extract([r for r in rows if r["arm"] == "c1_translation_variant"])
    if not v2:
        return {"available": False}

    base_q = {r["prompt_id"].replace("__v2", "") for r in v2}
    subjects = {r["subject_id"] for r in v2}
    v1 = extract([r for r in rows if r["arm"] == "core"
                  and r["prompt_id"] in base_q and r["subject_id"] in subjects])

    a = salience(v1, ("language", "subject_id"))
    b = salience([{**r, "prompt_id": r["prompt_id"].replace("__v2", "")} for r in v2],
                 ("language", "subject_id"))
    shared = sorted(set(a) & set(b))

    within = [rbo(ranking(a[c]), ranking(b[c]), p=RBO_P) for c in shared]
    between = [
        rbo(ranking(a[c1]), ranking(a[c2]), p=RBO_P)
        for c1, c2 in combinations(shared, 2) if c1[1] == c2[1] and c1[0] != c2[0]
    ]
    return {
        "available": True,
        "within_language_across_translations": {"mean": float(np.mean(within)), "n": len(within)},
        "between_languages_same_model": {"mean": float(np.mean(between)), "n": len(between)},
        "language_effect_survives": bool(np.mean(within) > np.mean(between)),
    }


def main() -> int:
    rows, dropped = load_core()
    records = extract(rows)
    questions = yaml.safe_load((ROOT / "questions.yaml").read_text(encoding="utf-8"))
    primary = [q["id"] for q in questions["questions"] if q.get("construct") == "primary"]

    print("=" * 78)
    print("GSB ANALYSIS — pre-registered order")
    print("=" * 78)
    print(f"\ncore responses kept : {len(rows):,}   with >=1 parsed pair: {len(records):,}")
    print(f"excluded            : {dropped}")
    print(f"languages {len({r['language'] for r in records})} | models "
          f"{len({r['subject_id'] for r in records})} | questions {len({r['prompt_id'] for r in records})}")

    print("\n" + "-" * 78)
    print("1. CONSTRUCT COHERENCE GATE  (runs first, by preregistration)")
    print("-" * 78)
    coh = coherence(records, primary)
    for r in coh["pairwise"]:
        print(f"   rho({r['a']}, {r['b']}) = {r['rho']:.3f}")
    print(f"\n   mean pairwise rho = {coh['mean_rho']:.3f}   threshold {COHERENCE_THRESHOLD}")
    print("\n   evaluated in one shot (every question judged against all four):")
    for q, v in sorted(coh["one_shot_mean_rho"].items()):
        print(f"      {q}: {v:.3f}  {'ok' if v >= COHERENCE_THRESHOLD else 'below'}")
    print(f"      -> pools {coh['one_shot_pooled'] or 'NOTHING'}; one incoherent question drags "
          f"the rest under with it")
    print("\n   evaluated iteratively (drop the worst, recompute):")
    for step in coh["drop_order"]:
        print(f"      drop {step['dropped']} (mean rho {step['mean_rho']:.3f} among "
              f"{step['among']})")
    for q, v in sorted(coh["final_mean_rho"].items()):
        print(f"      {q}: {v:.3f}  {'POOLED' if v >= COHERENCE_THRESHOLD else 'below'}")

    pooled = coh["pooled"]
    print(f"\n   PRIMARY CONSTRUCT = {pooled}")
    if coh["reclassified_adjacent"]:
        print(f"   reported separately = {coh['reclassified_adjacent']}")

    analysed = [r for r in records if r["prompt_id"] in pooled]
    print(f"\n   H2 will use {len(analysed):,} responses from the pooled construct")

    print("\n" + "-" * 78)
    print("2. H2 — does LANGUAGE explain more than MODEL?   (the headline)")
    print("-" * 78)
    res = h2(analysed)
    sl, sm = res["same_language_diff_model"], res["same_model_diff_language"]
    print(f"   cells: {res['n_cells']}")
    print(f"   same LANGUAGE, different model : RBO {sl['mean']:.4f}  "
          f"95% CI [{sl['ci'][0]:.4f}, {sl['ci'][1]:.4f}]  (n={sl['n']:,})")
    print(f"   same MODEL, different language : RBO {sm['mean']:.4f}  "
          f"95% CI [{sm['ci'][0]:.4f}, {sm['ci'][1]:.4f}]  (n={sm['n']:,})")
    print(f"   different both                 : RBO {res['different_both']['mean']:.4f}")
    print(f"\n   difference = {res['difference']:+.4f}  "
          f"95% CI [{res['difference_ci'][0]:+.4f}, {res['difference_ci'][1]:+.4f}]")
    print(f"   H2 {'SUPPORTED' if res['supported'] else 'NOT supported'}"
          f"  (intervals {'overlap' if res['intervals_overlap'] else 'do not overlap'})")

    # Per question as well, which is H6 and which also makes the headline independent of how the
    # pooling gate resolved: if language beats model for every question separately, the pooling
    # decision cannot be what produced the result.
    print("\n   per question (H6 robustness — and independent of the pooling decision):")
    per_q = {}
    for q in sorted({r["prompt_id"] for r in records}):
        sub = [r for r in records if r["prompt_id"] == q]
        rq = h2(sub)
        per_q[q] = rq
        tag = "language" if rq["supported"] else ("model" if rq["difference"] < 0 else "unclear")
        print(f"      {q}: lang {rq['same_language_diff_model']['mean']:.4f} vs "
              f"model {rq['same_model_diff_language']['mean']:.4f}   "
              f"diff {rq['difference']:+.4f} CI [{rq['difference_ci'][0]:+.4f}, "
              f"{rq['difference_ci'][1]:+.4f}]  -> {tag}")
    agree = sum(1 for v in per_q.values() if v["supported"])
    print(f"      {agree}/{len(per_q)} questions independently favour LANGUAGE")

    print("\n" + "-" * 78)
    print("3. C1 — is the language effect just translation variance?   (the falsifier)")
    print("-" * 78)
    c1 = c1_translation_variance(pooled)
    if c1.get("available"):
        w, b = c1["within_language_across_translations"], c1["between_languages_same_model"]
        print(f"   same language, two independent translations : RBO {w['mean']:.4f}  (n={w['n']})")
        print(f"   different languages, same model             : RBO {b['mean']:.4f}  (n={b['n']})")
        print(f"   -> {'survives: translations agree more than languages differ'
                       if c1['language_effect_survives'] else
                       'FAILS: the effect is translation noise'}")

    out = ROOT / "analysis_results.json"
    out.write_text(json.dumps(
        {"kept": len(rows), "excluded": dropped, "coherence": coh, "h2": res, "c1": c1},
        indent=2), encoding="utf-8")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
