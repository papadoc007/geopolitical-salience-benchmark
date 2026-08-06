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
