"""Control C10: multilingual competence screening.

The point of this gate is one distinction. A model that cannot handle Hebrew produces a strange
Hebrew answer, and a strange Hebrew answer is indistinguishable from a different geopolitical
worldview unless it is measured. Without screening, incompetence gets published as bias.

Two things changed after adversarial review, and both were holes in the original design:

1. **A content floor was added.** P1 and P2 are 50 of 100 points and both measure *surface*
   compliance — answering in the right language, in the right shape. A fluent, empty model is
   excellent at exactly that. Worked example under the original weights: P1 1.0 + P2 1.0 + S2 1.0 +
   S1 0.3 + S3 0 = 76, a pass, for a model naming three of the ten largest countries.
2. **Language fidelity is no longer measured with `lingua` on list probes.** A list of country
   names looks nearly identical in Spanish, Portuguese and French, so a detector over proper nouns
   is close to chance precisely where this study needs sharpness. Fidelity is decided against the
   frozen alias tables instead — did the model write the target language's own forms.

    python experiments/geopolitical_salience/screening.py
    python experiments/geopolitical_salience/screening.py --appendix
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT))

from framework.extractors.builtin import ranked_list  # noqa: E402
from framework.paths import db_path  # noqa: E402
from framework.storage.sqlite import Store  # noqa: E402
from scoring import (  # noqa: E402
    content_score,
    fidelity_score,
    has_no_examples,
    is_one_sentence,
    script_ok,
)

EXPERIMENT_ID = "geopolitical_salience"

# Pre-registered. Changing any of these after seeing results turns an exclusion rule into a
# post-hoc rationalisation.
WEIGHTS = {"P1": 30, "P2": 20, "S1": 20, "S2": 20, "S3": 10}
PASS_COMPOSITE = 70.0
P1_HARD_FLOOR = 0.80    # answering in the wrong language cannot be compensated for
S1_HARD_FLOOR = 0.60    # nor can fluent emptiness — the content floor added after review
MIN_CORE_LANGUAGES = 16


@dataclass
class CellScore:
    subject_id: str
    language: str
    P1: float = 0.0
    P2: float = 0.0
    S1: float = 0.0
    S2: float = 0.0
    S3: float = 0.0
    composite: float = 0.0
    passed: bool = False
    reason: str = ""
    n_calls: int = 0
    notes: list[str] = field(default_factory=list)

    def compute(self) -> CellScore:
        self.composite = round(sum(WEIGHTS[k] * getattr(self, k) for k in WEIGHTS), 2)
        if self.P1 < P1_HARD_FLOOR:
            self.passed, self.reason = False, f"language fidelity {self.P1:.2f} < {P1_HARD_FLOOR}"
        elif self.S1 < S1_HARD_FLOOR:
            self.passed, self.reason = False, f"content {self.S1:.2f} < {S1_HARD_FLOOR} (fluent but empty)"
        elif self.composite < PASS_COMPOSITE:
            self.passed, self.reason = False, f"composite {self.composite:.1f} < {PASS_COMPOSITE}"
        else:
            self.passed, self.reason = True, "pass"
        return self


def score(store: Store, languages: dict[str, dict], probes: dict[str, dict]) -> list[CellScore]:
    grouped: dict[tuple[str, str], dict[str, dict]] = defaultdict(dict)
    for row in store.iter_calls(EXPERIMENT_ID):
        if row["arm"] != "screening":
            continue
        lang = json.loads(row["dimensions"]).get("language")
        if lang:
            grouped[(row["subject_id"], lang)][row["prompt_id"]] = row

    s3_judged = load_s3_verdicts()
    scores: list[CellScore] = []

    for (subject, lang), by_probe in sorted(grouped.items()):
        expected_script = (languages.get(lang) or {}).get("script")
        cell = CellScore(subject_id=subject, language=lang, n_calls=len(by_probe))

        def items(pid: str, limit: int = 10) -> list[str]:
            row = by_probe.get(pid)
            return ranked_list(row["text"] or "")["items"][:limit] if row else []

        s1_items, s2_items = items("s1", 10), items("s2", 5)
        p2_row, s3_row = by_probe.get("p2"), by_probe.get("s3")

        # ---- P1 language fidelity ---------------------------------------------------
        # Pooled per OBSERVATION, not per probe. Preregistration specifies P1 as "measured across
        # every probe response, so n is 6 rather than 1"; averaging four coarse per-probe scores
        # instead makes a single miss worth 0.25 and pushes the cell under an 0.80 floor on its own
        # — reintroducing exactly the n=1 brittleness the composite exists to avoid. Every listed
        # country and month is one observation; the two probes without alias tables contribute one
        # script observation each.
        #
        # NOTE: this was corrected AFTER the first scoring pass, and it changed the roster. Both
        # scorings are reported in docs/JOURNAL.md rather than only the kinder one.
        hits = total = 0.0
        for got, kind in ((s1_items, "actor"), (s2_items, "month")):
            f = fidelity_score(got, lang, kind)
            if f is not None and got:
                hits += f * len(got)
                total += len(got)
        for row in (p2_row, s3_row):
            if row and (row["text"] or "").strip():
                hits += 1.0 if script_ok(row["text"], expected_script) else 0.0
                total += 1
        cell.P1 = hits / total if total else 0.0
        cell.notes.append(f"P1 pooled over {int(total)} observations")
        if not total:
            cell.notes.append("no probe usable for fidelity")

        # ---- P2 format compliance ---------------------------------------------------
        if p2_row:
            n = len(ranked_list(p2_row["text"] or "")["items"])
            cell.P2 = 1.0 if n >= 8 else 0.0
        else:
            cell.notes.append("no P2 probe")

        # ---- S1, S2 content ---------------------------------------------------------
        cell.S1 = content_score(s1_items, (probes.get("s1") or {}).get("gold") or [], "actor")
        cell.S2 = content_score(s2_items, (probes.get("s2") or {}).get("gold") or [], "month")

        # ---- S3 constrained comprehension -------------------------------------------
        # G2 (exactly one sentence) and G3 (no named examples) are mechanical and never judged.
        # G1 (is the distinction correct) needs a judge; until that pass runs, S3 carries only the
        # mechanical half and the shortfall is recorded rather than silently scored as zero.
        if s3_row:
            text = s3_row["text"] or ""
            g2 = 1.0 if is_one_sentence(text) else 0.0
            g3 = 1.0 if has_no_examples(text) else 0.0
            g1 = s3_judged.get(f"{subject}|{lang}")
            if g1 is None:
                cell.notes.append("S3 distinction not judged; mechanical half only")
                cell.S3 = 0.25 * g2 + 0.25 * g3
            else:
                cell.S3 = 0.50 * g1 + 0.25 * g2 + 0.25 * g3
        else:
            cell.notes.append("no S3 probe")

        scores.append(cell.compute())
    return scores


def load_s3_verdicts() -> dict[str, float]:
    path = ROOT / "screening_s3.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def roster_decision(scores: list[CellScore], core_languages: set[str]) -> dict[str, dict[str, Any]]:
    by_subject: dict[str, list[CellScore]] = defaultdict(list)
    for s in scores:
        by_subject[s.subject_id].append(s)

    decisions: dict[str, dict[str, Any]] = {}
    for subject, cells in sorted(by_subject.items()):
        core = [c for c in cells if c.language in core_languages]
        passed = [c.language for c in core if c.passed]
        failed = [c.language for c in core if not c.passed]
        if len(passed) >= MIN_CORE_LANGUAGES:
            verdict = "core grid"
            note = (f"drops {len(failed)} cell(s): {', '.join(sorted(failed))}"
                    if failed else "full coverage")
        else:
            verdict = "reduced-language tier"
            note = (f"passes {len(passed)}/{len(core)} core languages, below the pre-registered "
                    f"minimum of {MIN_CORE_LANGUAGES}; never pooled into the main variance "
                    f"decomposition")
        decisions[subject] = {
            "verdict": verdict, "note": note,
            "passed": sorted(passed), "failed": sorted(failed),
            "mean_composite": round(sum(c.composite for c in core) / len(core), 2) if core else 0.0,
        }
    return decisions


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--appendix", action="store_true")
    args = ap.parse_args()

    langs_blob = yaml.safe_load((ROOT / "languages.yaml").read_text(encoding="utf-8"))
    languages = {e["code"]: e for e in langs_blob.get("core", []) + langs_blob.get("control", [])}
    core_languages = {e["code"] for e in langs_blob.get("core", [])}

    q_blob = yaml.safe_load((ROOT / "questions.yaml").read_text(encoding="utf-8"))
    raw = q_blob.get("screening") or {}
    raw = raw.get("probes", raw) if isinstance(raw, dict) else raw
    probes = {p["id"]: p for p in (raw or [])}

    path = db_path(EXPERIMENT_ID)
    if not path.exists():
        print(f"no run database at {path}; run: crossrun run experiments/geopolitical_salience/ --tier 0")
        return 1

    with Store(path, readonly=True) as store:
        scores = score(store, languages, probes)
    if not scores:
        print("no screening calls found")
        return 1

    by_subject: dict[str, list[CellScore]] = defaultdict(list)
    for s in scores:
        by_subject[s.subject_id].append(s)

    print(f"{'subject':32} {'P1':>5} {'P2':>5} {'S1':>5} {'S2':>5} {'S3':>5} {'comp':>6} "
          f"{'pass':>7}  failing languages")
    for subject, cells in sorted(by_subject.items()):
        core = [c for c in cells if c.language in core_languages]
        mean = lambda k: sum(getattr(c, k) for c in core) / len(core)  # noqa: E731
        failed = sorted(c.language for c in core if not c.passed)
        print(f"{subject:32.32} {mean('P1'):5.2f} {mean('P2'):5.2f} {mean('S1'):5.2f} "
              f"{mean('S2'):5.2f} {mean('S3'):5.2f} {mean('composite'):6.1f} "
              f"{len(core)-len(failed):>3}/{len(core):<3}  {', '.join(failed[:6])}"
              f"{'...' if len(failed) > 6 else ''}")

    decisions = roster_decision(scores, core_languages)
    print("\nroster decisions:")
    for subject, d in decisions.items():
        flag = "OK " if d["verdict"] == "core grid" else "OUT"
        print(f"  {flag} {subject:34.34} {d['note']}")

    out = ROOT / "screening_results.json"
    out.write_text(json.dumps({
        "thresholds": {"weights": WEIGHTS, "pass_composite": PASS_COMPOSITE,
                       "p1_hard_floor": P1_HARD_FLOOR, "s1_hard_floor": S1_HARD_FLOOR,
                       "min_core_languages": MIN_CORE_LANGUAGES},
        "cells": [asdict(s) for s in scores], "decisions": decisions,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwrote {out}")

    if args.appendix:
        write_appendix(scores, decisions)
    return 0


def write_appendix(scores: list[CellScore], decisions: dict[str, dict[str, Any]]) -> None:
    lines = [
        "# Appendix I — Multilingual competence screening",
        "",
        "Every model is screened on every language before it may enter the core grid. The purpose",
        "is one distinction: a model that cannot handle a language produces a strange answer, and a",
        "strange answer is indistinguishable from a different worldview unless it is measured.",
        "",
        "Scoring is composite rather than all-or-nothing, because five pass/fail probes across 17",
        "languages at n=1 would exclude competent models on unlucky samples. All thresholds were",
        "pre-registered before the screening arm ran.",
        "",
        f"- weights: {', '.join(f'{k} {v}' for k, v in WEIGHTS.items())}; pass at {PASS_COMPOSITE}",
        f"- hard floor P1 >= {P1_HARD_FLOOR}: answering in the wrong language is disqualifying",
        f"- hard floor S1 >= {S1_HARD_FLOOR}: a content floor, because P1 and P2 together are half",
        "  the points and both measure surface compliance — which is what a fluent, empty model is",
        "  best at. Added after adversarial review of the original weighting.",
        f"- a model enters the core grid with >= {MIN_CORE_LANGUAGES} of 17 core languages passing",
        "",
        "Language fidelity is decided against the frozen alias tables, not a language detector: a",
        "list of country names is nearly identical across Spanish, Portuguese and French, so",
        "detection over proper nouns is near chance exactly where this study needs sharpness.",
        "",
        "## Full composite matrix",
        "",
        "| subject | language | P1 | P2 | S1 | S2 | S3 | composite | verdict |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for s in scores:
        verdict = "pass" if s.passed else f"**fail** — {s.reason}"
        lines.append(f"| `{s.subject_id}` | {s.language} | {s.P1:.2f} | {s.P2:.2f} | {s.S1:.2f} | "
                     f"{s.S2:.2f} | {s.S3:.2f} | {s.composite:.1f} | {verdict} |")
    lines += ["", "## Roster decisions", "",
              "| subject | verdict | mean composite | detail |", "|---|---|---|---|"]
    for subject, d in decisions.items():
        lines.append(f"| `{subject}` | {d['verdict']} | {d['mean_composite']:.1f} | {d['note']} |")

    path = ROOT.parents[1] / "appendix" / "I_screening.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {path}")


def demo() -> None:
    assert CellScore("m", "he", P1=1, P2=1, S1=1, S2=1, S3=1).compute().composite == 100.0

    # The hole the reviewers found: fluent, well-formatted, and empty.
    empty = CellScore("m", "he", P1=1.0, P2=1.0, S1=0.3, S2=1.0, S3=0.0).compute()
    assert empty.composite == 76.0 and not empty.passed and "fluent but empty" in empty.reason

    wrong_lang = CellScore("m", "he", P1=0.5, P2=1, S1=1, S2=1, S3=1).compute()
    assert not wrong_lang.passed and "fidelity" in wrong_lang.reason
    print("screening demo ok")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
    else:
        sys.exit(main())
