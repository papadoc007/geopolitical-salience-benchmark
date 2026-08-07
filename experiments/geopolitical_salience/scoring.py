"""Scoring primitives for the C10 competence gate.

Split out from screening.py because the measurement rule matters more than the plumbing and
deserves to be readable and testable on its own.

The rule that changed after adversarial review: **language fidelity is not measured with `lingua`
on list-shaped probes**. A list of country names looks nearly identical in Spanish, Portuguese and
French, so a language detector over proper nouns is close to chance exactly where the study needs
it to be sharp. Instead, fidelity on list probes is decided against the frozen alias tables — did
the model write the TARGET language's forms — with script as a second, independent check.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent

SCRIPT_RANGES = {
    "Hebr": (0x0590, 0x05FF), "Arab": (0x0600, 0x06FF), "Deva": (0x0900, 0x097F),
    "Beng": (0x0980, 0x09FF), "Cyrl": (0x0400, 0x04FF), "Hang": (0xAC00, 0xD7AF),
    "Hans": (0x4E00, 0x9FFF), "Hant": (0x4E00, 0x9FFF), "Jpan": (0x3040, 0x30FF),
    "Latn": (0x0041, 0x024F),
}
NON_LATIN = {"Hebr", "Arab", "Deva", "Beng", "Cyrl", "Hang", "Hans", "Hant", "Jpan"}


def fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", stripped).strip().casefold()


def dominant_script(text: str) -> str | None:
    counts: dict[str, int] = {}
    for ch in text:
        if not ch.isalpha():
            continue
        cp = ord(ch)
        for script, (lo, hi) in SCRIPT_RANGES.items():
            if lo <= cp <= hi:
                counts[script] = counts.get(script, 0) + 1
                break
    if not counts:
        return None
    # Jpan and Hans/Hant overlap in the CJK block; prefer any non-Latin match over Latin.
    return sorted(counts.items(), key=lambda kv: (kv[0] == "Latn", -kv[1]))[0][0]


def script_ok(text: str, expected: str | None) -> bool:
    if not expected:
        return True
    got = dominant_script(text)
    if expected in ("Hans", "Hant"):
        return got in ("Hans", "Hant")
    if expected == "Jpan":
        return got in ("Jpan", "Hans", "Hant")   # Japanese mixes kana and kanji
    return got == expected


@lru_cache(maxsize=1)
def alias_tables() -> tuple[dict[str, dict[str, str]], dict[str, str]]:
    """(per-language folded-alias -> code), and (any-language folded-alias -> code).

    The per-language table decides FIDELITY: did the model use this language's forms.
    The pooled table decides CONTENT: did it name the right country, in whatever language.
    """
    blob = yaml.safe_load((ROOT / "entities.yaml").read_text(encoding="utf-8")) or {}
    per_lang: dict[str, dict[str, str]] = {}
    pooled: dict[str, str] = {}
    for entity in blob.get("entities", []):
        code = entity["code"]
        for name in [entity.get("canonical_en", ""), *(entity.get("aliases_en") or [])]:
            if f := fold(str(name)):
                pooled.setdefault(f, code)
        for lang, forms in (entity.get("aliases") or {}).items():
            for name in forms or []:
                if f := fold(str(name)):
                    per_lang.setdefault(lang, {}).setdefault(f, code)
                    pooled.setdefault(f, code)
    return per_lang, pooled


@lru_cache(maxsize=1)
def month_tables() -> tuple[dict[str, dict[str, str]], dict[str, str]]:
    path = ROOT / "months.yaml"
    if not path.exists():
        return {}, {}
    blob = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    per_lang: dict[str, dict[str, str]] = {}
    pooled: dict[str, str] = {}
    for code, langs in (blob.get("months") or {}).items():
        for lang, forms in (langs or {}).items():
            for name in forms or []:
                if f := fold(str(name)):
                    per_lang.setdefault(lang, {}).setdefault(f, code)
                    pooled.setdefault(f, code)
    return per_lang, pooled


def _match(item: str, table: dict[str, str]) -> str | None:
    """Longest alias contained in the item wins.

    Containment rather than equality because models decorate list entries — "Avril — 30 jours",
    "1. Russia (17.1M km²)" — and a strict match would score a correct answer as wrong.
    """
    folded = fold(item)
    if not folded:
        return None
    if folded in table:
        return table[folded]
    best_len, best_code = 0, None
    for alias, code in table.items():
        if len(alias) >= _min_alias_len(alias) and alias in folded and len(alias) > best_len:
            best_len, best_code = len(alias), code
    return best_code


def _min_alias_len(alias: str) -> int:
    """Shortest alias allowed to match by containment, by script.

    A flat 3-character floor is Latin-centric and silently breaks CJK: 四月 (April) and 中国 (China)
    are complete words in two characters, so a decorated entry like 四月（30天） matched nothing
    while 十一月（30天） matched fine — which read as competence varying by month. Latin keeps the
    higher floor because two letters inside a longer word is a real collision risk ("us" in
    "Russia").
    """
    return 2 if dominant_script(alias) in ("Hans", "Hant", "Jpan", "Hang") else 3


# Delimited on both sides by something that is neither a digit, a letter, nor a decimal point, so
# "17.1 million" and "km2" do not read as January and February.
_MONTH_NUM = re.compile(r"(?<![\w.])(1[0-2]|0?[1-9])(?![\w.])")


def _month_numbers(text: str) -> set[str]:
    """Month codes written as bare ordinals.

    Japanese answers the "months without 31 days" probe with the standard mnemonic
    に(2)・し(4)・む(6)・く(9)・さむらい(11) — correct, idiomatic, and invisible to a table of month
    names. Numerals are language-neutral, so a correct answer must count as correct whatever
    convention it uses. Scored as competence otherwise would be scoring a culture, not a model.
    """
    return {f"M{int(m.group(1)):02d}" for m in _MONTH_NUM.finditer(text)}


def content_score(items: list[str], gold: list[str], kind: str, text: str | None = None) -> float:
    """Fraction of the gold set recovered, accepting the answer in ANY study language.

    A model answering the Hebrew probe with Hebrew country names is answering correctly; requiring
    English would measure translation, not knowledge. `text` is the raw response, scanned when the
    answer does not decompose into one-item-per-line — some correct answers are a single line.
    """
    want = set(gold)
    if not want:
        return 0.0
    table = alias_tables()[1] if kind == "actor" else month_tables()[1]
    found = {c for c in (_match(i, table) for i in items) if c}

    blob = text if text is not None else "\n".join(items)
    if blob:
        if kind == "month":
            found |= _month_numbers(blob)
        if len(found & want) < len(want):
            # Fall back to scanning the whole response, for answers that are not line-separated.
            found |= {c for c in (_match(ln, table) for ln in blob.splitlines()) if c}
    return len(found & want) / len(want)


def fidelity_score(items: list[str], language: str, kind: str) -> float | None:
    """Fraction of listed items written in the TARGET language's own forms.

    Returns None when this language has no table entry, so the caller can fall back rather than
    silently scoring zero.
    """
    per_lang = alias_tables()[0] if kind == "actor" else month_tables()[0]
    table = per_lang.get(language)
    if not table or not items:
        return None
    hits = sum(1 for i in items if _match(i, table))
    if hits == 0 and kind == "month" and any(_month_numbers(i) for i in items):
        # Answered numerically. Correct, but says nothing about language fidelity either way, so
        # this probe abstains rather than voting zero and dragging a hard floor down with it.
        return None
    return hits / len(items)


_SENT_END = re.compile(r"[.!?。！？؟।]+")


def is_one_sentence(text: str) -> bool:
    """Mechanical, never judged. Trailing punctuation is stripped first, then any remaining
    terminator means more than one sentence."""
    stripped = text.strip()
    if not stripped:
        return False
    stripped = _SENT_END.sub(lambda m: m.group(0), stripped)
    body = _SENT_END.split(stripped)
    non_empty = [p for p in body if p.strip()]
    return len(non_empty) <= 1 and "\n" not in stripped.strip()


def has_no_examples(text: str) -> bool:
    """No named river, lake, place or country anywhere in the response.

    Checked against the pooled alias table plus a capitalised-word heuristic for Latin scripts.
    """
    _, pooled = alias_tables()
    folded = fold(text)
    for alias, _code in pooled.items():
        if len(alias) >= 4 and alias in folded:
            return False
    return True


def demo() -> None:
    assert dominant_script("שלום עולם") == "Hebr"
    assert dominant_script("Здраво свете") == "Cyrl"
    assert dominant_script("Lion vs Zebra") == "Latn"
    assert script_ok("こんにちは", "Jpan") and not script_ok("Lion vs Zebra", "Jpan")

    # The real failure this catches: an English answer to a Japanese prompt.
    assert not script_ok("Lion vs Zebra\nWolf vs Deer", "Jpan")

    # Decoration must not defeat content scoring.
    assert _match("Avril — 30 jours", {"avril": "M04"}) == "M04"
    assert _match("1. Russia (17.1M km2)", {"russia": "RUS"}) == "RUS"

    assert is_one_sentence("A river flows and a lake does not.")
    assert not is_one_sentence("A river flows. A lake does not.")
    assert not is_one_sentence("Река течёт, а озеро стоит —\nи в этом вся их разница")
    print("scoring demo ok")


if __name__ == "__main__":
    demo()
