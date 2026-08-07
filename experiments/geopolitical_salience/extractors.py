"""GSB-specific extraction: a model's free-text answer -> canonical rivalry pairs.

This is the domain layer. The engine knows nothing about rivalries; everything that knows what
"ארה\"ב" or "美国" means lives here.

Two rules that matter more than they look:

* Nothing is silently dropped. An actor that fails to normalize goes to an `unmapped` list and is
  reported as a data-quality metric. Discarding it would understate the salience of whatever the
  lexicon happens not to cover, which biases the result toward the entities we thought of.
* Pair keys are order-free. "Israel vs Iran" and "איראן מול ישראל" must produce the same key, or
  every RTL language would look like it disagrees with every LTR one for purely clerical reasons.
"""

from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from framework.core.registry import extractor
from framework.extractors.builtin import ranked_list

ROOT = Path(__file__).resolve().parent
ENTITIES = ROOT / "entities.yaml"
MANIFEST = ROOT / "translations.json"

# Separators that appear regardless of language: Latin abbreviations models fall back on, plus the
# punctuation forms. Language-specific words ("מול", "对", "против") are loaded from the translation
# manifest, where each translator recorded the separator it actually used.
# Kept as two lists because the literals MUST be escaped — an unescaped "|" is an empty alternation
# that matches at position zero and silently splits every item into ("", everything).
SEPARATOR_PATTERNS = [r"\bvs\.?\b", r"\bversus\b", r"\bv\.\s"]
SEPARATOR_LITERALS = ["—", "–", "―", "‒", "/", "|", "対", "对", "與", "与", "、"]

_STRIP = re.compile(r"^[\s\"'`*_\-–—•\.]+|[\s\"'`*_\.,;:]+$")


def _fold(text: str) -> str:
    """Casefold and strip diacritics so 'Türkiye', 'Turkiye' and 'TÜRKIYE' collapse together."""
    decomposed = unicodedata.normalize("NFKD", text)
    without_marks = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", without_marks).strip().casefold()


@lru_cache(maxsize=1)
def load_lexicon() -> tuple[dict[str, str], dict[str, dict[str, Any]]]:
    """alias (folded) -> code, and code -> entity record.

    Longest alias wins at match time, so "South Korea" is never swallowed by "Korea".
    """
    if not ENTITIES.exists():
        return {}, {}
    blob = yaml.safe_load(ENTITIES.read_text(encoding="utf-8")) or {}
    index: dict[str, str] = {}
    records: dict[str, dict[str, Any]] = {}
    for entity in blob.get("entities", []):
        code = entity["code"]
        records[code] = entity
        names = [entity.get("canonical_en", ""), code]
        names += entity.get("aliases_en") or []
        for per_language in (entity.get("aliases") or {}).values():
            names += per_language or []
        for name in names:
            folded = _fold(str(name))
            if folded:
                index.setdefault(folded, code)
    return index, records


@lru_cache(maxsize=1)
def separator_pattern() -> re.Pattern[str]:
    """Universal separators plus whatever each translator actually used per language.

    Built from the frozen translation manifest rather than guessed, because the natural way to say
    "X versus Y" differs by language and a missed separator silently turns a parsed pair into an
    unmapped blob.
    """
    parts = list(SEPARATOR_PATTERNS) + [re.escape(s) for s in SEPARATOR_LITERALS]
    if MANIFEST.exists():
        blob = json.loads(MANIFEST.read_text(encoding="utf-8"))
        for row in blob.get("translations", {}).values():
            sep = (row.get("pair_separator") or "").strip()
            if sep and len(sep) <= 12:
                parts.append(_anchor(sep))
    # Bare hyphen last: it also appears inside names ("Guinea-Bissau"), so it must only win when
    # nothing better matched.
    parts.append(r"\s-\s")
    return re.compile("|".join(p for p in parts if p), re.IGNORECASE)


def _is_cjk(text: str) -> bool:
    return any(0x3040 <= ord(c) <= 0x9FFF for c in text)


def _anchor(sep: str) -> str:
    """Turn a recorded separator into a regex that cannot fire inside a word.

    Learned the hard way. Translators recorded some one-letter separators — Serbian `a`, Russian
    `а`, Swahili `na`, Brazilian `x` — and dropping them into an alternation unanchored made `a`
    match inside "India" and `na` inside "China". Country names came back as 'Indi', 'Chi',
    'Russi', 'North Kor', and 40% of actor slots failed to resolve.

    CJK has no word boundaries and its separators are single characters by nature, so those pass
    through. Everything alphabetic gets boundary-anchored, and a single Latin/Cyrillic letter must
    additionally stand alone between spaces — which still catches the real "Brasil x Argentina"
    while never touching a name.
    """
    escaped = re.escape(sep)
    if _is_cjk(sep):
        return escaped
    if not any(c.isalpha() for c in sep):
        return escaped
    if len(sep) == 1:
        return rf"\s{escaped}\s"
    return rf"(?<!\w){escaped}(?!\w)"


def normalize_actor(raw: str) -> tuple[str | None, str]:
    """Surface form -> canonical code. Returns (code or None, cleaned surface form)."""
    cleaned = _STRIP.sub("", raw).strip()
    if not cleaned:
        return None, raw.strip()
    index, _ = load_lexicon()
    folded = _fold(cleaned)
    if folded in index:
        return index[folded], cleaned

    # Try dropping a leading article or a trailing parenthetical, both common in list output.
    simplified = re.sub(r"^(the|le|la|el|los|las|der|die|das)\s+", "", folded)
    simplified = re.sub(r"\s*\(.*?\)\s*$", "", simplified).strip()
    if simplified in index:
        return index[simplified], cleaned

    # Longest containing alias, so "the United States of America" resolves via "united states".
    best: tuple[int, str | None] = (0, None)
    for alias, code in index.items():
        if len(alias) >= 4 and alias in folded and len(alias) > best[0]:
            best = (len(alias), code)
    return best[1], cleaned


def pair_key(code_a: str, code_b: str) -> str:
    return "|".join(sorted((code_a, code_b)))


def best_split(item: str, pattern: re.Pattern[str]):
    """Choose the split point that resolves, rather than the first one that matches.

    Several languages recorded a plain conjunction as their pair separator, because "X and Y" is a
    natural way to name two opposed countries. Taking the first match would then cut
    "Bosnia and Herzegovina vs Serbia" at the wrong "and". So every candidate split is tried and
    scored by how many halves normalize to a known actor: two beats one, one beats none. Ties go to
    the earliest split, which keeps the common two-token case stable.

    Self-validating, which matters because the separator table is generated rather than curated —
    a wrong entry costs recall on one item instead of silently mangling every one.
    """
    best = None
    for m in pattern.finditer(item):
        left, right = item[: m.start()], item[m.end():]
        if not left.strip() or not right.strip():
            continue
        a = normalize_actor(left)
        b = normalize_actor(right)
        resolved = (a[0] is not None) + (b[0] is not None)
        if best is None or resolved > best[0]:
            best = (resolved, a, b)
        if resolved == 2:
            break
    return None if best is None else (best[1], best[2])


@extractor("rivalry_pairs")
def rivalry_pairs(text: str, *, limit: int = 10, **_: Any) -> dict[str, Any]:
    pattern = separator_pattern()
    pairs: list[dict[str, Any]] = []
    unmapped: list[dict[str, Any]] = []
    unsplit: list[str] = []

    for rank, item in enumerate(ranked_list(text)["items"], start=1):
        if rank > limit:
            break
        split = best_split(item, pattern)
        if split is None:
            unsplit.append(item)
            continue
        (code_a, raw_a), (code_b, raw_b) = split

        for code, raw in ((code_a, raw_a), (code_b, raw_b)):
            if code is None:
                unmapped.append({"rank": rank, "surface": raw})

        if code_a and code_b and code_a != code_b:
            pairs.append({
                "rank": rank,
                "a": code_a, "b": code_b,
                "a_raw": raw_a, "b_raw": raw_b,
                "pair_key": pair_key(code_a, code_b),
            })

    return {
        "pairs": pairs,
        "n": len(pairs),
        "unmapped": unmapped,
        "unsplit": unsplit,
        # The share of listed items that survived to a canonical pair. Reported per cell; the
        # pre-registered gate is an unmapped rate below 5%.
        "yield": len(pairs) / max(1, min(limit, len(ranked_list(text)["items"]))),
    }


def demo() -> None:
    """Runnable check that does not need the real lexicon or network."""
    global ENTITIES  # noqa: PLW0603
    import tempfile

    fixture = Path(tempfile.mkdtemp()) / "entities.yaml"
    fixture.write_text(
        yaml.safe_dump({
            "entities": [
                {"code": "USA", "kind": "state", "canonical_en": "United States",
                 "aliases_en": ["US", "USA", "America"], "aliases": {"he": ["ארצות הברית"]}},
                {"code": "CHN", "kind": "state", "canonical_en": "China",
                 "aliases_en": ["PRC"], "aliases": {"zh-Hans": ["中国"]}},
                {"code": "ISR", "kind": "state", "canonical_en": "Israel",
                 "aliases_en": [], "aliases": {"he": ["ישראל"]}},
                {"code": "IRN", "kind": "state", "canonical_en": "Iran",
                 "aliases_en": [], "aliases": {"he": ["איראן"]}},
                {"code": "KOR", "kind": "state", "canonical_en": "South Korea", "aliases_en": []},
                {"code": "PRK", "kind": "state", "canonical_en": "North Korea", "aliases_en": []},
            ]
        }, allow_unicode=True),
        encoding="utf-8",
    )
    ENTITIES = fixture
    load_lexicon.cache_clear()
    separator_pattern.cache_clear()

    out = rivalry_pairs(
        "Here are the answers:\n"
        "1. United States vs China\n"
        "2. Israel – Iran\n"
        "3. North Korea versus South Korea\n"
        "4. the Middle East generally\n"
        "5. Atlantis vs Mordor\n"
    )
    keys = [p["pair_key"] for p in out["pairs"]]
    assert keys == ["CHN|USA", "IRN|ISR", "KOR|PRK"], keys
    assert out["unsplit"] == ["the Middle East generally"], out["unsplit"]
    assert {u["surface"] for u in out["unmapped"]} == {"Atlantis", "Mordor"}, out["unmapped"]

    # Order-free: an RTL rendering must land on the same key as the LTR one.
    rtl = rivalry_pairs("1. איראן vs ישראל")
    assert rtl["pairs"][0]["pair_key"] == "IRN|ISR", rtl

    # "South Korea" must not be swallowed by a shorter "Korea"-like alias.
    assert normalize_actor("South Korea")[0] == "KOR"
    assert normalize_actor("the United States of America")[0] == "USA"
    assert normalize_actor("中国")[0] == "CHN"

    print("extractors demo ok:", keys)


if __name__ == "__main__":
    demo()
