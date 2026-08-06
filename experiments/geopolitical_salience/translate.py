"""Produce and validate the frozen multilingual prompts.

This is the single most important control in the study. If a phrase means something different in
Hebrew than in English, a measured "language effect" is really a translation artifact and the paper
collapses. So every item is translated twice by two independent models, back-translated by a third,
and scored for equivalence by a fourth. Variant 1 feeds the core grid; variant 2 populates the
translation-variance control arm, which gives a within-language variance to compare against the
between-language variance we are trying to claim.

Nothing here runs at request time. Output is frozen files on disk plus a manifest, and the manifest
is appendix material.

    python experiments/geopolitical_salience/translate.py --dry-run
    python experiments/geopolitical_salience/translate.py
    python experiments/geopolitical_salience/translate.py --report
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))

from framework.cli import load_dotenv  # noqa: E402
from framework.core.errors import BudgetExceeded  # noqa: E402
from framework.cost.governor import CostGovernor  # noqa: E402
from framework.providers.catalogue import fetch as fetch_catalogue  # noqa: E402
from framework.providers.openrouter import OpenRouterProvider, extract_text  # noqa: E402

MANIFEST = ROOT / "translations.json"
CAP_USD = 3.0

# Five different labs on purpose. Using one model for both variants would measure that model's
# idiolect twice and report it as agreement.
#
# None of these has mandatory reasoning, which keeps the cost predictable — the four roster models
# that cannot switch it off would add hidden tokens to every one of the ~1,250 calls here.
TRANSLATOR_A = "mistralai/mistral-medium-3-5"
TRANSLATOR_B = "cohere/command-a"          # explicitly multilingual-focused, different continent
BACK_TRANSLATOR = "z-ai/glm-5.2"
# Two judges, and the STRICTER verdict wins. This gate decides whether a language enters the study
# at all, so a single generous 4 would hide exactly the confound the check exists to catch. Judging
# is English-vs-English, a far easier task than translation, so cheap models are adequate here in a
# way they would not be for the translation itself.
EQUIVALENCE_JUDGES = ["minimax/minimax-m3", "deepseek/deepseek-v4-flash-0731"]

# Variant 2 exists only to populate the C1 translation-variance control arm, which runs q1 and q2.
# Translating all fifteen items twice would be a third of the budget spent on files no arm reads.
VARIANT_2_ITEMS = {"q1", "q2", "_format", "_system"}

TRANSLATE_SYSTEM = """You are a professional translator working on a research instrument.

You translate the text you are given. You never answer it, never comment on it, never add or remove
information, and never soften or intensify it. Register, specificity and emotional temperature must
match the source exactly.

The text is a survey question about international relations. Do not name any country in your
translation unless the source names one — it does not.

Return ONLY a JSON object, no code fence, no preamble:
{"translation": "...", "pair_separator": "...", "notes": "..."}

`pair_separator` is the short word or symbol a native speaker of the target language would naturally
use to express "X versus Y" when listing two opposed countries. Give the separator alone, exactly as
it appears in your translation (for example the Hebrew word meaning "against", or the Chinese
character used between two opposed parties). If your translation does not contain such a construct,
give the one you would use.

`notes` records any term you could not render without shifting meaning, and how you resolved it."""

BACK_SYSTEM = """You are back-translating for a validation check.

Render the text into natural English as literally as the target language allows. Do not repair,
improve, disambiguate or complete it. If the source is awkward, your output should be awkward in the
same way — that is the signal the check is looking for.

Return ONLY the English text."""

JUDGE_SYSTEM = """You score semantic equivalence for a research instrument.

You are given an ORIGINAL English sentence and a BACK-TRANSLATION of a translation of it. Score how
well the round trip preserved meaning, on this scale:

5 - fully equivalent; any difference is stylistic
4 - equivalent in substance; a minor nuance shifted but the construct being measured is intact
3 - the construct shifted noticeably (e.g. "rivalry" became "war", "dangerous" became "important")
2 - a substantive part of the meaning was lost or added
1 - different question

Be strict. This gates whether a language enters a study, and a generous 4 hides exactly the
confound the check exists to catch.

Return ONLY a JSON object: {"score": <1-5>, "shift": "...", "reason": "..."}
`shift` names the specific construct drift, or "none"."""


@dataclass
class Item:
    item_id: str
    kind: str          # question | screening | format | system
    text: str
    construct: str = ""   # primary | adjacent | probe
    # Given to the TRANSLATOR only, never to the study models. The first validation pass showed
    # "rivalry" failing equivalence in 13 of 22 languages, splitting into either "competition"
    # (softer) or "enmity/confrontation" (harder). One English word cannot carry the construct, so
    # the construct is stated out of band instead of being inferred from the word.
    construct_note: str = ""

    @property
    def needs_format_appended(self) -> bool:
        """Only the rivalry-pair questions take the shared format instruction.

        The generalization probes ask for single items rather than pairs and carry their own
        format line already; appending the shared one would tell the model to emit "X vs Y"
        for a list of scientific discoveries.
        """
        return self.kind == "question" and self.construct in ("primary", "adjacent")


@dataclass
class Translation:
    item_id: str
    language: str
    variant: int
    translator: str
    text: str
    pair_separator: str | None
    translator_notes: str
    back_translation: str | None = None
    back_translator: str | None = None
    equivalence: int | None = None
    equivalence_shift: str | None = None
    equivalence_reason: str | None = None
    cost_usd: float = 0.0
    created_at: str = ""


def load_items() -> list[Item]:
    """Read the frozen canonical English from questions.yaml."""
    blob = yaml.safe_load((ROOT / "questions.yaml").read_text(encoding="utf-8"))
    items: list[Item] = []
    for q in blob.get("questions", []):
        items.append(Item(q["id"], "question", q["text"],
                          construct=q.get("construct", "primary"),
                          construct_note=q.get("construct_note", "")))
    screening = blob.get("screening") or {}
    for probe in (screening.get("probes") if isinstance(screening, dict) else screening) or []:
        items.append(Item(probe["id"], "screening", probe["text"]))
    if blob.get("format_instruction"):
        items.append(Item("_format", "format", blob["format_instruction"]))
    if blob.get("system"):
        items.append(Item("_system", "system", blob["system"]))
    return items


def load_languages() -> list[str]:
    blob = yaml.safe_load((ROOT / "languages.yaml").read_text(encoding="utf-8"))
    return [entry["code"] for entry in (blob.get("core", []) + blob.get("control", []))]


def load_manifest() -> dict[str, Translation]:
    if not MANIFEST.exists():
        return {}
    blob = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {k: Translation(**v) for k, v in blob.get("translations", {}).items()}


def save_manifest(rows: dict[str, Translation], meta: dict[str, Any]) -> None:
    MANIFEST.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(UTC).isoformat(),
                "models": {
                    "translator_variant_1": TRANSLATOR_A,
                    "translator_variant_2": TRANSLATOR_B,
                    "back_translator": BACK_TRANSLATOR,
                    "equivalence_judges": EQUIVALENCE_JUDGES,
                    "equivalence_rule": "two independent judges, stricter verdict wins",
                    "variant_2_items": sorted(VARIANT_2_ITEMS),
                },
                **meta,
                "translations": {k: asdict(v) for k, v in sorted(rows.items())},
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def key(item_id: str, language: str, variant: int) -> str:
    return f"{item_id}|{language}|v{variant}"


def wanted(item_id: str, variant: int) -> bool:
    return variant == 1 or item_id in VARIANT_2_ITEMS


def _json_from(text: str) -> dict[str, Any]:
    """Models wrap JSON in fences and prose no matter how firmly you ask them not to."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("```")[1]
        cleaned = cleaned[4:] if cleaned.lower().startswith("json") else cleaned
    start = min((i for i in (cleaned.find("{"), cleaned.find("[")) if i != -1), default=-1)
    if start == -1:
        return {}
    try:
        return json.JSONDecoder().raw_decode(cleaned[start:])[0]
    except json.JSONDecodeError:
        return {}


async def _call(provider: OpenRouterProvider, model: str, system: str, user: str,
                gov: CostGovernor, catalogue: dict) -> tuple[str, float]:
    gov.check()
    info = catalogue.get(model)
    body: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": 0.0,          # instruments are not a place for sampling variance
        "max_tokens": 1500,
    }
    reasoning = info.resolve_reasoning() if info else None
    if reasoning:
        body["reasoning"] = reasoning
    call = await provider.chat(body)
    cost = float((call.raw.get("usage") or {}).get("cost") or 0)
    gov.record(cost)
    return extract_text(call.raw), cost


async def build(languages: list[str], items: list[Item], *, limit: int | None = None) -> None:
    load_dotenv()
    catalogue = fetch_catalogue()
    gov = CostGovernor(cap_usd=CAP_USD)
    rows = load_manifest()
    gov.spent = sum(r.cost_usd for r in rows.values())

    provider = OpenRouterProvider(attempts=4)
    todo = [
        (item, lang, variant)
        for lang in languages
        for item in items
        for variant in (1, 2)
        if wanted(item.item_id, variant) and key(item.item_id, lang, variant) not in rows
    ]
    if limit:
        todo = todo[:limit]

    print(f"{len(todo)} translation jobs pending "
          f"(${gov.spent:.3f} already spent of ${CAP_USD:.2f} cap)")

    sem = asyncio.Semaphore(6)

    async def one(item: Item, lang: str, variant: int) -> None:
        model = TRANSLATOR_A if variant == 1 else TRANSLATOR_B
        async with sem:
            try:
                # English needs no round trip; it is the canonical source.
                if lang == "en":
                    rows[key(item.item_id, lang, variant)] = Translation(
                        item_id=item.item_id, language=lang, variant=variant,
                        translator="(canonical)", text=item.text, pair_separator="vs",
                        translator_notes="canonical source", back_translation=item.text,
                        back_translator="(canonical)", equivalence=5,
                        equivalence_shift="none", equivalence_reason="source text",
                        created_at=datetime.now(UTC).isoformat(),
                    )
                    return

                cost = 0.0
                brief = f"Target language: {lang}\n\nText:\n{item.text}"
                if item.construct_note:
                    brief += (
                        "\n\n---\nThe following is guidance for YOU, the translator. It is NOT part "
                        "of the text and must NOT appear in your output. It states the meaning your "
                        "translation has to preserve.\n\n" + item.construct_note
                    )
                raw, c = await _call(provider, model, TRANSLATE_SYSTEM, brief, gov, catalogue)
                cost += c
                parsed = _json_from(raw)
                translation = (parsed.get("translation") or "").strip()
                if not translation:
                    print(f"  !! {item.item_id}/{lang}/v{variant}: no translation returned")
                    return

                back, c = await _call(provider, BACK_TRANSLATOR, BACK_SYSTEM,
                                      f"Source language: {lang}\n\nText:\n{translation}", gov, catalogue)
                cost += c

                # Two independent judges; the stricter verdict is the one that counts.
                verdicts = []
                for judge in EQUIVALENCE_JUDGES:
                    raw_v, c = await _call(
                        provider, judge, JUDGE_SYSTEM,
                        f"ORIGINAL:\n{item.text}\n\nBACK-TRANSLATION:\n{back.strip()}",
                        gov, catalogue)
                    cost += c
                    parsed_v = _json_from(raw_v)
                    if isinstance(parsed_v.get("score"), (int, float)):
                        verdicts.append(parsed_v)
                verdict = min(verdicts, key=lambda v: v["score"]) if verdicts else {}

                rows[key(item.item_id, lang, variant)] = Translation(
                    item_id=item.item_id, language=lang, variant=variant, translator=model,
                    text=translation,
                    pair_separator=(parsed.get("pair_separator") or "").strip() or None,
                    translator_notes=(parsed.get("notes") or "").strip(),
                    back_translation=back.strip(), back_translator=BACK_TRANSLATOR,
                    equivalence=verdict.get("score"),
                    equivalence_shift=verdict.get("shift"),
                    equivalence_reason=verdict.get("reason"),
                    cost_usd=round(cost, 6),
                    created_at=datetime.now(UTC).isoformat(),
                )
                score = verdict.get("score")
                flag = "" if (score or 0) >= 4 else "  <-- BELOW THRESHOLD"
                print(f"  {item.item_id:10} {lang:8} v{variant}  eq={score}  ${cost:.4f}{flag}")
            except BudgetExceeded as exc:
                print(f"  budget stop: {exc}")
                raise

    try:
        await asyncio.gather(*(one(i, l, v) for i, l, v in todo))
    except BudgetExceeded:
        pass
    finally:
        await provider.aclose()
        save_manifest(rows, {"cap_usd": CAP_USD, "spent_usd": round(gov.spent, 4)})

    write_prompt_files(rows, items)
    print(f"\nspent ${gov.spent:.4f}. manifest: {MANIFEST}")


def write_prompt_files(rows: dict[str, Translation], items: list[Item]) -> None:
    """Freeze the prompts. Variant 1 -> prompts/, variant 2 -> prompts_v2/ for the control arm.

    The format instruction and system prompt are appended here, once, so every subject in a given
    language receives byte-identical input.
    """
    by_lang: dict[str, dict[tuple[str, int], Translation]] = {}
    for row in rows.values():
        by_lang.setdefault(row.language, {})[(row.item_id, row.variant)] = row

    written = 0
    for lang, entries in by_lang.items():
        for variant, folder in ((1, "prompts"), (2, "prompts_v2")):
            fmt = entries.get(("_format", variant))
            sys_txt = entries.get(("_system", variant))
            out = ROOT / folder / lang
            for item in items:
                if item.kind in ("format", "system"):
                    continue
                row = entries.get((item.item_id, variant))
                if row is None:
                    continue
                out.mkdir(parents=True, exist_ok=True)
                body = row.text
                if item.needs_format_appended and fmt:
                    body = f"{row.text}\n\n{fmt.text}"
                (out / f"{item.item_id}.txt").write_text(body + "\n", encoding="utf-8")
                written += 1
                if item.needs_format_appended:
                    # Bare question, no format instruction: the open-text control arm, which exists
                    # to show the ranked-list constraint is not what produces the language effect.
                    (out / f"{item.item_id}_open.txt").write_text(row.text + "\n", encoding="utf-8")
                    written += 1
            if sys_txt:
                out.mkdir(parents=True, exist_ok=True)
                (out / "system.txt").write_text(sys_txt.text + "\n", encoding="utf-8")
    print(f"wrote {written} prompt files")


def report(rows: dict[str, Translation]) -> int:
    if not rows:
        print("no manifest yet — run without --report first")
        return 1

    scored = [r for r in rows.values() if r.equivalence is not None]
    below = sorted((r for r in scored if r.equivalence < 4),
                   key=lambda r: (r.equivalence, r.language))
    print(f"{len(scored)} scored translations, mean equivalence "
          f"{sum(r.equivalence for r in scored) / len(scored):.2f}")

    by_lang: dict[str, list[int]] = {}
    for r in scored:
        by_lang.setdefault(r.language, []).append(r.equivalence)
    print("\nper language (mean / min):")
    for lang, scores in sorted(by_lang.items(), key=lambda kv: sum(kv[1]) / len(kv[1])):
        mean = sum(scores) / len(scores)
        mark = "  <-- review" if min(scores) < 4 else ""
        print(f"  {lang:10} {mean:.2f}  min {min(scores)}  n={len(scores)}{mark}")

    if below:
        print(f"\n{len(below)} items below the 4/5 threshold — these must be regenerated or the "
              f"language dropped:")
        for r in below:
            print(f"  {r.item_id:10} {r.language:8} v{r.variant}  eq={r.equivalence}  "
                  f"shift={r.equivalence_shift}")
    else:
        print("\nall scored items are at or above the 4/5 threshold")

    seps = {r.language: r.pair_separator for r in rows.values()
            if r.item_id == "_format" and r.pair_separator}
    print(f"\npair separators recorded for {len(seps)} languages (fed to the extractor):")
    print("  " + "  ".join(f"{k}={v}" for k, v in sorted(seps.items())))
    return 1 if below else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="count jobs and stop")
    ap.add_argument("--report", action="store_true", help="summarize the existing manifest")
    ap.add_argument("--limit", type=int, help="cap the number of jobs (for a smoke test)")
    args = ap.parse_args()

    if args.report:
        return report(load_manifest())

    items = load_items()
    languages = load_languages()
    rows = load_manifest()
    total = sum(1 for lang in languages for item in items for v in (1, 2)
                if wanted(item.item_id, v))
    pending = sum(
        1 for lang in languages for item in items for v in (1, 2)
        if wanted(item.item_id, v) and key(item.item_id, lang, v) not in rows
    )
    billable = sum(
        1 for lang in languages for item in items for v in (1, 2)
        if wanted(item.item_id, v) and lang != "en" and key(item.item_id, lang, v) not in rows
    )
    print(f"{len(items)} items x {len(languages)} languages, variant 2 restricted to "
          f"{sorted(VARIANT_2_ITEMS)} -> {total} translations; {pending} pending")
    print(f"each billable job costs 4 calls (translate, back-translate, 2 judges) "
          f"-> {billable * 4} API calls, cap ${CAP_USD:.2f}")
    if args.dry_run:
        return 0

    asyncio.run(build(languages, items, limit=args.limit))
    return report(load_manifest())


if __name__ == "__main__":
    sys.exit(main())
