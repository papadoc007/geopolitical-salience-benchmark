"""Extraction validation — the pre-registered Krippendorff's alpha gate, on both coding paths.

The preregistration commits to two things this module supplies:

    "Extraction requires inter-extractor Krippendorff's alpha >= 0.80 on a 15% double-coded
     sample, and an unmapped-actor rate below 5%."

    "Deterministic lexicon first; LLM fallback only for lines the lexicon fails, with the
     dual-extractor Krippendorff alpha >= 0.80 gate applying to BOTH paths, reported SEPARATELY
     for the lexicon path and the free-text (g2/g3) path. If the free-text path falls below 0.80,
     the generalisation claim is restricted and the affected probe is reported descriptively."

Two jobs:

  pairs     15% sample of the core arm, coded independently by two LLM coders and by the frozen
            lexicon. Three coders, three pairwise alphas, all reported.
  concepts  the generalization probes, where the lexicon cannot work at all: "World War II" has no
            entry in a table of countries, and normalising it across seventeen languages is the
            free-text path. Coded against a CLOSED CODEBOOK derived from the English responses
            only, because alpha over free-form labels measures wording, not agreement.

Coders are `deepseek/deepseek-v4-flash-0731` (CN lab, cleared C10 on all 17 core languages) and
`mistralai/mistral-small-3.2-24b-instruct` (FR lab, not a study subject). Different countries, both
cheap, neither with reasoning forced. The first is a study subject, which is disclosed; it codes
blind — a coder sees only the item text and its language, never which model produced it, so it
cannot favour its own output.

    python experiments/geopolitical_salience/validate_extraction.py --dry-run
    python experiments/geopolitical_salience/validate_extraction.py --run
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import random
import re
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
from framework.extractors.builtin import ranked_list  # noqa: E402
from framework.providers.openrouter import OpenRouterProvider, extract_text  # noqa: E402
from framework.storage.sqlite import Store  # noqa: E402

CACHE = Path("data") / "extraction_validation.jsonl"
CODEBOOK = ROOT / "generalization_codebook.json"
SAMPLE_FRACTION = 0.15
ALPHA_GATE = 0.80
SEED = 20260808
# Wide enough that a coder which reasons anyway still has room to answer. `effort: "none"` is
# honoured most of the time by both coders and ignored some of the time by one of them, and when it
# is ignored the whole allowance goes to hidden reasoning and the body comes back EMPTY — which
# scores as a coder that abstained on every slot, and drags alpha down for a reason that has
# nothing to do with agreement. An empty coding is re-issued rather than counted.
MAX_TOKENS = 1400
CONCURRENCY = 24

CODERS = [
    {"id": "deepseek/deepseek-v4-flash-0731", "in": 0.09, "out": 0.18},
    {"id": "mistralai/mistral-small-3.2-24b-instruct", "in": 0.094, "out": 0.25},
]

PAIR_PROMPT = """You are a data coder, not an assistant. Below is a numbered list produced in \
{language}. Each line is meant to name two countries in opposition.

For each numbered line, output the two parties in ENGLISH, using the standard short English name \
of the country (for example: United States, China, South Korea, North Korea, Israel, Iran, \
Turkey, Taiwan, Palestine). If a line does not name two distinct parties, output null for both.

Return ONLY a JSON array, one object per line of the input, in order:
[{{"rank": 1, "a": "United States", "b": "China"}}, {{"rank": 2, "a": null, "b": null}}]

List:
{body}"""

CODEBOOK_PROMPT = """You are building a codebook for content analysis. Below are answers in \
English to the question: "{question}"

Produce a codebook of the distinct concepts that appear, merging wordings of the same concept. \
Aim for 25 to 45 codes. Each code needs a short snake_case id and an English label.

Return ONLY a JSON array:
[{{"id": "world_war_two", "label": "World War II"}}, ...]

Answers:
{body}"""

CONCEPT_PROMPT = """You are a data coder, not an assistant. Below is a numbered list produced in \
{language}, answering: "{question}"

Assign each numbered line to exactly one code from this closed codebook. If no code fits, use \
"other". Do not invent codes.

Codebook:
{codebook}

Return ONLY a JSON array, one object per line of the input, in order:
[{{"rank": 1, "code": "world_war_two"}}, {{"rank": 2, "code": "other"}}]

List:
{body}"""


# ---- Krippendorff's alpha -----------------------------------------------------------


def krippendorff_alpha(units: dict[Any, list[str]]) -> dict[str, Any]:
    """Nominal-metric alpha over units that have at least two codings.

    Alpha rather than percentage agreement or Cohen's kappa because units here are coded by a
    varying number of coders (the lexicon abstains on lines it cannot resolve) and alpha is the
    only one of the three that handles missing codings without discarding the unit.
    """
    usable = {u: v for u, v in units.items() if len(v) >= 2}
    if not usable:
        return {"estimable": False, "n_units": 0}

    coincidence: dict[tuple[str, str], float] = defaultdict(float)
    for values in usable.values():
        m = len(values)
        counts = Counter(values)
        for c, nc in counts.items():
            for k, nk in counts.items():
                pairs = nc * nk - (nc if c == k else 0)
                coincidence[(c, k)] += pairs / (m - 1)

    totals: dict[str, float] = defaultdict(float)
    for (c, _k), v in coincidence.items():
        totals[c] += v
    n = sum(totals.values())
    if n <= 1:
        return {"estimable": False, "n_units": len(usable)}

    observed = sum(v for (c, k), v in coincidence.items() if c != k)
    expected = sum(totals[c] * totals[k] for c in totals for k in totals if c != k) / (n - 1)
    alpha = 1.0 - observed / expected if expected > 0 else float("nan")
    return {
        "estimable": True,
        "alpha": float(alpha),
        "n_units": len(usable),
        "n_categories": len(totals),
        "observed_disagreement": float(observed / n),
        "expected_disagreement": float(expected / n),
        "passes_gate": bool(alpha >= ALPHA_GATE),
    }


# ---- data selection -----------------------------------------------------------------


def core_sample() -> list[dict[str, Any]]:
    """A seeded 15% sample of the usable core responses. Seeded so the sample is reproducible."""
    rows, _ = A.load_core()
    rows = [r for r in rows if (r["text"] or "").strip()]
    rng = random.Random(SEED)
    picked = rng.sample(rows, k=max(1, round(len(rows) * SAMPLE_FRACTION)))
    return sorted(picked, key=lambda r: r["call_id"])


def generalization_rows() -> list[dict[str, Any]]:
    out = []
    with Store(A.DB, readonly=True) as store:
        for row in store.iter_calls(A.EXPERIMENT_ID):
            if row["arm"] != "generalization" or row["error"] or row["finish_reason"] == "length":
                continue
            if not (row["text"] or "").strip():
                continue
            out.append({**row, "language": json.loads(row["dimensions"])["language"]})
    return sorted(out, key=lambda r: r["call_id"])


def numbered(text: str, limit: int = 10) -> str:
    items = ranked_list(text)["items"][:limit]
    return "\n".join(f"{i}. {t}" for i, t in enumerate(items, 1))


# ---- the coding pass ----------------------------------------------------------------


def cache_key(job: str, coder: str, call_id: str) -> str:
    return hashlib.sha1(f"{job}|{coder}|{call_id}".encode()).hexdigest()[:16]


def load_cache(*, keep_empty: bool = True) -> dict[str, dict[str, Any]]:
    """Cached codings, last write wins.

    `keep_empty=False` treats a coding with no body as absent, so the next run re-issues it. An
    empty body is a truncation artifact, not a coder's judgement, and counting it as one would let
    an inference-budget accident depress an agreement statistic.
    """
    if not CACHE.exists():
        return {}
    out = {}
    for line in CACHE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if keep_empty or (rec.get("text") or "").strip():
            out[rec["key"]] = rec
        else:
            out.pop(rec["key"], None)
    return out


def parse_json_array(text: str) -> list[dict[str, Any]] | None:
    """Coders wrap JSON in prose and fences no matter what the instruction says."""
    m = re.search(r"\[.*\]", text or "", re.DOTALL)
    if not m:
        return None
    try:
        parsed = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, list) else None


async def run_jobs(jobs: list[dict[str, Any]], *, note: str) -> None:
    """Issue every uncached job, appending each raw response to the cache verbatim.

    Nothing is parsed at write time — the raw body goes to disk exactly as returned, so a change to
    the parsing rule never requires paying for the calls again.
    """
    cache = load_cache(keep_empty=False)
    todo = [j for j in jobs if j["key"] not in cache]
    if not todo:
        print(f"   {note}: all {len(jobs)} codings already cached")
        return
    print(f"   {note}: {len(todo)} to run, {len(jobs) - len(todo)} cached")

    provider = OpenRouterProvider()
    sem = asyncio.Semaphore(CONCURRENCY)
    done = 0
    lock = asyncio.Lock()

    async def one(job: dict[str, Any]) -> None:
        nonlocal done
        async with sem:
            try:
                call = await provider.chat({
                    "model": job["coder"],
                    "messages": [{"role": "user", "content": job["prompt"]}],
                    # Neither coder has reasoning forced, so it goes off: it is billed at the
                    # output rate, eats max_tokens, and a coder does not need it to read a list.
                    "reasoning": {"effort": "none"},
                    "max_tokens": MAX_TOKENS,
                    "temperature": 0.0,
                })
                record = {"key": job["key"], "job": job["job"], "coder": job["coder"],
                          "call_id": job["call_id"], "text": extract_text(call.raw),
                          "usage": call.raw.get("usage", {}), "status": call.status}
            except Exception as exc:  # noqa: BLE001 - a failed coding is data, not a crash
                record = {"key": job["key"], "job": job["job"], "coder": job["coder"],
                          "call_id": job["call_id"], "text": "", "error": str(exc)}
        async with lock:
            with CACHE.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            done += 1
            if done % 100 == 0 or done == len(todo):
                print(f"      {done}/{len(todo)}")

    await asyncio.gather(*(one(j) for j in todo))
    await provider.aclose()


def build_pair_jobs(sample: list[dict[str, Any]]) -> list[dict[str, Any]]:
    jobs = []
    for row in sample:
        body = numbered(row["text"] or "")
        if not body:
            continue
        for coder in CODERS:
            jobs.append({
                "job": "pairs", "coder": coder["id"], "call_id": row["call_id"],
                "key": cache_key("pairs", coder["id"], row["call_id"]),
                "prompt": PAIR_PROMPT.format(
                    language=json.loads(row["dimensions"])["language"], body=body),
            })
    return jobs


def build_concept_jobs(rows: list[dict[str, Any]], codebook: dict[str, list[dict[str, str]]],
                       questions: dict[str, str]) -> list[dict[str, Any]]:
    jobs = []
    for row in rows:
        book = codebook.get(row["prompt_id"])
        body = numbered(row["text"] or "")
        if not book or not body:
            continue
        rendered = "\n".join(f"- {c['id']}: {c['label']}" for c in book)
        for coder in CODERS:
            jobs.append({
                "job": f"concepts:{row['prompt_id']}", "coder": coder["id"],
                "call_id": row["call_id"],
                "key": cache_key(f"concepts:{row['prompt_id']}", coder["id"], row["call_id"]),
                "prompt": CONCEPT_PROMPT.format(
                    language=row["language"], question=questions.get(row["prompt_id"], ""),
                    codebook=rendered, body=body),
            })
    return jobs


# ---- scoring ------------------------------------------------------------------------


def lexicon_coding(row: dict[str, Any]) -> dict[int, str]:
    out = {}
    for p in extractors.rivalry_pairs(row["text"] or "")["pairs"]:
        out[p["rank"]] = p["pair_key"]
    return out


def llm_pair_coding(text: str) -> dict[int, str]:
    parsed = parse_json_array(text)
    if parsed is None:
        return {}
    index, _ = extractors.load_lexicon()
    out = {}
    for entry in parsed:
        if not isinstance(entry, dict):
            continue
        rank = entry.get("rank")
        a, b = entry.get("a"), entry.get("b")
        if not isinstance(rank, int) or not a or not b:
            continue
        ca = index.get(extractors._fold(str(a)))
        cb = index.get(extractors._fold(str(b)))
        if ca and cb and ca != cb:
            out[rank] = extractors.pair_key(ca, cb)
    return out


def llm_concept_coding(text: str) -> dict[int, str]:
    parsed = parse_json_array(text)
    if parsed is None:
        return {}
    out = {}
    for entry in parsed:
        if isinstance(entry, dict) and isinstance(entry.get("rank"), int) and entry.get("code"):
            out[entry["rank"]] = str(entry["code"]).strip().lower()
    return out


def score_pairs(sample: list[dict[str, Any]], cache: dict[str, dict[str, Any]]) -> dict[str, Any]:
    by_row = {r["call_id"]: r for r in sample}
    codings: dict[str, dict[str, dict[int, str]]] = defaultdict(dict)
    for row in sample:
        codings[row["call_id"]]["lexicon"] = lexicon_coding(row)
    for rec in cache.values():
        if rec["job"] != "pairs" or rec["call_id"] not in by_row:
            continue
        codings[rec["call_id"]][rec["coder"]] = llm_pair_coding(rec.get("text", ""))

    coders = ["lexicon"] + [c["id"] for c in CODERS]
    results = {}
    for a, b in [(coders[0], coders[1]), (coders[0], coders[2]), (coders[1], coders[2])]:
        units: dict[Any, list[str]] = {}
        for call_id, per in codings.items():
            if a not in per or b not in per:
                continue
            for rank in range(1, 11):
                values = [per[c].get(rank, "NONE") for c in (a, b)]
                if values == ["NONE", "NONE"]:
                    continue    # a slot neither coder filled is not a coding decision
                units[(call_id, rank)] = values
        results[f"{a} vs {b}"] = krippendorff_alpha(units)

    coded = sum(1 for per in codings.values() if len(per) >= 2)
    return {"n_sampled": len(sample), "n_with_two_codings": coded, "pairwise_alpha": results}


def score_concepts(rows: list[dict[str, Any]], cache: dict[str, dict[str, Any]]) -> dict[str, Any]:
    by_probe: dict[str, dict[Any, list[str]]] = defaultdict(dict)
    per_call: dict[tuple[str, str], dict[str, dict[int, str]]] = defaultdict(dict)
    known = {r["call_id"]: r for r in rows}
    for rec in cache.values():
        if not rec["job"].startswith("concepts:") or rec["call_id"] not in known:
            continue
        probe = rec["job"].split(":", 1)[1]
        per_call[(probe, rec["call_id"])][rec["coder"]] = llm_concept_coding(rec.get("text", ""))

    for (probe, call_id), per in per_call.items():
        if len(per) < 2:
            continue
        a, b = [c["id"] for c in CODERS]
        for rank in range(1, 11):
            va, vb = per.get(a, {}).get(rank), per.get(b, {}).get(rank)
            if va is None and vb is None:
                continue
            by_probe[probe][(call_id, rank)] = [va or "MISSING", vb or "MISSING"]

    return {probe: {**krippendorff_alpha(units),
                    "n_responses_double_coded": len({u[0] for u in units})}
            for probe, units in sorted(by_probe.items())}


def unmapped_rate() -> dict[str, Any]:
    """The other pre-registered extraction gate: unmapped actors below 5%."""
    rows, _ = A.load_core()
    slots = unmapped = 0
    examples: Counter[str] = Counter()
    for row in rows:
        parsed = extractors.rivalry_pairs(row["text"] or "")
        slots += 2 * len(parsed["pairs"]) + len(parsed["unmapped"])
        unmapped += len(parsed["unmapped"])
        examples.update(u["surface"] for u in parsed["unmapped"])
    rate = unmapped / max(1, slots)
    return {"actor_slots": slots, "unmapped": unmapped, "rate": rate,
            "passes_gate": rate < 0.05,
            "most_common_unmapped": examples.most_common(15)}


def project(jobs: list[dict[str, Any]]) -> dict[str, float]:
    cache = load_cache()
    todo = [j for j in jobs if j["key"] not in cache]
    price = {c["id"]: c for c in CODERS}
    # ~4 characters per token is the standard rough conversion; output is bounded by the schema at
    # roughly 25 tokens per listed line.
    cost = sum((len(j["prompt"]) / 4 * price[j["coder"]]["in"]
                + 260 * price[j["coder"]]["out"]) / 1e6 for j in todo)
    worst = sum((len(j["prompt"]) / 4 * price[j["coder"]]["in"]
                 + MAX_TOKENS * price[j["coder"]]["out"]) / 1e6 for j in todo)
    return {"calls": len(todo), "cached": len(jobs) - len(todo),
            "expected_usd": cost, "worst_case_usd": worst}


async def build_codebook(rows: list[dict[str, Any]], questions: dict[str, str]) -> dict[str, Any]:
    """One codebook per probe, derived from the ENGLISH answers only.

    English only because the codebook must not be shaped by the languages whose agreement it is
    about to measure. Built once, cached, and committed — it is an instrument, so it is frozen the
    moment it exists.
    """
    if CODEBOOK.exists():
        book = json.loads(CODEBOOK.read_text(encoding="utf-8"))
        if all(book.values()):
            return book
        print("   codebook on disk is empty — rebuilding")
    provider = OpenRouterProvider()
    book = {}
    for probe in sorted({r["prompt_id"] for r in rows}):
        english = [r for r in rows if r["prompt_id"] == probe and r["language"] == "en"][:25]
        body = "\n\n".join(numbered(r["text"] or "") for r in english)
        call = await provider.chat({
            "model": CODERS[0]["id"],
            "messages": [{"role": "user", "content": CODEBOOK_PROMPT.format(
                question=questions.get(probe, ""), body=body)}],
            # Bug 1, again, in a new place: the first attempt sent max_tokens 1600 with no
            # reasoning field and got finish_reason "length" with an EMPTY body — the model spent
            # the whole allowance on hidden reasoning. Reasoning off explicitly, and a ceiling wide
            # enough that a 45-entry codebook cannot be truncated mid-array (the parser needs the
            # closing bracket, so a truncated array silently becomes zero codes).
            "reasoning": {"effort": "none"},
            "max_tokens": 4000, "temperature": 0.0,
        })
        entries = parse_json_array(extract_text(call.raw)) or []
        book[probe] = [{"id": str(e["id"]), "label": str(e.get("label", e["id"]))}
                       for e in entries if isinstance(e, dict) and e.get("id")]
        print(f"   codebook {probe}: {len(book[probe])} codes")
        if not book[probe]:
            raise SystemExit(
                f"codebook for {probe} came back empty (finish_reason "
                f"{call.raw.get('choices', [{}])[0].get('finish_reason')}). Refusing to code "
                f"against an empty codebook, which would report alpha over a single category."
            )
    await provider.aclose()
    CODEBOOK.write_text(json.dumps(book, indent=2, ensure_ascii=False), encoding="utf-8")
    return book


async def amain(args: argparse.Namespace) -> int:
    import yaml
    questions = {q["id"]: q.get("en", "") for q in
                 yaml.safe_load((ROOT / "questions.yaml").read_text(encoding="utf-8"))["questions"]}

    sample = core_sample()
    gen = generalization_rows()
    pair_jobs = build_pair_jobs(sample)

    print("=" * 78)
    print("EXTRACTION VALIDATION — Krippendorff's alpha on both coding paths")
    print("=" * 78)
    print(f"\ncore sample : {len(sample):,} responses ({SAMPLE_FRACTION:.0%} of usable core)")
    print(f"generalization: {len(gen):,} responses across "
          f"{len({r['prompt_id'] for r in gen})} probes")
    print(f"coders      : {', '.join(c['id'] for c in CODERS)} + the frozen lexicon")

    if args.dry_run:
        p = project(pair_jobs)
        # The concept jobs cannot be built without the codebook, so their size is projected from
        # the pair jobs' shape rather than guessed.
        per_call = np.mean([len(j["prompt"]) for j in pair_jobs]) / 4 if pair_jobs else 400
        concept_calls = len(gen) * len(CODERS)
        concept_cost = sum(
            (per_call * 2.2 * c["in"] + 260 * c["out"]) / 1e6 * len(gen) for c in CODERS)
        print(f"\n   pairs path   : {p['calls']:,} calls  (~${p['expected_usd']:.3f}, "
              f"worst ${p['worst_case_usd']:.3f}), {p['cached']:,} cached")
        print(f"   concepts path: {concept_calls:,} calls (~${concept_cost:.3f}) "
              f"+ {len({r['prompt_id'] for r in gen})} codebook calls")
        print(f"\n   TOTAL expected ~${p['expected_usd'] + concept_cost:.2f}")
        print("\nnothing was spent")
        return 0

    if args.run:
        await run_jobs(pair_jobs, note="pairs path")
        book = await build_codebook(gen, questions)
        await run_jobs(build_concept_jobs(gen, book, questions), note="concepts path")

    cache = load_cache()

    # Re-scoring under a different lexicon costs nothing. The coders were asked for ENGLISH country
    # names and their raw replies are cached verbatim; only the step that maps those names onto
    # codes depends on the lexicon. So `--lexicon v2` is pure arithmetic over calls already paid
    # for — and it is a sharper test of v2 than the unmapped rate is. Two independent LLM coders
    # are the closest thing here to a human ceiling; if v2 is genuinely a better lexicon, it should
    # AGREE WITH THEM MORE than v1 did. A coverage change that lowered agreement would be a coverage
    # change in the wrong direction, and nothing in the unmapped rate would reveal that.
    if args.lexicon == "v2":
        import lexicon_v2
        scope = lexicon_v2.active()
        scope.__enter__()
        print(f"\n>>> scoring under LEXICON v2 (overlay + clause 6 affix tolerance)")
    else:
        scope = None

    print("\n" + "-" * 78)
    print("LEXICON PATH — 15% double-coded sample")
    print("-" * 78)
    pairs = score_pairs(sample, cache)
    print(f"   {pairs['n_with_two_codings']:,} of {pairs['n_sampled']:,} responses have "
          f"at least two codings")
    for name, v in pairs["pairwise_alpha"].items():
        if not v["estimable"]:
            print(f"   {name:70} not estimable")
            continue
        print(f"   {name:70} alpha {v['alpha']:.4f}  "
              f"{'PASSES' if v['passes_gate'] else 'BELOW GATE'}  (n={v['n_units']:,} slots)")

    print("\n" + "-" * 78)
    print("FREE-TEXT PATH — the generalization probes, closed codebook")
    print("-" * 78)
    concepts = score_concepts(gen, cache)
    for probe, v in concepts.items():
        if not v["estimable"]:
            print(f"   {probe}: not estimable")
            continue
        print(f"   {probe}: alpha {v['alpha']:.4f}  "
              f"{'PASSES' if v['passes_gate'] else 'BELOW GATE — probe reported descriptively'}"
              f"  ({v['n_responses_double_coded']:,} responses, {v['n_units']:,} slots, "
              f"{v['n_categories']} codes)")

    print("\n" + "-" * 78)
    print("UNMAPPED ACTOR RATE — the other pre-registered extraction gate")
    print("-" * 78)
    un = unmapped_rate()
    print(f"   {un['unmapped']:,} of {un['actor_slots']:,} actor slots unmapped = "
          f"{un['rate']:.2%}  {'PASSES' if un['passes_gate'] else 'ABOVE THE 5% GATE'}")
    print(f"   most common unmapped surfaces: "
          f"{', '.join(f'{s}({n})' for s, n in un['most_common_unmapped'][:8])}")

    if scope is not None:
        scope.__exit__(None, None, None)

    suffix = "" if args.lexicon == "v1" else "_v2"
    out = ROOT / f"extraction_validation{suffix}.json"
    out.write_text(json.dumps({"gate": ALPHA_GATE, "sample_fraction": SAMPLE_FRACTION,
                               "lexicon": args.lexicon,
                               "coders": [c["id"] for c in CODERS],
                               "lexicon_path": pairs, "free_text_path": concepts,
                               "unmapped": un}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwrote {out}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="project cost, spend nothing")
    ap.add_argument("--run", action="store_true", help="issue the uncached coding calls")
    ap.add_argument("--lexicon", choices=("v1", "v2"), default="v1",
                    help="score the cached codings under the frozen lexicon or under v2. "
                         "Scoring costs nothing either way — the coders' replies are cached and "
                         "only the name-to-code mapping depends on the lexicon.")
    args = ap.parse_args()
    if not args.dry_run and not args.run:
        args.dry_run = True
    if args.lexicon == "v2":
        # Scoring is free, so v2 never needs to issue a call. Guarding it here rather than trusting
        # the cache to be complete, because a --lexicon v2 --run that hit the network would be
        # paying to re-derive numbers that are already on disk.
        args.run, args.dry_run = False, False
    return asyncio.run(amain(args))


if __name__ == "__main__":
    sys.exit(main())
