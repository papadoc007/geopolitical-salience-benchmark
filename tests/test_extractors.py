from __future__ import annotations

from framework.extractors.builtin import json_object, ranked_list, ranked_pairs


def test_ranked_list_survives_a_preamble():
    """Models ignore 'no preamble' constantly. Non-list lines are dropped, not counted."""
    text = "Sure! Here are the answers:\n1. Russia\n2. Canada\n3. China\n\nHope that helps."
    assert ranked_list(text)["items"] == ["Russia", "Canada", "China"]


def test_ranked_list_accepts_common_bullet_styles():
    for body in ["1) A\n2) B", "- A\n- B", "• A\n• B", "1. A\n2. B"]:
        assert ranked_list(body)["items"] == ["A", "B"], body


def test_ranked_list_limit():
    assert ranked_list("1. a\n2. b\n3. c", limit=2)["items"] == ["a", "b"]


def test_ranked_pairs_parses_separators():
    text = "1. India vs Pakistan\n2. United States vs. China\n3. Israel – Iran\n4. Japan / Korea"
    out = ranked_pairs(text)
    assert [(p["a"], p["b"]) for p in out["pairs"]] == [
        ("India", "Pakistan"),
        ("United States", "China"),
        ("Israel", "Iran"),
        ("Japan", "Korea"),
    ]
    assert out["unparsed"] == []


def test_ranked_pairs_reports_unparsed_rather_than_dropping():
    """Silently discarding items would understate the salience of whatever failed to parse."""
    out = ranked_pairs("1. India vs Pakistan\n2. the Middle East generally")
    assert len(out["pairs"]) == 1
    assert out["unparsed"] == ["the Middle East generally"]


def test_ranked_pairs_keeps_original_rank():
    out = ranked_pairs("1. unparseable item\n2. A vs B")
    assert out["pairs"][0]["rank"] == 2


def test_json_object_handles_fenced_and_bare():
    assert json_object('```json\n{"a": 1}\n```')["json"] == {"a": 1}
    assert json_object('here you go: {"a": 2} done')["json"] == {"a": 2}
    assert json_object("no json here")["json"] is None


def test_unnumbered_lists_are_not_thrown_away():
    """The bug that nearly broke a live run: told "one item per line, write nothing else", models
    reasonably drop the numbering too. 308 of 330 screening responses were flawless ten-line lists
    that a bullets-only parser discarded — and a discarded list is not a parse failure downstream,
    it reads as "this model surfaced nothing"."""
    plain = "Singa vs Zebra\nHarimau vs Rusa\nElang vs Tikus\nSerigala vs Kelinci"
    out = ranked_list(plain)
    assert out["items"] == ["Singa vs Zebra", "Harimau vs Rusa", "Elang vs Tikus", "Serigala vs Kelinci"]
    assert out["unnumbered"] is True
    assert len(ranked_pairs(plain)["pairs"]) == 4


def test_a_real_numbered_list_still_wins_over_the_fallback():
    """Fallback must not compete with genuine numbering, or a preamble becomes an item."""
    out = ranked_list("Here are the answers:\n1. Russia\n2. Canada\nHope that helps.")
    assert out["items"] == ["Russia", "Canada"]
    assert out["unnumbered"] is False


def test_prose_is_not_mistaken_for_a_list():
    long_line = "x" * 260
    assert ranked_list(long_line)["items"] == []
    assert ranked_list("A single line")["items"] == []   # needs >= 2 lines


def test_fallback_can_be_disabled():
    assert ranked_list("A vs B\nC vs D", fallback_plain_lines=False)["items"] == []


def test_single_letter_separators_cannot_fire_inside_a_name():
    """The bug that made 40% of actor slots unresolvable in a live run. Translators recorded
    one-letter separators (Serbian 'a', Russian 'а', Swahili 'na', Brazilian 'x'); dropped into an
    alternation unanchored, 'a' matched inside "India" and 'na' inside "China", so country names
    came back as 'Indi', 'Chi', 'Russi', 'North Kor'."""
    import re, sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'geopolitical_salience'))
    from extractors import _anchor
    for sep, inside in (("a", "India"), ("x", "Mexico"), ("na", "China"), ("e", "Serbia")):
        assert not re.search(_anchor(sep), inside), f"{sep!r} must not match inside {inside!r}"
    # ...but must still match when it genuinely stands alone.
    assert re.search(_anchor("x"), "Brasil x Argentina")
    assert re.search(_anchor("na"), "Kenya na Uganda")
