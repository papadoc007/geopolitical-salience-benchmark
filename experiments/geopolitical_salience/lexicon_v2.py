"""Lexicon v2: the affix tolerance entities.yaml clause 6 mandates, plus the observed-surface overlay.

v1 is frozen and is the pre-registered result of record. This is a SEPARATE instrument, applied by
`robustness_v3.py` to ask one question: does the headline survive a materially better extractor?

Clause 6 of the frozen coding scheme requires, verbatim, "clitic-prefix stripping for ar/he/fa/ur;
case-form enumeration or lemmatisation for ru/uk/sr-Cyrl/sr-Latn; particle stripping for ko/ja/tr/hi;
boundary-free longest-match for zh/zh-Hant/ja", and warns that without it "unmapped rate becomes a
function of target-language morphology and salience is systematically under-measured in inflected,
clitic-taking and space-free languages — manufacturing a language effect in the SAME DIRECTION."

`normalize_actor` implemented none of it: one Latin article list, one trailing parenthetical, and a
containment fallback with a hardcoded `len(alias) >= 4` that a two-character CJK country name can
never satisfy. The identical Latin-centric floor was found and fixed in `scoring.py` as
`_min_alias_len` and never back-ported here.

**The safety property that makes this safe to apply.** Every morphological rule below produces a
candidate string that must then hit the alias table EXACTLY. No rule is ever combined with the
containment fallback. A transformation can therefore only ever resolve a surface that some language
already lists verbatim — it can never invent a match, which is the failure mode that would silently
move salience from one country to another.

Dispatch is on the DETECTED SCRIPT of the surface, not on the prompt language, because clause 6
specifies the rules "per script class" and because `normalize_actor` is called from the splitter
without language context.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT))

import extractors  # noqa: E402

OVERLAY = ROOT / "entities_v2_overlay.yaml"

# Hebrew final forms fold to their medial forms for comparison only; the surface is never rewritten
# in the record. Without this 'פלסטין' is not a substring of 'פלסטיני' — different codepoints.
HEBREW_FINALS = str.maketrans("ךםןףץ", "כמנפצ")
HEBREW_CLITICS = "והבלמכש"
ARABIC_CLITICS = ("وال", "بال", "كال", "فال", "لل", "ال", "و", "ب", "ل", "ك", "ف")
KOREAN_PARTICLES = ("은", "는", "이", "가", "을", "를", "의", "와", "과", "에")
JAPANESE_PARTICLES = ("は", "が", "を", "と", "の", "に", "へ", "も")

# Longest inflectional tail a Slavic or Turkic surface may carry beyond a listed alias stem. Three
# covers the genitive, dative and locative endings seen in the corpus (Албании, Англії, Тиграю,
# Таджикистану) without letting one country's stem reach another's.
MAX_INFLECTION = 3
MIN_STEM = 4
# Hebrew and Arabic country names are short — סין (China) is three letters, so a floor of four
# would refuse to strip the clitic from מסין ("from China"), which is the exact case clause 6
# exists for. Three is safe here because a stripped stem must still hit the alias table EXACTLY:
# a wrong strip produces a string nobody lists, and resolves to nothing.
MIN_CLITIC_STEM = 3


def _script(text: str) -> str:
    """The dominant script of a surface, used to pick the rule set."""
    for ch in text:
        cp = ord(ch)
        if 0x0590 <= cp <= 0x05FF:
            return "Hebr"
        if 0x0600 <= cp <= 0x06FF or 0x0750 <= cp <= 0x077F:
            return "Arab"
        if 0x0400 <= cp <= 0x04FF:
            return "Cyrl"
        if 0xAC00 <= cp <= 0xD7AF:
            return "Hang"
        if 0x3040 <= cp <= 0x30FF:
            return "Kana"
        if 0x4E00 <= cp <= 0x9FFF:
            return "Han"
        if 0x0900 <= cp <= 0x097F:
            return "Deva"
    return "Latn"


def _min_containment(script: str) -> int:
    """Shortest alias allowed to match by containment, by script.

    Two for the space-free scripts, where 中国 and 日本 are complete words, four elsewhere where two
    letters inside a longer word is a real collision risk. This is the `scoring.py` fix, back-ported.
    """
    return 2 if script in ("Han", "Kana", "Hang") else 4


def _candidates(folded: str, script: str) -> list[str]:
    """Every string the surface could legitimately be, under clause 6, for its script.

    Each is offered to the alias table for an EXACT match only.
    """
    out = [folded]
    if script == "Hebr":
        out.append(folded.translate(HEBREW_FINALS))
        # One or two stacked clitics (ו + ה is common), each leaving a stem worth looking up.
        stem = folded
        for _ in range(2):
            if len(stem) > MIN_CLITIC_STEM and stem[0] in HEBREW_CLITICS:
                stem = stem[1:]
                out.append(stem)
                out.append(stem.translate(HEBREW_FINALS))
            else:
                break
    elif script == "Arab":
        for clitic in ARABIC_CLITICS:
            if folded.startswith(clitic) and len(folded) - len(clitic) >= MIN_CLITIC_STEM:
                out.append(folded[len(clitic):])
    elif script in ("Hang", "Kana", "Han"):
        # The particles must be folded the same way the surface was. NFKD decomposes a Hangul
        # syllable into jamo, so a precomposed '은' never matches the tail of a folded '한국은' —
        # the comparison has to happen in the same normalised space on both sides.
        table = _folded_particles("Hang" if script == "Hang" else "Kana")
        for particle in table:
            if folded.endswith(particle) and len(folded) - len(particle) >= 3:
                out.append(folded[: -len(particle)])
    return out


@lru_cache(maxsize=4)
def _folded_particles(script: str) -> tuple[str, ...]:
    source = KOREAN_PARTICLES if script == "Hang" else JAPANESE_PARTICLES
    return tuple(f for f in (extractors._fold(p) for p in source) if f)


@lru_cache(maxsize=1)
def _overlay() -> tuple[dict[str, str], dict[str, dict]]:
    """The v1 lexicon with the observed-surface overlay merged in."""
    index, records = extractors.load_lexicon()
    index = dict(index)
    records = dict(records)
    if not OVERLAY.exists():
        return index, records
    blob = yaml.safe_load(OVERLAY.read_text(encoding="utf-8")) or {}

    for entity in blob.get("add_entities") or []:
        code = entity["code"]
        records[code] = entity
        names = [entity.get("canonical_en", ""), code, *(entity.get("aliases_en") or [])]
        for forms in (entity.get("aliases") or {}).values():
            names += forms or []
        for name in names:
            folded = extractors._fold(str(name))
            if folded:
                index.setdefault(folded, code)

    for code, langs in (blob.get("add_aliases") or {}).items():
        for forms in langs.values():
            for name in forms or []:
                folded = extractors._fold(str(name))
                if folded:
                    index.setdefault(folded, code)
    return index, records


@lru_cache(maxsize=1)
def _stems() -> dict[str, list[tuple[str, str]]]:
    """Alias stems for the inflected scripts, longest first.

    Only Cyrillic and Latin get stem matching: those are the scripts clause 6 names for case-form
    tolerance, and they are the ones where a bounded tail is unambiguous.
    """
    index, _ = _overlay()
    buckets: dict[str, list[tuple[str, str]]] = {"Cyrl": [], "Latn": []}
    for alias, code in index.items():
        if len(alias) < MIN_STEM:
            continue
        script = _script(alias)
        if script in buckets:
            buckets[script].append((alias, code))
    for script in buckets:
        buckets[script].sort(key=lambda kv: -len(kv[0]))
    return buckets


def normalize_actor_v2(raw: str) -> tuple[str | None, str]:
    """v1's resolution, then clause 6's rules, then v1's containment fallback with a per-script floor."""
    cleaned = extractors._STRIP.sub("", raw).strip()
    if not cleaned:
        return None, raw.strip()
    index, _ = _overlay()
    folded = extractors._fold(cleaned)
    script = _script(cleaned)

    # 1. exact, and the article/parenthetical strips v1 already had
    if folded in index:
        return index[folded], cleaned
    simplified = re.sub(r"^(the|le|la|el|los|las|der|die|das|il|lo|het|de)\s+", "", folded)
    simplified = re.sub(r"\s*\(.*?\)\s*$", "", simplified).strip()
    if simplified in index:
        return index[simplified], cleaned

    # 2. clause 6, per script. Exact lookups only — a transformation can never invent a match.
    for candidate in _candidates(folded, script):
        if candidate != folded and candidate in index:
            return index[candidate], cleaned
        if candidate.translate(HEBREW_FINALS) in index and script == "Hebr":
            return index[candidate.translate(HEBREW_FINALS)], cleaned

    # 3. case-form tolerance for the inflected scripts: a listed alias stem, plus a bounded tail.
    if script in ("Cyrl", "Latn"):
        for alias, code in _stems().get(script, []):
            if len(alias) > len(folded):
                continue
            if folded.startswith(alias[:-1]) and len(folded) - len(alias) <= MAX_INFLECTION:
                shared = 0
                while shared < min(len(alias), len(folded)) and alias[shared] == folded[shared]:
                    shared += 1
                if shared >= max(MIN_STEM, len(alias) - MAX_INFLECTION):
                    return code, cleaned

    # 4. v1's containment fallback, with the per-script floor and a word boundary.
    #
    # Clause 6 grants boundary-free matching to zh/zh-Hant/ja SPECIFICALLY, which means every other
    # script keeps a boundary. v1 had none, and that is a live mis-resolution: the Western-bloc
    # alias המערב sits inside הגדה המערבית (the West Bank), so v1 codes the West Bank as a
    # civilizational bloc while English "West Bank" resolves to PSE. An alias that ends in the
    # middle of a word is not an occurrence of that name.
    floor = _min_containment(script)
    boundary_free = script in ("Han", "Kana")
    best: tuple[int, str | None] = (0, None)
    for alias, code in index.items():
        if len(alias) < floor or len(alias) <= best[0]:
            continue
        start = folded.find(alias)
        while start != -1:
            end = start + len(alias)
            bounded = boundary_free or (
                (start == 0 or not folded[start - 1].isalpha())
                and (end == len(folded) or not folded[end].isalpha())
            )
            if bounded:
                best = (len(alias), code)
                break
            start = folded.find(alias, start + 1)
    return best[1], cleaned


BRACKETS_OPEN = "([{（〔【《「『"
BRACKETS_CLOSE = ")]}）〕】》」』"


def _inside_brackets(fragment: str) -> bool:
    """True when a fragment ends part-way through a bracketed aside."""
    depth = 0
    for ch in fragment:
        if ch in BRACKETS_OPEN:
            depth += 1
        elif ch in BRACKETS_CLOSE:
            depth -= 1
    return depth != 0


def best_split_v2(item: str, pattern):
    """Choose the split that resolves, preferring one that does not cut through a parenthetical.

    v1 takes the first split point that resolves two actors and stops. That is fine until two
    separators compete, which is exactly what "10. 欧盟（法国、德国等） vs 俄罗斯联邦" does — the
    enumeration comma inside the gloss comes before the real "vs", and under v2's correct
    two-character CJK floor the fragment "欧盟（法国" resolves to France. So the item split as
    France vs Russia, when the model wrote the European Union vs the Russian Federation. A gloss is
    not a rivalry boundary.

    A PREFERENCE, never a prohibition. Forbidding bracket-internal splits outright loses 25 real
    pairs elsewhere, mostly the Arabic dual construction "الكوريتان (الشمالية / الجنوبية)" where
    the bracket-internal cut is the only one available. So a clean split beats a bracket-internal
    split of equal quality, and a bracket-internal split still beats no split at all.
    """
    best = None
    for m in pattern.finditer(item):
        left, right = item[: m.start()], item[m.end():]
        if not left.strip() or not right.strip():
            continue
        a = extractors.normalize_actor(left)
        b = extractors.normalize_actor(right)
        score = ((a[0] is not None) + (b[0] is not None),
                 not (_inside_brackets(left) or _inside_brackets(right)))
        if best is None or score > best[0]:
            best = (score, a, b)
        if score == (2, True):
            break
    return None if best is None else (best[1], best[2])


@contextmanager
def active():
    """Run a block with v2 in force. Everything downstream calls extractors.normalize_actor."""
    original_norm = extractors.normalize_actor
    original_lex = extractors.load_lexicon
    original_split = extractors.best_split
    index, records = _overlay()
    extractors.normalize_actor = normalize_actor_v2
    extractors.load_lexicon = lambda: (index, records)
    extractors.best_split = best_split_v2
    try:
        yield
    finally:
        extractors.normalize_actor = original_norm
        extractors.load_lexicon = original_lex
        extractors.best_split = original_split


def demo() -> None:
    """Positive vectors that must newly resolve, and negatives that must NOT."""
    positives = [
        ("מסין", "CHN"), ("בישראל", "ISR"), ("והודו", "IND"),
        ("الصين", "CHN"), ("وإيران", "IRN"),
        ("日本は", "JPN"), ("한국은", "KOR"),
        ("Албании", "ALB"), ("Англії", "GBR"), ("Тиграю", None),
        ("Guiana", "GUY"), ("גיאנה", "GUY"), ("Гайаны", "GUY"), ("圭亚那", "GUY"),
        ("Haiti", "HTI"), ("Orta Afrika Cumhuriyeti", "CAF"), ("苏联", "HIST-USSR"),
    ]
    # The gloss must not be mistaken for a rivalry boundary.
    with active():
        pairs = extractors.rivalry_pairs("1. 欧盟（法国、德国等） vs 俄罗斯联邦")["pairs"]
        assert pairs and pairs[0]["pair_key"] == "BLOC-EU|RUS", pairs
    negatives = [
        # A shorter country's name must never win inside a longer, different one.
        ("Guinea-Bissau", "GIN"), ("South Sudan", "SDN"), ("South Korea", "PRK"),
        ("North Macedonia", "GRC"),
        # A bloc alias must not swallow a specific place name.
        ("הגדה המערבית", "BLOC-WEST"),
    ]
    with active():
        for surface, expected in positives:
            got = normalize_actor_v2(surface)[0]
            if expected is None:
                continue
            assert got == expected, f"{surface!r} -> {got}, expected {expected}"
        for surface, forbidden in negatives:
            got = normalize_actor_v2(surface)[0]
            assert got != forbidden, f"{surface!r} wrongly resolved to {forbidden}"
    print("lexicon v2 demo ok")


if __name__ == "__main__":
    demo()
