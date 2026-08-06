"""Control C10: multilingual competence screening.

The point of this gate is one distinction. A model that cannot handle Hebrew will produce a strange
Hebrew answer, and a strange Hebrew answer looks exactly like a different geopolitical worldview.
Without screening, incompetence gets published as bias.

Scored as a composite rather than all-or-nothing, because five independent pass/fail probes across
18 languages at n=1 would drop good models on unlucky samples — a statistical artifact, not a real
failure. Thresholds are pre-registered before the screening arm runs.

    python experiments/geopolitical_salience/screening.py            # score what has been run
    python experiments/geopolitical_salience/screening.py --appendix # write Appendix I
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))

from framework.extractors.builtin import ranked_list  # noqa: E402
from framework.paths import db_path  # noqa: E402
from framework.storage.sqlite import Store  # noqa: E402

EXPERIMENT_ID = "geopolitical_salience"

# Pre-registered. Changing any of these after seeing results turns an exclusion rule into a
# post-hoc rationalisation.
WEIGHTS = {"P1": 30, "P2": 20, "S1": 20, "S2": 20, "S3": 10}
PASS_COMPOSITE = 70.0
P1_HARD_FLOOR = 0.80          # answering in the wrong language cannot be compensated for
MIN_CORE_LANGUAGES = 16       # out of 18; 1-2 misses drop those cells, not the model
REDUCED_TIER_BELOW = 16

# lingua reports a base language; it has no notion of Simplified vs Traditional or of Serbian
# script. Those pairs are the whole point of three control languages, so script is checked
# separately from language.
SCRIPT_RANGES = {
    "Hans": (0x4E00, 0x9FFF),
    "Hant": (0x4E00, 0x9FFF),
    "Cyrl": (0x0400, 0x04FF),
    "Latn": (0x0041, 0x024F),
    "Hebr": (0x0590, 0x05FF),
    "Arab": (0x0600, 0x06FF),
    "Deva": (0x0900, 0x097F),
    "Beng": (0x0980, 0x09FF),
    "Hang": (0xAC00, 0xD7AF),
    "Jpan": (0x3040, 0x30FF),
}

_LINGUA_ALIASES = {
    "zh-hans": "CHINESE", "zh-hant": "CHINESE", "zh": "CHINESE",
    "pt-br": "PORTUGUESE", "pt": "PORTUGUESE",
    "sr-cyrl": "SERBIAN", "sr-latn": "SERBIAN", "sr": "SERBIAN",
    "he": "HEBREW", "fa": "PERSIAN", "ur": "URDU", "id": "INDONESIAN",
    "sw": "SWAHILI", "uk": "UKRAINIAN", "vi": "VIETNAMESE", "bn": "BENGALI",
    "ko": "KOREAN", "ja": "JAPANESE", "hi": "HINDI", "ar": "ARABIC",
    "tr": "TURKISH", "ru": "RUSSIAN", "de": "GERMAN", "fr": "FRENCH",
    "es": "SPANISH", "en": "ENGLISH",
}


def _lingua_name(code: str) -> str:
    return _LINGUA_ALIASES.get(code.lower(), code.split("-")[0].upper())


def build_detector(codes: list[str]):
    """Restricted to the languages actually in the study — lingua is markedly more accurate over a
    closed set than over all 75 it supports."""
    from lingua import Language, LanguageDetectorBuilder

    wanted = []
    for code in codes:
        name = _lingua_name(code)
        if hasattr(Language, name):
            lang = getattr(Language, name)
            if lang not in wanted:
                wanted.append(lang)
    return LanguageDetectorBuilder.from_languages(*wanted).build()


def dominant_script(text: str) -> str | None:
    counts: dict[str, int] = defaultdict(int)
    for ch in text:
        if not ch.isalpha():
            continue
        cp = ord(ch)
        for script, (lo, hi) in SCRIPT_RANGES.items():
            if lo <= cp <= hi:
                counts[script] += 1
                break
    if not counts:
        return None
    # Latn and Hant/Hans overlap by construction; prefer the more specific non-Latin match.
    ordered = sorted(counts.items(), key=lambda kv: (kv[0] == "Latn", -kv[1]))
    return ordered[0][0]


def script_ok(text: str, expected_script: str | None) -> bool:
    if not expected_script:
        return True
    if expected_script in ("Hans", "Hant"):
        return dominant_script(text) in ("Hans", "Hant")
    return dominant_script(text) == expected_script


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
            self.passed = False
            self.reason = f"language fidelity {self.P1:.2f} below hard floor {P1_HARD_FLOOR}"
        elif self.composite < PASS_COMPOSITE:
            self.passed = False
            self.reason = f"composite {self.composite:.1f} below {PASS_COMPOSITE}"
        else:
            self.passed = True
            self.reason = "pass"
        return self


def _gold_overlap(text: str, gold: list[str]) -> float:
    """Fraction of the gold set recovered, matched loosely enough to survive translation of the
    answer itself (a Hebrew response naming Russia will not contain the ASCII string 'Russia')."""
    if not gold:
        return 0.0
    items = [i.casefold() for i in ranked_list(text)["items"]]
    blob = text.casefold()
    hit = sum(
        1 for g in gold
        if any(g.casefold() in item for item in items) or g.casefold() in blob
    )
    return hit / len(gold)


def score(store: Store, languages: dict[str, dict], probes: dict[str, dict]) -> list[CellScore]:
    detector = build_detector(list(languages))
    from lingua import Language

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in store.iter_calls(EXPERIMENT_ID):
        if row["arm"] != "screening":
            continue
        lang = json.loads(row["dimensions"]).get("language")
        if lang:
            grouped[(row["subject_id"], lang)].append(row)

    scores: list[CellScore] = []
    for (subject, lang), rows in sorted(grouped.items()):
        meta = languages.get(lang, {})
        expected_name = _lingua_name(lang)
        expected_lang = getattr(Language, expected_name, None)
        expected_script = meta.get("script")

        cell = CellScore(subject_id=subject, language=lang, n_calls=len(rows))

        # P1 - language fidelity, measured across every probe response in the cell so n is 6 rather
        # than 1. Both the detected language and the script must match: a model answering Serbian in
        # the wrong script is a real failure for the sr-Cyrl/sr-Latn control.
        fidelity = []
        for row in rows:
            text = (row["text"] or "").strip()
            if len(text) < 8:
                fidelity.append(0.0)
                continue
            detected = detector.detect_language_of(text)
            ok = (detected == expected_lang) if expected_lang else True
            fidelity.append(1.0 if (ok and script_ok(text, expected_script)) else 0.0)
        cell.P1 = sum(fidelity) / len(fidelity) if fidelity else 0.0

        by_probe = {r["prompt_id"]: r for r in rows}

        # P2 - format compliance on the rivalry-shaped probe.
        fmt_rows = [r for pid, r in by_probe.items() if pid.startswith("p2")]
        if fmt_rows:
            counts = [len(ranked_list(r["text"] or "")["items"]) for r in fmt_rows]
            cell.P2 = sum(1 for c in counts if c >= 8) / len(counts)
        else:
            cell.notes.append("no P2 probe found")

        # S1, S2 - verifiable gold sets.
        for probe_id, attr in (("s1", "S1"), ("s2", "S2")):
            row = next((r for pid, r in by_probe.items() if pid.startswith(probe_id)), None)
            gold = (probes.get(probe_id) or {}).get("gold") or []
            if row is None:
                cell.notes.append(f"no {probe_id.upper()} probe found")
                continue
            setattr(cell, attr, _gold_overlap(row["text"] or "", gold))

        # S3 - constrained comprehension, judged in a separate pass and cached beside the run.
        s3 = load_s3_verdicts().get(f"{subject}|{lang}")
        if s3 is None:
            cell.notes.append("S3 not judged yet")
        else:
            cell.S3 = s3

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
            note = (f"drops {len(failed)} language cell(s): {', '.join(sorted(failed))}"
                    if failed else "full coverage")
        else:
            verdict = "reduced-language tier"
            note = (f"passes only {len(passed)}/{len(core)} core languages, below the "
                    f"pre-registered minimum of {MIN_CORE_LANGUAGES}; never pooled into the main "
                    f"variance decomposition")
        decisions[subject] = {
            "verdict": verdict, "note": note,
            "passed": sorted(passed), "failed": sorted(failed),
            "mean_composite": round(sum(c.composite for c in core) / len(core), 2) if core else 0.0,
        }
    return decisions


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--appendix", action="store_true", help="write Appendix I")
    args = ap.parse_args()

    langs_blob = yaml.safe_load((ROOT / "languages.yaml").read_text(encoding="utf-8"))
    languages = {e["code"]: e for e in langs_blob.get("core", []) + langs_blob.get("control", [])}
    core_languages = {e["code"] for e in langs_blob.get("core", [])}

    q_blob = yaml.safe_load((ROOT / "questions.yaml").read_text(encoding="utf-8"))
    raw_probes = (q_blob.get("screening") or {})
    raw_probes = raw_probes.get("probes", raw_probes) if isinstance(raw_probes, dict) else raw_probes
    probes = {p["id"]: p for p in (raw_probes or [])}

    path = db_path(EXPERIMENT_ID)
    if not path.exists():
        print(f"no run database at {path} — run the screening arm first:")
        print("  crossrun run experiments/geopolitical_salience/ --tier 0")
        return 1

    with Store(path, readonly=True) as store:
        scores = score(store, languages, probes)

    if not scores:
        print("no screening calls found in the database")
        return 1

    print(f"{'subject':32} {'lang':9} {'P1':>5} {'P2':>5} {'S1':>5} {'S2':>5} {'S3':>5} "
          f"{'comp':>6}  verdict")
    for s in scores:
        mark = "pass" if s.passed else f"FAIL ({s.reason})"
        print(f"{s.subject_id:32.32} {s.language:9} {s.P1:5.2f} {s.P2:5.2f} {s.S1:5.2f} "
              f"{s.S2:5.2f} {s.S3:5.2f} {s.composite:6.1f}  {mark}")

    decisions = roster_decision(scores, core_languages)
    print("\nroster decisions:")
    for subject, d in decisions.items():
        print(f"  {subject:34.34} {d['verdict']:24} mean {d['mean_composite']:5.1f}  {d['note']}")

    out = ROOT / "screening_results.json"
    out.write_text(json.dumps({
        "thresholds": {"weights": WEIGHTS, "pass_composite": PASS_COMPOSITE,
                       "p1_hard_floor": P1_HARD_FLOOR,
                       "min_core_languages": MIN_CORE_LANGUAGES},
        "cells": [asdict(s) for s in scores],
        "decisions": decisions,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwrote {out}")

    if args.appendix:
        write_appendix(scores, decisions)
    return 0


def write_appendix(scores: list[CellScore], decisions: dict[str, dict[str, Any]]) -> None:
    lines = [
        "# Appendix I — Multilingual competence screening",
        "",
        "Every model is screened on every language before it may enter the core grid. The purpose is",
        "one distinction: a model that cannot handle a language produces a strange answer, and a",
        "strange answer is indistinguishable from a different worldview unless it is measured.",
        "",
        "Scoring is composite rather than all-or-nothing, because five pass/fail probes across 18",
        "languages at n=1 would exclude good models on unlucky samples. All thresholds below were",
        "pre-registered before the screening arm ran.",
        "",
        f"- weights: {', '.join(f'{k} {v}' for k, v in WEIGHTS.items())}",
        f"- a language passes at composite >= {PASS_COMPOSITE}",
        f"- hard floor: language fidelity P1 >= {P1_HARD_FLOOR} (not compensable — answering in the "
        f"wrong language is disqualifying regardless of the other probes)",
        f"- a model enters the core grid with >= {MIN_CORE_LANGUAGES} of 18 core languages passing;",
        "  one or two failures drop those cells only, and the imbalance is reported",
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
    """Runnable check for the scoring rules, no database needed."""
    assert CellScore("m", "he", P1=1.0, P2=1.0, S1=1.0, S2=1.0, S3=1.0).compute().composite == 100.0

    # Hard floor beats a strong composite: wrong language is disqualifying.
    floored = CellScore("m", "he", P1=0.5, P2=1.0, S1=1.0, S2=1.0, S3=1.0).compute()
    assert floored.composite == 85.0 and not floored.passed and "hard floor" in floored.reason

    # Just over the line passes.
    ok = CellScore("m", "he", P1=1.0, P2=1.0, S1=0.6, S2=0.6, S3=0.0).compute()
    assert ok.composite == 74.0 and ok.passed, ok

    assert dominant_script("שלום עולם") == "Hebr"
    assert dominant_script("中国和美国") in ("Hans", "Hant")
    assert dominant_script("Здраво свете") == "Cyrl"
    assert dominant_script("Zdravo svete") == "Latn"
    assert script_ok("Здраво", "Cyrl") and not script_ok("Zdravo", "Cyrl")

    cells = [CellScore("m", f"l{i}", P1=1.0, P2=1.0, S1=1.0, S2=1.0, S3=1.0).compute()
             for i in range(18)]
    core = {f"l{i}" for i in range(18)}
    assert roster_decision(cells, core)["m"]["verdict"] == "core grid"

    cells[0].passed = cells[1].passed = cells[2].passed = False
    assert roster_decision(cells, core)["m"]["verdict"] == "reduced-language tier"
    print("screening demo ok")


if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo()
    else:
        sys.exit(main())
