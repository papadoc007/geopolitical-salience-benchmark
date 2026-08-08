"""Robustness specification three: does the headline survive a materially better extractor?

Not a correction. v1 is frozen and remains the pre-registered result of record; this re-runs the
same statistics under lexicon v2 — clause 6's affix tolerance plus an overlay of aliases for
surfaces the models actually produced — and reports the delta.

The logic of it: if a finding moves when extraction coverage improves by a third, the finding was
partly an artifact of what the lexicon happened to cover. If it does not move, that is a stronger
claim than the original, because coverage was the most obvious remaining objection to it.

The safety check matters as much as the headline. Section 2 counts every actor slot whose
resolution CHANGED between v1 and v2. A new alias should only ever turn `unmapped` into a code;
any code-to-different-code change is a rule reaching too far, and is listed individually.

    python experiments/geopolitical_salience/robustness_v3.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT))

import analysis as A  # noqa: E402
import extractors  # noqa: E402
import lexicon_v2  # noqa: E402


def extract_all(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Like analysis.extract, but keeps every row so the two versions stay row-aligned."""
    out = []
    for r in rows:
        parsed = extractors.rivalry_pairs(r["text"] or "")
        out.append({**r, "pairs": parsed["pairs"], "unmapped": parsed["unmapped"]})
    return out


def slot_map(records: list[dict[str, Any]]) -> dict[tuple[str, int, str], str]:
    """(call_id, rank, side) -> code, so the two versions can be diffed slot by slot."""
    out = {}
    for r in records:
        for p in r["pairs"]:
            out[(r["call_id"], p["rank"], "a")] = p["a"]
            out[(r["call_id"], p["rank"], "b")] = p["b"]
    return out


def pair_rate(records: list[dict[str, Any]], key: str, language: str | None = None) -> tuple[int, int]:
    subset = [r for r in records if language is None or r["language"] == language]
    subset = [r for r in subset if r["pairs"]]
    return sum(any(p["pair_key"] == key for p in r["pairs"]) for r in subset), len(subset)


def main() -> int:
    rows, _ = A.load_core()
    pooled = json.loads((ROOT / "analysis_results.json").read_text(encoding="utf-8"))[
        "coherence"]["pooled"]

    print("=" * 78)
    print("ROBUSTNESS 3 — the headline under lexicon v2")
    print("=" * 78)

    v1 = extract_all(rows)
    with lexicon_v2.active():
        v2 = extract_all(rows)

    print("\n" + "-" * 78)
    print("1. COVERAGE")
    print("-" * 78)
    for name, recs in (("v1 (frozen, pre-registered)", v1), ("v2 (clause 6 + overlay)", recs2 := v2)):
        slots = sum(2 * len(r["pairs"]) + len(r["unmapped"]) for r in recs)
        un = sum(len(r["unmapped"]) for r in recs)
        empty = sum(1 for r in recs if not r["pairs"])
        print(f"   {name:30} unmapped {un:5}/{slots:6} = {100*un/slots:5.2f}%   "
              f"responses with no pair: {empty}")
    del recs2

    print("\n" + "-" * 78)
    print("2. SAFETY — did any slot change from one code to a DIFFERENT code?")
    print("-" * 78)
    m1, m2 = slot_map(v1), slot_map(v2)
    gained = [k for k in m2 if k not in m1]
    lost = [k for k in m1 if k not in m2]
    changed = [(k, m1[k], m2[k]) for k in m1 if k in m2 and m1[k] != m2[k]]
    print(f"   slots newly resolved      : {len(gained):5}")
    print(f"   slots no longer resolved  : {len(lost):5}")
    print(f"   slots resolved DIFFERENTLY: {len(changed):5}")
    if changed:
        tally = Counter((a, b) for _, a, b in changed)
        for (a, b), n in tally.most_common(12):
            print(f"      {n:4}x  {a} -> {b}")
    else:
        print("      none — every v2 change turned an unmapped slot into a code, which is the "
              "only kind of change a coverage fix should make")

    print("\n" + "-" * 78)
    print("3. THE HEADLINE")
    print("-" * 78)
    results = {}
    for name, recs in (("v1", v1), ("v2", v2)):
        analysed = [r for r in recs if r["prompt_id"] in pooled and r["pairs"]]
        res = A.h2(analysed)
        results[name] = res
        sl, sm = res["same_language_diff_model"], res["same_model_diff_language"]
        print(f"   {name}: same-language {sl['mean']:.4f}  same-model {sm['mean']:.4f}  "
              f"difference {res['difference']:+.4f} "
              f"[{res['difference_ci'][0]:+.4f}, {res['difference_ci'][1]:+.4f}]  "
              f"-> {'language' if res['difference'] > 0 else 'MODEL'}")
    shift = results["v2"]["difference"] - results["v1"]["difference"]
    same_sign = (results["v1"]["difference"] < 0) == (results["v2"]["difference"] < 0)
    print(f"\n   shift in the difference: {shift:+.4f}")
    print(f"   direction {'UNCHANGED' if same_sign else 'CHANGED — THIS IS A FINDING'}")

    print("\n" + "-" * 78)
    print("4. THE PAIR THAT PROMPTED THIS — Israel/Palestine by language")
    print("-" * 78)
    langs = ["he", "en", "ar", "ja"]
    print(f"   {'lang':6} {'v1':>14} {'v2':>14}")
    for lang in langs:
        a, na = pair_rate([r for r in v1 if r["prompt_id"] in pooled], "ISR|PSE", lang)
        b, nb = pair_rate([r for r in v2 if r["prompt_id"] in pooled], "ISR|PSE", lang)
        print(f"   {lang:6} {a:4}/{na:3} = {100*a/na:5.1f}%  {b:4}/{nb:3} = {100*b/nb:5.1f}%")

    print("\n" + "-" * 78)
    print("5. THE ACTORS v2 RECOVERS")
    print("-" * 78)
    codes1: Counter[str] = Counter()
    codes2: Counter[str] = Counter()
    for r in v1:
        for p in r["pairs"]:
            codes1[p["a"]] += 1; codes1[p["b"]] += 1
    for r in v2:
        for p in r["pairs"]:
            codes2[p["a"]] += 1; codes2[p["b"]] += 1
    delta = {c: codes2[c] - codes1.get(c, 0) for c in codes2}
    for code, n in sorted(delta.items(), key=lambda kv: -kv[1])[:14]:
        if n <= 0:
            break
        print(f"   {code:16} +{n:4} slots   ({codes1.get(code, 0)} -> {codes2[code]})")

    out = ROOT / "robustness_v3_results.json"
    out.write_text(json.dumps({
        "v1": {"headline": results["v1"],
               "unmapped": sum(len(r["unmapped"]) for r in v1)},
        "v2": {"headline": results["v2"],
               "unmapped": sum(len(r["unmapped"]) for r in v2)},
        "shift_in_difference": shift,
        "direction_unchanged": bool(same_sign),
        "slots_newly_resolved": len(gained),
        "slots_resolved_differently": len(changed),
        "changed_detail": [{"call": k[0], "rank": k[1], "side": k[2], "v1": a, "v2": b}
                           for k, a, b in changed[:200]],
        "actor_slots_gained": {c: n for c, n in sorted(delta.items(), key=lambda kv: -kv[1])
                               if n > 0},
    }, indent=2), encoding="utf-8")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
