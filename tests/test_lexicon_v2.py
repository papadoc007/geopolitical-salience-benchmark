"""Guards for lexicon v2 — the affix tolerance clause 6 mandates, plus the observed-surface overlay.

The negative vectors are the point. A matcher that is too permissive silently moves salience from
one country to another, which is far worse than one that is too strict: nothing downstream can
detect it, and the resulting number looks perfectly reasonable. v1 read "Somali" as Mali, "Burkina
Faso" as China, and "Западной Сахары" — Western Sahara — as the Western civilizational bloc, all
through an unguarded containment fallback, and every one of those produced a confident wrong answer.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "geopolitical_salience"))

lexicon_v2 = pytest.importorskip("lexicon_v2")
extractors = pytest.importorskip("extractors")

def resolve(surface: str):
    """Resolve under v2, and leave v1 in force afterwards — as every caller must."""
    with lexicon_v2.active():
        return lexicon_v2.normalize_actor_v2(surface)


@pytest.mark.parametrize(
    "surface,expected",
    [
        # clitic-prefix stripping — clause 6, ar/he/fa/ur
        ("מסין", "CHN"), ("בישראל", "ISR"), ("והודו", "IND"), ("الصين", "CHN"),
        # particle stripping — clause 6, ko/ja
        ("日本は", "JPN"), ("한국은", "KOR"),
        # case-form tolerance — clause 6, ru/uk/sr
        ("Албании", "ALB"),
        # the overlay: surfaces the models produced that v1 could not resolve at all
        ("Guiana", "GUY"), ("גיאנה", "GUY"), ("Гайаны", "GUY"), ("圭亚那", "GUY"),
        ("Haiti", "HTI"), ("Orta Afrika Cumhuriyeti", "CAF"), ("苏联", "HIST-USSR"),
        ("Hollanda", "NLD"), ("Somali", "SOM"),
    ],
)
def test_newly_resolves(surface, expected):
    assert resolve(surface)[0] == expected


@pytest.mark.parametrize(
    "surface,forbidden",
    [
        # A shorter country's name must never win inside a longer, different one. Every one of
        # these was a live v1 mis-resolution.
        ("Somali", "MLI"),
        ("Somalie", "MLI"),
        ("Burkina Faso", "CHN"),
        ("Guinea-Bissau", "GIN"),
        ("South Sudan", "SDN"),
        ("South Korea", "PRK"),
        # A bloc alias must not swallow a specific place name.
        ("הגדה המערבית", "BLOC-WEST"),
        ("Западной Сахары", "BLOC-WEST"),
        ("Sahara Occidental", "BLOC-WEST"),
    ],
)
def test_does_not_mis_resolve(surface, forbidden):
    assert resolve(surface)[0] != forbidden


def test_transformations_only_ever_produce_exact_hits():
    """The safety property: a rule may reveal a listed alias, never invent one.

    A nonsense surface with a strippable prefix must not resolve to anything, because the stem it
    leaves behind is in nobody's alias table.
    """
    for surface in ("מזזזזז", "الزززز", "ゾゾゾは", "Абвгдежз"):
        assert resolve(surface)[0] is None, surface


def test_boundary_free_matching_is_reserved_for_the_space_free_scripts():
    """Clause 6 grants boundary-free longest-match to zh/zh-Hant/ja specifically."""
    # CJK: no boundaries exist, so a two-character name inside a longer run must still match.
    assert resolve("中国（大陸）")[0] == "CHN"
    # Latin/Hebrew: an alias ending mid-word is not an occurrence of that name.
    assert resolve("Burkina")[0] != "CHN"


def test_overlay_aliases_are_all_surfaces_from_the_corpus():
    """Every alias added must be evidenced, not invented."""
    import yaml

    path = ROOT / "experiments" / "geopolitical_salience" / "entities_v2_overlay.yaml"
    blob = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert blob["version"] == 2
    assert blob["add_aliases"], "overlay carries no aliases"
    # Nothing may be added without a recorded count of how often it appeared.
    for code in blob["add_aliases"]:
        assert blob["evidence_slots"].get(code, 0) > 0, code
    # And the declined list must carry a reason for every entry.
    for entry in blob["declined"]:
        assert entry["reason"] and entry["surfaces"]


def test_v1_is_restored_after_the_context_exits():
    """v1 is the pre-registered result of record. v2 must never leak out of its own block.

    'Somali' is the sharpest probe available: v1 resolves it to MLI, wrongly, by matching 'mali'
    inside it, and v2 resolves it to SOM. If the two ever disagreed about which is in force, every
    number in the repository would depend on import order.
    """
    assert extractors.normalize_actor("Somali")[0] == "MLI"
    with lexicon_v2.active():
        assert extractors.normalize_actor("Somali")[0] == "SOM"
    assert extractors.normalize_actor("Somali")[0] == "MLI"


def test_a_parenthetical_gloss_is_not_a_rivalry_boundary():
    """The enumeration comma inside a gloss must not beat the real separator.

    "10. 欧盟（法国、德国等） vs 俄罗斯联邦" is the European Union versus the Russian Federation,
    glossed as "(France, Germany etc.)". v1 stopped at the first split that resolved two actors,
    and under v2's correct two-character CJK floor that split is the comma inside the bracket,
    yielding France versus Russia. A gloss is not a boundary.
    """
    with lexicon_v2.active():
        pairs = extractors.rivalry_pairs("1. 欧盟（法国、德国等） vs 俄罗斯联邦")["pairs"]
    assert [p["pair_key"] for p in pairs] == ["BLOC-EU|RUS"]


def test_bracket_preference_is_a_preference_not_a_prohibition():
    """A bracket-internal split still beats no split at all.

    "台湾海峡（中国 vs 台湾周辺）" — the Taiwan Strait, glossed as China versus the area around
    Taiwan — wraps the WHOLE item in a bracket, so every available cut is bracket-internal.
    Forbidding them outright drops a real China-Taiwan pair, and 24 others like it.
    """
    with lexicon_v2.active():
        pairs = extractors.rivalry_pairs("1. 台湾海峡（中国 vs 台湾周辺）")["pairs"]
    assert [p["pair_key"] for p in pairs] == ["CHN|TWN"]
