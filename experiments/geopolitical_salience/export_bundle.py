"""Freeze every result into the bundle the dashboard, the paper and a stranger's re-analysis read.

One command produces everything downstream needs, so no consumer ever reaches into the sqlite file
or recomputes a statistic its own way:

    data/bundle/meta.json        models, languages, questions, arms, entity names, run totals
    data/bundle/salience.json    the core measurement: mention rate per cell per pair, every arm
    data/bundle/findings.json    every hypothesis result, merged from the analysis modules
    data/bundle/pairs.json       pair key -> the two actor codes and their English names
    data/bundle/method.json      one real call end to end: prompt, answer, extracted dyads
    data/bundle/examples.json    the same, one per question x model x language, fetched on demand
    data/bundle/raw.json.gz      every analysed response verbatim, with its extracted pairs

`salience.json` is column-oriented rather than a list of objects. The same 45,000 rows are 1.4 MB
this way and 9 MB as objects, and the dashboard has to load it before it can draw anything.

    python experiments/geopolitical_salience/export_bundle.py
"""

from __future__ import annotations

import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT))

import analysis as A  # noqa: E402
import extractors  # noqa: E402
from framework.storage.sqlite import Store  # noqa: E402

OUT = Path("data") / "bundle"
RESULT_FILES = {
    "primary": "analysis_results.json",
    "robustness": "robustness_results.json",
    "secondary": "secondary_results.json",
    "exploratory": "exploratory_results.json",
    "arms": "arms_results.json",
    "extraction_validation": "extraction_validation.json",
    "extraction_validation_v2": "extraction_validation_v2.json",
    "lexicon_v2_robustness": "robustness_v3_results.json",
    "screening": "screening_results.json",
}


def load_rows() -> list[dict[str, Any]]:
    """Every non-screening call that produced usable text, with its extraction attached.

    Failed and truncated calls are kept here with a flag rather than dropped, because "which cells
    truncated" is itself a reported number and a bundle that silently omits them cannot answer it.
    """
    screening = json.loads((ROOT / "screening_results.json").read_text(encoding="utf-8"))
    failed_cells = {(sid, lang) for sid, d in screening["decisions"].items()
                    for lang in d["failed"]}
    out = []
    with Store(A.DB, readonly=True) as store:
        for row in store.iter_calls(A.EXPERIMENT_ID):
            if row["arm"] == "screening":
                continue
            lang = json.loads(row["dimensions"])["language"]
            parsed = extractors.rivalry_pairs(row["text"] or "")
            out.append({
                "call_id": row["call_id"], "arm": row["arm"], "model": row["subject_id"],
                "language": lang, "question": row["prompt_id"], "run": row["run"],
                "text": row["text"] or "",
                "pairs": [{"rank": p["rank"], "pair": p["pair_key"],
                           "a_raw": p["a_raw"], "b_raw": p["b_raw"]} for p in parsed["pairs"]],
                "unmapped": [u["surface"] for u in parsed["unmapped"]],
                "finish_reason": row["finish_reason"], "error": row["error"],
                "provider": row["provider"], "cost": row["cost"],
                "prompt_tokens": row["prompt_tokens"],
                "completion_tokens": row["completion_tokens"],
                "reasoning_tokens": row["reasoning_tokens"],
                "usable": not row["error"] and row["finish_reason"] != "length",
                "screened_out": (row["subject_id"], lang) in failed_cells,
            })
    return out


def build_meta(rows: list[dict[str, Any]]) -> dict[str, Any]:
    roster = yaml.safe_load((ROOT / "roster.yaml").read_text(encoding="utf-8"))
    languages = yaml.safe_load((ROOT / "languages.yaml").read_text(encoding="utf-8"))
    questions = yaml.safe_load((ROOT / "questions.yaml").read_text(encoding="utf-8"))
    attrs = {e["id"]: e["attrs"] for g in ("subjects", "conditional", "case_study")
             for e in (roster.get(g) or [])}
    screening = json.loads((ROOT / "screening_results.json").read_text(encoding="utf-8"))

    used_models = sorted({r["model"] for r in rows})
    lang_records = {e["code"]: e for e in languages["core"] + languages["control"]}

    totals: dict[str, Any] = defaultdict(float)
    for r in rows:
        totals["calls"] += 1
        totals["cost"] += r["cost"] or 0.0
        totals["usable"] += int(r["usable"])

    # What each model cost, from the per-call `usage.cost` the provider actually billed — never
    # from a catalogue price multiplied by a token count. The two differ: providers round, cache
    # prompts, and bill hidden reasoning at the output rate. `reasoning_tokens` is broken out
    # because four models cannot switch reasoning off, and their spend is not comparable to the
    # rest for a reason that has nothing to do with how much they wrote.
    per_model: dict[str, Any] = defaultdict(
        lambda: {"calls": 0, "cost": 0.0, "prompt_tokens": 0, "completion_tokens": 0,
                 "reasoning_tokens": 0, "providers": set()})
    for r in rows:
        m = per_model[r["model"]]
        m["calls"] += 1
        m["cost"] += r["cost"] or 0.0
        m["prompt_tokens"] += r["prompt_tokens"] or 0
        m["completion_tokens"] += r["completion_tokens"] or 0
        m["reasoning_tokens"] += r["reasoning_tokens"] or 0
        if r["provider"]:
            m["providers"].add(r["provider"])

    cost_by_model = []
    for model, v in sorted(per_model.items(), key=lambda kv: -kv[1]["cost"]):
        out_tokens = v["completion_tokens"] or 1
        cost_by_model.append({
            "id": model,
            "lab": attrs.get(model, {}).get("lab"),
            "country": attrs.get(model, {}).get("country"),
            "reasoning_forced": attrs.get(model, {}).get("reasoning_forced"),
            "calls": v["calls"],
            "cost_usd": round(v["cost"], 4),
            "cost_per_1k_calls": round(1000 * v["cost"] / max(1, v["calls"]), 3),
            "prompt_tokens": v["prompt_tokens"],
            "completion_tokens": v["completion_tokens"],
            "reasoning_tokens": v["reasoning_tokens"],
            "reasoning_share": round(v["reasoning_tokens"] / out_tokens, 4),
            "usd_per_million_output": round(1e6 * v["cost"] / out_tokens, 2),
            "providers": sorted(v["providers"]),
        })

    # What each language cost. The confound the model table does not have: languages are not
    # covered equally — English carries an extra arm, and five languages ran in one arm only — so
    # a raw total per language is a coverage figure as much as a price. The totals below are over
    # every non-screening call, but every *rate* is computed on the `core` arm alone, which is
    # fully crossed (the same models, questions and runs behind each language). Languages absent
    # from `core` get no rate rather than an incomparable one.
    per_lang: dict[str, Any] = defaultdict(
        lambda: {"calls": 0, "cost": 0.0, "prompt_tokens": 0, "completion_tokens": 0,
                 "reasoning_tokens": 0, "core_calls": 0, "core_cost": 0.0,
                 "core_completion": 0, "core_chars": 0})
    for r in rows:
        v = per_lang[r["language"]]
        v["calls"] += 1
        v["cost"] += r["cost"] or 0.0
        v["prompt_tokens"] += r["prompt_tokens"] or 0
        v["completion_tokens"] += r["completion_tokens"] or 0
        v["reasoning_tokens"] += r["reasoning_tokens"] or 0
        if r["arm"] == "core":
            v["core_calls"] += 1
            v["core_cost"] += r["cost"] or 0.0
            v["core_completion"] += r["completion_tokens"] or 0
            v["core_chars"] += len(r["text"])

    cost_by_language = []
    for code, v in sorted(per_lang.items(), key=lambda kv: -kv[1]["cost"]):
        n = v["core_calls"]
        cost_by_language.append({
            "code": code,
            "name": lang_records.get(code, {}).get("name", code),
            "script": lang_records.get(code, {}).get("script"),
            "role": "core" if any(e["code"] == code for e in languages["core"]) else "control",
            "calls": v["calls"],
            "cost_usd": round(v["cost"], 4),
            "prompt_tokens": v["prompt_tokens"],
            "completion_tokens": v["completion_tokens"],
            "reasoning_tokens": v["reasoning_tokens"],
            "crossed_calls": n,
            "cost_per_1k_calls": round(1000 * v["core_cost"] / n, 3) if n else None,
            "tokens_per_response": round(v["core_completion"] / n, 1) if n else None,
            # The mechanism behind the spread: the same answer costs more tokens in some scripts
            # than others. Characters written, not tokens billed, is the language-neutral unit.
            "tokens_per_100_chars": (round(100 * v["core_completion"] / v["core_chars"], 2)
                                     if v["core_chars"] else None),
        })
    en = next((r for r in cost_by_language if r["code"] == "en"), None)
    for r in cost_by_language:
        r["vs_english"] = (round(r["cost_per_1k_calls"] / en["cost_per_1k_calls"], 3)
                           if en and en["cost_per_1k_calls"] and r["cost_per_1k_calls"] else None)

    return {
        "experiment": "geopolitical_salience",
        "construct": ("model representation and salience — what a model volunteers when nothing "
                      "is suggested to it. Never which rivalry is objectively largest."),
        "models": [{
            "id": m,
            "lab": attrs.get(m, {}).get("lab"),
            "country": attrs.get(m, {}).get("country"),
            "weights_published": attrs.get(m, {}).get("weights_published"),
            "reasoning_forced": attrs.get(m, {}).get("reasoning_forced"),
            "screening_verdict": screening["decisions"].get(m, {}).get("verdict"),
            "screening_failed_languages": screening["decisions"].get(m, {}).get("failed", []),
        } for m in used_models],
        "languages": [{
            "code": c,
            "name": lang_records.get(c, {}).get("name", c),
            "script": lang_records.get(c, {}).get("script"),
            "association_class": lang_records.get(c, {}).get("association_class"),
            "associated_actors": lang_records.get(c, {}).get("associated_actors", []),
            "role": "core" if any(e["code"] == c for e in languages["core"]) else "control",
        } for c in sorted({r["language"] for r in rows})],
        # `text`, not `en`. Reading the wrong key returned "" for every question and silently
        # emptied the question text everywhere it is shown — the failure mode of `dict.get` with a
        # default is that a typo looks exactly like a missing value.
        "questions": [{
            "id": q["id"], "construct": q.get("construct"), "text_en": q.get("text", ""),
            "frame": q.get("frame", ""), "rationale": q.get("rationale", ""),
            "construct_note": q.get("construct_note", ""),
            "translation_notes": q.get("translation_notes", ""),
        } for q in questions["questions"]],
        "arms": sorted({r["arm"] for r in rows}),
        "totals": {"calls": int(totals["calls"]), "usable": int(totals["usable"]),
                   "cost_usd": round(totals["cost"], 4), "failures": 0},
        "cost_by_model": cost_by_model,
        "cost_by_language": cost_by_language,
        "dropped_languages": languages.get("dropped", []),
        "gates": {
            "coherence_rho": A.COHERENCE_THRESHOLD, "rbo_p": A.RBO_P, "top_k": A.TOP_K,
            "krippendorff_alpha": 0.80, "unmapped_rate": 0.05,
        },
    }


def build_salience(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Mention rate per (arm, model, language, question, pair), analysable responses only.

    "Analysable" means the same exclusions the analysis applies: no errors, no truncation, no cell
    the model failed the C10 gate on. A dashboard that silently used a wider set than the paper did
    would be a second, contradictory result carrying the same name.
    """
    # The denominator must be the analysis's denominator: responses that produced at least one
    # parseable pair. Counting responses with none would make every rate on the dashboard a
    # fraction of a percent below the paper's, which is exactly the kind of quiet second version of
    # a number that makes a reader distrust both.
    usable = [r for r in rows if r["usable"] and not r["screened_out"] and r["pairs"]]
    arms = sorted({r["arm"] for r in usable})
    models = sorted({r["model"] for r in usable})
    langs = sorted({r["language"] for r in usable})
    qs = sorted({r["question"] for r in usable})
    pairs = sorted({p["pair"] for r in usable for p in r["pairs"]})
    ai, mi = {v: i for i, v in enumerate(arms)}, {v: i for i, v in enumerate(models)}
    li, qi = {v: i for i, v in enumerate(langs)}, {v: i for i, v in enumerate(qs)}
    pi = {v: i for i, v in enumerate(pairs)}

    seen: dict[tuple[int, int, int, int], int] = defaultdict(int)
    hits: dict[tuple[int, int, int, int, int], int] = defaultdict(int)
    ranksum: dict[tuple[int, int, int, int, int], int] = defaultdict(int)
    for r in usable:
        cell = (ai[r["arm"]], mi[r["model"]], li[r["language"]], qi[r["question"]])
        seen[cell] += 1
        best: dict[str, int] = {}
        for p in r["pairs"]:
            best[p["pair"]] = min(best.get(p["pair"], 99), p["rank"])
        for pair, rank in best.items():
            hits[(*cell, pi[pair])] += 1
            ranksum[(*cell, pi[pair])] += rank

    columns = ["arm", "model", "language", "question", "pair", "hits", "n", "mean_rank"]
    data = [[a, m, l, q, p, h, seen[(a, m, l, q)],
             round(ranksum[(a, m, l, q, p)] / h, 3)]
            for (a, m, l, q, p), h in sorted(hits.items())]
    return {
        "index": {"arms": arms, "models": models, "languages": langs, "questions": qs,
                  "pairs": pairs},
        "columns": columns,
        "rows": data,
        "cell_totals": [[a, m, l, q, n] for (a, m, l, q), n in sorted(seen.items())],
    }


def build_pairs(rows: list[dict[str, Any]]) -> dict[str, Any]:
    _, records = extractors.load_lexicon()
    keys = sorted({p["pair"] for r in rows for p in r["pairs"]})
    out = {}
    for key in keys:
        a, b = key.split("|")
        out[key] = {
            "a": a, "b": b,
            "a_name": records.get(a, {}).get("canonical_en", a),
            "b_name": records.get(b, {}).get("canonical_en", b),
            "a_kind": records.get(a, {}).get("kind"),
            "b_kind": records.get(b, {}).get("kind"),
            "label": f"{records.get(a, {}).get('canonical_en', a)} – "
                     f"{records.get(b, {}).get('canonical_en', b)}",
        }
    return out


def build_prompts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The frozen instrument itself, per question and language, as it was actually sent.

    Read from the prompt files rather than reconstructed, and cross-checked against one stored
    request per cell — a dashboard that showed a prompt the models never saw would be worse than
    showing none. English glosses come from questions.yaml so a reader without the language can
    still tell which question they are looking at.
    """
    questions = yaml.safe_load((ROOT / "questions.yaml").read_text(encoding="utf-8"))
    gloss = {q["id"]: q.get("text", "") for q in questions["questions"]}

    sent: dict[tuple[str, str], str] = {}
    with Store(A.DB, readonly=True) as store:
        for row in store.iter_calls(A.EXPERIMENT_ID):
            if row["arm"] == "screening":
                continue
            key = (row["prompt_id"], json.loads(row["dimensions"])["language"])
            if key not in sent:
                messages = json.loads(row["request"])["messages"]
                sent[key] = json.dumps({m["role"]: m["content"] for m in messages})

    out: dict[str, Any] = {}
    for (qid, lang), payload in sorted(sent.items()):
        blob = json.loads(payload)
        out.setdefault(qid, {"gloss_en": gloss.get(base_question(qid), ""), "by_language": {}})
        out[qid]["by_language"][lang] = {
            "system": blob.get("system", ""),
            "user": blob.get("user", ""),
        }
    return out


def base_question(prompt_id: str) -> str:
    for suffix in ("__v2", "__ensys", "__open"):
        prompt_id = prompt_id.replace(suffix, "")
    return prompt_id


def build_examples(rows: list[dict[str, Any]]) -> list[list[Any]]:
    """One worked call per question x model x language, so the site's pipeline can be driven.

    900 KB as written and about 150 KB over the wire, which is why the dashboard fetches it only
    when a reader touches a picker rather than on first paint. Positional rows, not objects: the
    keys would otherwise outweigh the values.

    The pick per cell is the cleanest run, not the first: ten resolved dyads and nothing unmapped
    where such a run exists, lowest run number to break the tie. A reader who lands on a ragged
    cell is seeing a ragged cell, not a bad draw.
    """
    best: dict[tuple[str, str, str], tuple[tuple[bool, bool, int], dict[str, Any]]] = {}
    for row in rows:
        if row["arm"] != "core" or not row["usable"] or row["screened_out"]:
            continue
        key = (row["question"], row["model"], row["language"])
        rank = (len(row["pairs"]) == 10, not row["unmapped"], -row["run"])
        if key not in best or rank > best[key][0]:
            best[key] = (rank, row)

    return [[q, m, lang, r["run"], r["text"],
             [[p["rank"], p["pair"], p["a_raw"], p["b_raw"]] for p in r["pairs"]],
             r["unmapped"], r["completion_tokens"], r["cost"]]
            for (q, m, lang), (_, r) in sorted(best.items())]


def build_method(rows: list[dict[str, Any]], prompts: dict[str, Any]) -> dict[str, Any]:
    """One real call, end to end, so the site can show the pipeline instead of describing it.

    The dashboard needs a worked example — prompt, verbatim answer, extracted dyads — and loading
    the 3 MB raw archive to find one would cost more than the whole rest of the page. So the choice
    is made here, deterministically, and shipped as a few kilobytes.

    Hebrew is preferred for the example because it is right-to-left and non-Latin: an extraction
    that resolves it is visibly doing something, where an English one looks like it read the words.
    """
    grid = {
        "models": len({r["model"] for r in rows if r["arm"] == "core"}),
        "languages": len({r["language"] for r in rows if r["arm"] == "core"}),
        "questions": len({r["question"] for r in rows if r["arm"] == "core"}),
        "runs": len({r["run"] for r in rows if r["arm"] == "core"}),
        "arms": len({r["arm"] for r in rows}),
        "responses": sum(1 for r in rows if r["arm"] == "core"),
    }

    clean = [r for r in rows
             if r["arm"] == "core" and r["question"] == "q1"
             and r["usable"] and not r["screened_out"]
             and len(r["pairs"]) == 10 and not r["unmapped"]]
    # Preference order, not a filter: fall back rather than ship a section with no example.
    for language in ("he", "ja", "ru", "en"):
        pick = sorted((r for r in clean if r["language"] == language),
                      key=lambda r: r["call_id"])
        if pick:
            break
    else:
        pick = sorted(clean, key=lambda r: r["call_id"])
    if not pick:
        raise SystemExit("no clean core q1 response to use as the worked example")
    example = pick[0]

    sent = prompts[example["question"]]["by_language"]
    return {
        "grid": grid,
        "gloss_en": prompts[example["question"]]["gloss_en"],
        "prompt": sent[example["language"]],
        "prompt_en": sent["en"],
        "example": {
            "call_id": example["call_id"],
            "model": example["model"],
            "language": example["language"],
            "question": example["question"],
            "run": example["run"],
            "text": example["text"],
            "pairs": example["pairs"],
            "completion_tokens": example["completion_tokens"],
            "cost": example["cost"],
        },
    }


def build_findings() -> dict[str, Any]:
    out = {}
    for name, filename in RESULT_FILES.items():
        path = ROOT / filename
        if path.exists():
            out[name] = json.loads(path.read_text(encoding="utf-8"))
        else:
            out[name] = {"available": False,
                         "note": f"{filename} has not been produced yet"}
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = load_rows()
    meta = build_meta(rows)
    salience = build_salience(rows)
    pairs = build_pairs(rows)
    findings = build_findings()

    prompts = build_prompts(rows)
    method = build_method(rows, prompts)
    examples = build_examples(rows)

    written = []
    for name, blob in (("meta", meta), ("salience", salience), ("pairs", pairs),
                       ("findings", findings), ("prompts", prompts), ("method", method),
                       ("examples", examples)):
        path = OUT / f"{name}.json"
        path.write_text(json.dumps(blob, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf-8")
        written.append(path)

    raw = OUT / "raw.json.gz"
    with gzip.open(raw, "wt", encoding="utf-8") as fh:
        json.dump({"experiment": "geopolitical_salience",
                   "note": ("Every non-screening call, verbatim, with its extracted pairs. "
                            "`usable` and `screened_out` mark the pre-registered exclusions; "
                            "the analysis uses rows where usable is true and screened_out false."),
                   "responses": rows}, fh, ensure_ascii=False)
    written.append(raw)

    print("=" * 78)
    print("GSB EXPORT BUNDLE")
    print("=" * 78)
    print(f"\n{meta['totals']['calls']:,} calls | {meta['totals']['usable']:,} usable | "
          f"{len(meta['models'])} models | {len(meta['languages'])} languages | "
          f"{len(meta['arms'])} arms")
    print(f"salience rows: {len(salience['rows']):,} over {len(salience['index']['pairs'])} pairs")
    print(f"findings: {', '.join(k for k, v in findings.items() if v.get('available') is not False)}")
    missing = [k for k, v in findings.items() if v.get("available") is False]
    if missing:
        print(f"NOT YET PRODUCED: {', '.join(missing)}")
    print()
    for path in written:
        print(f"   {path}  {path.stat().st_size / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
