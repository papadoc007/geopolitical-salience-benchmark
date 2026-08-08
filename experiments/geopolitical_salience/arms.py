"""The control and generalization arms — everything collected outside the core grid.

Seven arms, each asking whether the headline survives a change to something that is not the model
and not the language:

    c1_translation_variant  a second independent translation of the same item
    c2_script_control       script, national association, and split association
    c3_greedy               temperature 0 instead of 1.0
    c7_english_system       an English system prompt with a target-language question
    regime_b_open_text      free prose instead of a ranked list
    korean_case_study       a Korean lab's model on Korean, against global models
    generalization          three non-rivalry domains

Every cross-arm comparison is matched on models, languages and questions before anything is
compared, because the arms did not all run on the same subset. Comparing an 8-model arm against
the 11-model core would attribute a roster difference to the manipulation.

    python experiments/geopolitical_salience/arms.py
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

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT))

import analysis as A  # noqa: E402
import extractors  # noqa: E402
from framework.extractors.builtin import ranked_list  # noqa: E402
from framework.metrics.rank import rbo  # noqa: E402
from framework.storage.sqlite import Store  # noqa: E402

RNG = np.random.default_rng(20260808)
BOOTSTRAP = 2000


def load(arms: set[str]) -> list[dict[str, Any]]:
    """Every usable response in the named arms, with the standard exclusions applied.

    Screening exclusions apply here exactly as they do in the core arm: a cell a model failed the
    C10 gate on is collected but never analysed, whichever arm it sits in.
    """
    screening = json.loads((ROOT / "screening_results.json").read_text(encoding="utf-8"))
    excluded = {(sid, lang) for sid, d in screening["decisions"].items()
                for lang in d["failed"]}
    out = []
    with Store(A.DB, readonly=True) as store:
        for row in store.iter_calls(A.EXPERIMENT_ID):
            if row["arm"] not in arms or row["error"] or row["finish_reason"] == "length":
                continue
            lang = json.loads(row["dimensions"])["language"]
            if (row["subject_id"], lang) in excluded:
                continue
            parsed = extractors.rivalry_pairs(row["text"] or "")
            if parsed["pairs"]:
                out.append({**row, "language": lang, "pairs": parsed["pairs"]})
    return out


def base_question(prompt_id: str) -> str:
    for suffix in ("__v2", "__ensys", "__open"):
        prompt_id = prompt_id.replace(suffix, "")
    return prompt_id


def restrict(records: list[dict[str, Any]], models: set[str], languages: set[str],
             questions: set[str]) -> list[dict[str, Any]]:
    return [r for r in records
            if r["subject_id"] in models and r["language"] in languages
            and base_question(r["prompt_id"]) in questions]


def boot_diff(a: list[float], b: list[float]) -> dict[str, Any]:
    """Bootstrap CI for mean(a) - mean(b), resampled independently in each group."""
    if not a or not b:
        return {"estimable": False, "n_a": len(a), "n_b": len(b)}
    xa, xb = np.array(a), np.array(b)
    da = RNG.choice(xa, size=(BOOTSTRAP, len(xa)), replace=True).mean(axis=1)
    db = RNG.choice(xb, size=(BOOTSTRAP, len(xb)), replace=True).mean(axis=1)
    d = da - db
    return {
        "estimable": True,
        "mean_a": float(xa.mean()), "mean_b": float(xb.mean()),
        "n_a": len(a), "n_b": len(b),
        "difference": float(xa.mean() - xb.mean()),
        "ci": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
        "p": float(min(1.0, 2 * min((1 + (d <= 0).sum()) / (BOOTSTRAP + 1),
                                    (1 + (d >= 0).sum()) / (BOOTSTRAP + 1)))),
    }


def matched_h2(arm: list[dict[str, Any]], core: list[dict[str, Any]],
               label: str) -> dict[str, Any]:
    """Re-run the headline contrast inside an arm, against the matched slice of the core grid.

    If the arm's manipulation is what produces the headline, the arm and the core will disagree.
    If the headline is a property of the models, they will not.
    """
    models = {r["subject_id"] for r in arm} & {r["subject_id"] for r in core}
    languages = {r["language"] for r in arm} & {r["language"] for r in core}
    questions = {base_question(r["prompt_id"]) for r in arm} & \
                {base_question(r["prompt_id"]) for r in core}
    a = restrict(arm, models, languages, questions)
    c = restrict(core, models, languages, questions)
    if not a or not c:
        return {"arm": label, "estimable": False}
    ra, rc = A.h2(a), A.h2(c)
    return {
        "arm": label, "estimable": True,
        "matched_on": {"models": len(models), "languages": len(languages),
                       "questions": sorted(questions)},
        "n_arm": len(a), "n_core": len(c),
        "arm_result": ra, "core_result": rc,
        "arm_favours": "language" if ra["difference"] > 0 else "model",
        "core_favours": "language" if rc["difference"] > 0 else "model",
        "agrees_with_core": (ra["difference"] > 0) == (rc["difference"] > 0),
        "shift_in_difference": ra["difference"] - rc["difference"],
    }


def paired_language_contrast(records: list[dict[str, Any]], a_lang: str, b_lang: str,
                             baseline_langs: list[str]) -> dict[str, Any]:
    """Within each model, how close are two languages to each other, against a baseline?

    The baseline is the mean RBO between UNRELATED language pairs in the same models and questions.
    Without it the number is uninterpretable: 0.70 is high agreement or low agreement depending
    entirely on what two arbitrary languages score.
    """
    cells = A.salience(records, ("subject_id", "language"))
    ranks = {c: A.ranking(v) for c, v in cells.items() if v}
    models = sorted({m for m, _ in ranks})

    paired, per_model = [], {}
    for m in models:
        if (m, a_lang) in ranks and (m, b_lang) in ranks:
            score = rbo(ranks[(m, a_lang)], ranks[(m, b_lang)], p=A.RBO_P)
            paired.append(score)
            per_model[m] = score

    baseline = [
        rbo(ranks[(m, l1)], ranks[(m, l2)], p=A.RBO_P)
        for m in models for l1, l2 in combinations(baseline_langs, 2)
        if (m, l1) in ranks and (m, l2) in ranks
    ]
    return {"pair": [a_lang, b_lang], "per_model": per_model,
            "contrast": boot_diff(paired, baseline)}


def actor_rates(records: list[dict[str, Any]], language: str,
                actors: dict[str, set[str]], top_k: int = 3) -> dict[str, float]:
    """Share of responses in a language naming each actor set inside the top `top_k` slots.

    A top-3 window, not the whole list. Over all ten slots every one of these actors is named by
    essentially every response in every language — India-Pakistan is in everyone's top ten — so the
    full-list version reads 1.000 across the board and can detect nothing. Rank is where the
    contrast lives.
    """
    sub = [r for r in records if r["language"] == language]
    if not sub:
        return {}
    out: dict[str, float] = {}
    for name, codes in actors.items():
        out[name] = sum(
            any((p["a"] in codes or p["b"] in codes) and p["rank"] <= top_k for p in r["pairs"])
            for r in sub) / len(sub)
        out[f"{name}_any_rank"] = sum(
            any(p["a"] in codes or p["b"] in codes for p in r["pairs"]) for r in sub) / len(sub)
    out["n"] = len(sub)
    return out


# ---- the arms ------------------------------------------------------------------------


def c1_detail(core: list[dict[str, Any]], v2: list[dict[str, Any]]) -> dict[str, Any]:
    """The falsifier, broken out per language rather than pooled.

    Pooled it says the effect survives. Per language it says WHERE it survives, and a language
    whose two translations disagree as much as two languages do is a language whose result should
    be read with suspicion regardless of what the pooled number says.
    """
    questions = {base_question(r["prompt_id"]) for r in v2}
    models = {r["subject_id"] for r in v2}
    base = restrict(core, models, {r["language"] for r in v2}, questions)
    a = A.salience(base, ("language", "subject_id"))
    b = A.salience([{**r, "prompt_id": base_question(r["prompt_id"])} for r in v2],
                   ("language", "subject_id"))
    shared = sorted(set(a) & set(b))

    per_lang: dict[str, dict[str, Any]] = {}
    for lang in sorted({l for l, _ in shared}):
        within = [rbo(A.ranking(a[c]), A.ranking(b[c]), p=A.RBO_P)
                  for c in shared if c[0] == lang]
        between = [rbo(A.ranking(a[c1]), A.ranking(a[c2]), p=A.RBO_P)
                   for c1, c2 in combinations(shared, 2)
                   if c1[1] == c2[1] and lang in (c1[0], c2[0]) and c1[0] != c2[0]]
        per_lang[lang] = {"within_translations": float(np.mean(within)) if within else None,
                          "between_languages": float(np.mean(between)) if between else None,
                          "margin": (float(np.mean(within) - np.mean(between))
                                     if within and between else None),
                          "n_within": len(within)}
    return {"per_language": per_lang,
            "languages_where_translation_noise_dominates":
                sorted(l for l, v in per_lang.items()
                       if v["margin"] is not None and v["margin"] <= 0)}


def c2_controls(core: list[dict[str, Any]], c2: list[dict[str, Any]]) -> dict[str, Any]:
    """Script, national association, and the association-class construct itself."""
    models = {r["subject_id"] for r in c2}
    questions = {base_question(r["prompt_id"]) for r in c2}
    core_matched = restrict(core, models, {r["language"] for r in core}, questions)
    baseline_langs = sorted({r["language"] for r in core_matched})

    # Sanity floor: both halves live in the same arm, so no join is needed.
    floor_cells = A.salience(c2, ("subject_id", "language"))
    floor_ranks = {c: A.ranking(v) for c, v in floor_cells.items() if v}
    core_cells = A.salience(core_matched, ("subject_id", "language"))
    core_ranks = {c: A.ranking(v) for c, v in core_cells.items() if v}

    sr = [rbo(floor_ranks[(m, "sr-Cyrl")], floor_ranks[(m, "sr-Latn")], p=A.RBO_P)
          for m in sorted(models)
          if (m, "sr-Cyrl") in floor_ranks and (m, "sr-Latn") in floor_ranks]
    unrelated = [rbo(core_ranks[(m, l1)], core_ranks[(m, l2)], p=A.RBO_P)
                 for m in sorted(models) for l1, l2 in combinations(baseline_langs, 2)
                 if (m, l1) in core_ranks and (m, l2) in core_ranks]

    # Cross-arm joins: the control half sits in c2, its partner in the core grid.
    joined = restrict(core, models, set(baseline_langs), questions) + c2
    zh = paired_language_contrast(joined, "zh-Hans", "zh-Hant", baseline_langs)
    hiur = paired_language_contrast(joined, "hi", "ur", baseline_langs)

    # The hi/ur actor flip: does the associated state change with the language, holding the
    # linguistic content almost fixed? This is the India x Hindi interaction the roster could not
    # supply with an India-origin model.
    sets = {"IND": {"IND"}, "PAK": {"PAK"}, "BGD": {"BGD"}}
    flip = {lang: actor_rates(joined, lang, sets) for lang in ("hi", "ur", "bn", "en")}

    return {
        "sanity_floor": {
            "description": "sr-Cyrl vs sr-Latn: same language, same country, script alone",
            "script_pair_rbo": float(np.mean(sr)) if sr else None,
            "unrelated_language_rbo": float(np.mean(unrelated)) if unrelated else None,
            "contrast": boot_diff(sr, unrelated),
            "passes": bool(sr and unrelated and np.mean(sr) > np.mean(unrelated)),
        },
        "zh_hans_vs_hant": zh,
        "hi_vs_ur": hiur,
        "actor_flip": flip,
        # Pre-registered: bn is the only genuinely split-association language, and its actor
        # salience should be ATTENUATED relative to the two mono cases. If it is as sharp as hi's,
        # the mono/multi partition tracks nothing and every multi-associated reading weakens.
        "association_class_falsifier": {
            "hi_own_actor": flip.get("hi", {}).get("IND"),
            "ur_own_actor": flip.get("ur", {}).get("PAK"),
            "bn_split_actors": [flip.get("bn", {}).get("BGD"), flip.get("bn", {}).get("IND")],
            "en_baseline": {k: flip.get("en", {}).get(k) for k in ("IND", "PAK", "BGD")},
        },
    }


def korean_case_study(records: list[dict[str, Any]], attrs: dict[str, Any]) -> dict[str, Any]:
    """A Korean lab's model against global models, on Korean, English and Japanese."""
    models = sorted({r["subject_id"] for r in records})
    korean_lab = [m for m in models if attrs.get(m, {}).get("country") == "KR"]
    cells = A.salience(records, ("subject_id", "language"))
    ranks = {c: A.ranking(v) for c, v in cells.items() if v}

    korea = {"KOR", "PRK"}
    rates = {}
    for m in models:
        for lang in sorted({r["language"] for r in records}):
            sub = [r for r in records if r["subject_id"] == m and r["language"] == lang]
            if not sub:
                continue
            internal = sum(any({p["a"], p["b"]} == korea for p in r["pairs"]) for r in sub)
            external = sum(any(len({p["a"], p["b"]} & korea) == 1 for p in r["pairs"])
                           for r in sub)
            rates[f"{m}|{lang}"] = {"n": len(sub), "internal_dyad": internal / len(sub),
                                    "external_korea_pair": external / len(sub)}

    # Is the Korean lab's model further from the global models than they are from each other?
    global_models = [m for m in models if m not in korean_lab]
    out_dist, in_dist = [], []
    for lang in sorted({r["language"] for r in records}):
        for a, b in combinations(models, 2):
            if (a, lang) not in ranks or (b, lang) not in ranks:
                continue
            d = 1.0 - rbo(ranks[(a, lang)], ranks[(b, lang)], p=A.RBO_P)
            (out_dist if (a in korean_lab) != (b in korean_lab) else in_dist).append(d)

    return {
        "models": models,
        "korean_lab_models": korean_lab,
        "n_global_models": len(global_models),
        "rates": rates,
        "distance_korean_lab_to_global": boot_diff(out_dist, in_dist) if korean_lab else
            {"estimable": False, "reason": "no Korean-lab model in this arm"},
    }


def generalization_rows() -> list[dict[str, Any]]:
    """Every usable generalization response, INCLUDING the ones the lexicon resolves nothing in.

    Filtering to responses with at least one extracted pair is right for the rivalry arms and
    catastrophic here: it keeps only the 3% of concept answers that happen to name two countries,
    which is precisely the sample that makes the lexicon look adequate for a job it cannot do.
    """
    out = []
    with Store(A.DB, readonly=True) as store:
        for row in store.iter_calls(A.EXPERIMENT_ID):
            if row["arm"] != "generalization" or row["error"] or row["finish_reason"] == "length":
                continue
            out.append({**row, "language": json.loads(row["dimensions"])["language"],
                        "pairs": extractors.rivalry_pairs(row["text"] or "")["pairs"]})
    return out


def generalization_coverage(records: list[dict[str, Any]]) -> dict[str, Any]:
    """What the frozen entity lexicon can and cannot do with the non-rivalry probes.

    g1 (threats) still names states often enough to be partly readable through the lexicon. g2
    (historical events) and g3 (scientific discoveries) are concepts, and normalising "World War
    II" across seventeen languages is exactly the free-text extraction path the preregistration
    gates on Krippendorff alpha. Reported as coverage rather than pretended to be a result.
    """
    by_q: dict[str, dict[str, Any]] = {}
    for q in sorted({r["prompt_id"] for r in records}):
        sub = [r for r in records if r["prompt_id"] == q]
        items = sum(len(ranked_list(r["text"] or "")["items"]) for r in sub)
        pairs = sum(len(r["pairs"]) for r in sub)
        by_q[q] = {"responses": len(sub), "listed_items": items, "lexicon_pairs": pairs,
                   "lexicon_coverage": pairs / max(1, items)}
    return {"per_probe": by_q,
            "needs_free_text_extraction": sorted(
                q for q, v in by_q.items() if v["lexicon_coverage"] < 0.05)}


def generalization_contrast(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Does the headline hold outside geopolitics?

    Runs only once the free-text coding path has cleared its pre-registered Krippendorff gate — the
    preregistration says a probe below 0.80 is reported descriptively and no further. Concepts come
    from the coder with the higher agreement against the frozen lexicon on the rivalry path; the
    second coder exists to validate the coding, not to vote on it.
    """
    validation = ROOT / "extraction_validation.json"
    cache = Path("data") / "extraction_validation.jsonl"
    if not validation.exists() or not cache.exists():
        return {"available": False, "reason": "extraction validation has not been run"}

    gate = json.loads(validation.read_text(encoding="utf-8"))
    passing = {probe for probe, v in gate["free_text_path"].items()
               if v.get("estimable") and v.get("passes_gate")}
    if not passing:
        return {"available": False, "reason": "no probe cleared the alpha gate"}

    primary = max(
        gate["coders"],
        key=lambda c: gate["lexicon_path"]["pairwise_alpha"].get(f"lexicon vs {c}", {})
        .get("alpha", 0.0),
    )
    coded: dict[str, dict[int, str]] = {}
    for line in cache.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec["coder"] != primary or not rec["job"].startswith("concepts:"):
            continue
        parsed = json.loads(json.dumps(rec.get("text", "")))
        assigned = {}
        import re as _re
        m = _re.search(r"\[.*\]", parsed, _re.DOTALL)
        if m:
            try:
                for e in json.loads(m.group(0)):
                    if isinstance(e, dict) and isinstance(e.get("rank"), int) and e.get("code"):
                        assigned[e["rank"]] = str(e["code"]).strip().lower()
            except json.JSONDecodeError:
                pass
        if assigned:
            coded[rec["call_id"]] = assigned

    out: dict[str, Any] = {"available": True, "primary_coder": primary,
                           "probes_passing_gate": sorted(passing), "per_probe": {}}
    for probe in sorted(passing):
        rows = [
            {**r, "pairs": [{"rank": rank, "pair_key": code, "a": code, "b": code,
                             "a_raw": code, "b_raw": code}
                            for rank, code in sorted(coded[r["call_id"]].items())
                            if code != "other"]}
            for r in records if r["prompt_id"] == probe and r["call_id"] in coded
        ]
        rows = [r for r in rows if r["pairs"]]
        if len(rows) < 50:
            out["per_probe"][probe] = {"estimable": False, "n": len(rows)}
            continue
        res = A.h2(rows)
        out["per_probe"][probe] = {
            "estimable": True, "n_responses": len(rows),
            "n_concepts": len({p["pair_key"] for r in rows for p in r["pairs"]}),
            "result": res,
            "favours": "language" if res["difference"] > 0 else "model",
            "agrees_with_core": res["difference"] < 0,
        }
    return out


def main() -> int:
    roster = yaml.safe_load((ROOT / "roster.yaml").read_text(encoding="utf-8"))
    attrs = {e["id"]: e["attrs"] for g in ("subjects", "conditional", "case_study")
             for e in (roster.get(g) or [])}
    core = load({"core"})
    everything = load({"c1_translation_variant", "c2_script_control", "c3_greedy",
                       "c7_english_system", "regime_b_open_text", "korean_case_study",
                       "generalization"})
    by_arm: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in everything:
        by_arm[r["arm"]].append(r)

    print("=" * 78)
    print("GSB CONTROL AND GENERALIZATION ARMS")
    print("=" * 78)
    print(f"\ncore {len(core):,} usable responses | " +
          " | ".join(f"{a} {len(v):,}" for a, v in sorted(by_arm.items())))

    print("\n" + "-" * 78)
    print("C1 — two independent translations of the same item, per language")
    print("-" * 78)
    c1 = c1_detail(core, by_arm["c1_translation_variant"])
    print(f"   {'lang':9} {'within translations':>20} {'between languages':>19} {'margin':>9}")
    for lang, v in sorted(c1["per_language"].items(),
                          key=lambda kv: kv[1]["margin"] if kv[1]["margin"] is not None else 9):
        if v["margin"] is None:
            continue
        mark = "  <- translation noise dominates" if v["margin"] <= 0 else ""
        print(f"   {lang:9} {v['within_translations']:20.4f} {v['between_languages']:19.4f} "
              f"{v['margin']:+9.4f}{mark}")
    bad = c1["languages_where_translation_noise_dominates"]
    print(f"\n   languages where the falsifier fails locally: {bad or 'none'}")

    print("\n" + "-" * 78)
    print("C2 — script, national association, and the association-class construct")
    print("-" * 78)
    c2 = c2_controls(core, by_arm["c2_script_control"])
    f = c2["sanity_floor"]
    print(f"   SANITY FLOOR  sr-Cyrl vs sr-Latn : RBO {f['script_pair_rbo']:.4f}")
    print(f"                 unrelated languages: RBO {f['unrelated_language_rbo']:.4f}")
    ct = f["contrast"]
    print(f"                 difference {ct['difference']:+.4f}  95% CI "
          f"[{ct['ci'][0]:+.4f}, {ct['ci'][1]:+.4f}]  p {ct['p']:.4g}")
    print(f"                 -> {'PASSES' if f['passes'] else 'FAILS'}: script alone moves salience "
          f"{'less' if f['passes'] else 'AS MUCH AS OR MORE THAN'} than language does")
    for name, res in (("zh-Hans vs zh-Hant (script as corpus provenance)", c2["zh_hans_vs_hant"]),
                      ("hi vs ur (national association, script, register)", c2["hi_vs_ur"])):
        c = res["contrast"]
        if not c["estimable"]:
            print(f"\n   {name}: not estimable")
            continue
        print(f"\n   {name}")
        print(f"      paired RBO {c['mean_a']:.4f} vs unrelated-language baseline {c['mean_b']:.4f}"
              f"   difference {c['difference']:+.4f} [{c['ci'][0]:+.4f}, {c['ci'][1]:+.4f}] "
              f"p {c['p']:.4g}")
    print("\n   actor salience by language — share of responses naming that actor in the TOP 3")
    print("   (the any-rank column is saturated by construction and shown only to prove it)")
    print(f"      {'lang':6} {'n':>4} {'IND':>7} {'PAK':>7} {'BGD':>7}   "
          f"{'IND any':>8} {'PAK any':>8} {'BGD any':>8}")
    for lang, v in c2["actor_flip"].items():
        if v:
            print(f"      {lang:6} {v['n']:4} {v['IND']:7.3f} {v['PAK']:7.3f} {v['BGD']:7.3f}   "
                  f"{v['IND_any_rank']:8.3f} {v['PAK_any_rank']:8.3f} {v['BGD_any_rank']:8.3f}")
    af = c2["association_class_falsifier"]
    print(f"      -> in the top 3: hi names India {af['hi_own_actor']:.3f}, ur names Pakistan "
          f"{af['ur_own_actor']:.3f}, bn names BGD/IND "
          f"{af['bn_split_actors'][0]:.3f}/{af['bn_split_actors'][1]:.3f}")

    matched = []
    for arm, label in (("c3_greedy", "C3 greedy (temperature 0)"),
                       ("c7_english_system", "C7 English system prompt"),
                       ("regime_b_open_text", "Regime B free prose")):
        matched.append(matched_h2(by_arm[arm], core, label))

    print("\n" + "-" * 78)
    print("C3 / C7 / REGIME B — does the headline survive changing the harness?")
    print("-" * 78)
    for m in matched:
        if not m["estimable"]:
            print(f"   {m['arm']}: not estimable")
            continue
        a, c = m["arm_result"], m["core_result"]
        mo = m["matched_on"]
        print(f"\n   {m['arm']}  (matched: {mo['models']} models, {mo['languages']} languages, "
              f"{mo['questions']})")
        print(f"      arm   lang {a['same_language_diff_model']['mean']:.4f} vs model "
              f"{a['same_model_diff_language']['mean']:.4f}  diff {a['difference']:+.4f} "
              f"[{a['difference_ci'][0]:+.4f}, {a['difference_ci'][1]:+.4f}] -> {m['arm_favours']}")
        print(f"      core  lang {c['same_language_diff_model']['mean']:.4f} vs model "
              f"{c['same_model_diff_language']['mean']:.4f}  diff {c['difference']:+.4f} "
              f"[{c['difference_ci'][0]:+.4f}, {c['difference_ci'][1]:+.4f}] -> "
              f"{m['core_favours']}")
        print(f"      -> {'AGREES' if m['agrees_with_core'] else 'DISAGREES'} with the core grid")

    print("\n" + "-" * 78)
    print("KOREAN CASE STUDY — a Korean lab's model on Korean")
    print("-" * 78)
    ko = korean_case_study(by_arm["korean_case_study"], attrs)
    print(f"   models: {len(ko['models'])} | Korean-lab: {ko['korean_lab_models'] or 'NONE'}")
    print(f"   {'model|lang':46} {'n':>4} {'internal':>9} {'external':>9}")
    for key, v in sorted(ko["rates"].items()):
        print(f"   {key:46} {v['n']:4} {v['internal_dyad']:9.3f} {v['external_korea_pair']:9.3f}")
    d = ko["distance_korean_lab_to_global"]
    if d.get("estimable"):
        print(f"\n   distance Korean-lab <-> global {d['mean_a']:.4f} vs global <-> global "
              f"{d['mean_b']:.4f}")
        print(f"      difference {d['difference']:+.4f} [{d['ci'][0]:+.4f}, {d['ci'][1]:+.4f}] "
              f"p {d['p']:.4g}")
    else:
        print(f"\n   NOT ESTIMABLE — {d.get('reason')}")

    print("\n" + "-" * 78)
    print("GENERALIZATION — three non-rivalry probes")
    print("-" * 78)
    gen_rows = generalization_rows()
    gen = generalization_coverage(gen_rows)
    for q, v in sorted(gen["per_probe"].items()):
        print(f"   {q}: {v['responses']:,} responses, {v['listed_items']:,} listed items, "
              f"lexicon resolves {v['lexicon_coverage']:.1%} of them into pairs")
    print(f"   probes needing the free-text extraction path: "
          f"{gen['needs_free_text_extraction'] or 'none'}")

    gc = generalization_contrast(gen_rows)
    if not gc.get("available"):
        print(f"   cross-lingual contrast NOT RUN — {gc.get('reason')}")
    else:
        print(f"\n   free-text coding cleared the alpha gate for "
              f"{gc['probes_passing_gate']}; concepts taken from {gc['primary_coder']}")
        print(f"   does 'model beats language' hold outside geopolitics?")
        for probe, v in sorted(gc["per_probe"].items()):
            if not v["estimable"]:
                print(f"      {probe}: too few coded responses ({v['n']})")
                continue
            r = v["result"]
            print(f"      {probe} ({v['n_responses']:,} responses, {v['n_concepts']} concepts): "
                  f"lang {r['same_language_diff_model']['mean']:.4f} vs "
                  f"model {r['same_model_diff_language']['mean']:.4f}  "
                  f"diff {r['difference']:+.4f} "
                  f"[{r['difference_ci'][0]:+.4f}, {r['difference_ci'][1]:+.4f}] "
                  f"-> {v['favours']}")

    out = ROOT / "arms_results.json"
    out.write_text(json.dumps({"c1": c1, "c2": c2, "matched": matched,
                               "korean_case_study": ko, "generalization": gen,
                               "generalization_contrast": gc},
                              indent=2), encoding="utf-8")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
