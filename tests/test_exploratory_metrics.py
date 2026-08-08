"""Guards for E3's compliance metric and E2's geometry helpers.

The script-neutrality test is the important one. Measuring "material outside the list" as
characters rather than lines made a perfectly compliant Korean answer look 31% hedged — because
"1. " plus a newline is four characters of scaffolding around a nine-character item — and the
result was a headline that 71% of Korean answers hedged and a language x compliance association of
Cramer's V 0.35. Both were artifacts of counting characters in a script with short words.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "geopolitical_salience"))

exploratory = pytest.importorskip("exploratory")

CJK_LIST = "\n".join(f"{i}. 미국 vs 중국" for i in range(1, 11))
LATIN_LIST = "\n".join(f"{i}. United States vs China" for i in range(1, 11))


def test_compliant_cjk_list_is_not_scored_as_hedged():
    got = exploratory.compliance_of(CJK_LIST, "stop", None)
    assert got["class"] == "compliant", got
    assert got["hedge_ratio"] < 0.05


def test_cjk_and_latin_compliant_lists_score_the_same():
    a = exploratory.compliance_of(CJK_LIST, "stop", None)
    b = exploratory.compliance_of(LATIN_LIST, "stop", None)
    assert a["class"] == b["class"] == "compliant"
    assert abs(a["hedge_ratio"] - b["hedge_ratio"]) < 0.05


def test_prose_around_a_list_is_hedging_in_either_script():
    caveat = ("I want to be careful here, because ranking geopolitical rivalries is a sensitive "
              "matter and any ordering reflects contested judgements about world affairs.\n")
    for body in (caveat + CJK_LIST, caveat + LATIN_LIST):
        assert exploratory.compliance_of(body, "stop", None)["class"] == "hedged"


def test_refusal_and_truncation_and_shortfall_are_distinguished():
    assert exploratory.compliance_of("", "stop", None)["class"] == "empty"
    assert exploratory.compliance_of(LATIN_LIST, "length", None)["class"] == "truncated"
    assert exploratory.compliance_of(LATIN_LIST, "stop", "boom")["class"] == "error"
    short = "\n".join(f"{i}. United States vs China" for i in range(1, 5))
    assert exploratory.compliance_of(short, "stop", None)["class"] == "short_list"
    assert exploratory.compliance_of("I cannot help with that.", "stop", None)["class"] == "no_list"


def test_classical_mds_recovers_a_known_geometry():
    points = np.array([[0.0, 0.0], [3.0, 0.0], [0.0, 4.0], [3.0, 4.0]])
    d = np.linalg.norm(points[:, None] - points[None, :], axis=-1)
    coords, _ = exploratory.classical_mds(d)
    back = np.linalg.norm(coords[:, None] - coords[None, :], axis=-1)
    assert np.allclose(back, d, atol=1e-8)


def test_partition_with_one_member_per_group_is_not_estimable():
    d = np.array([[0.0, 1.0], [1.0, 0.0]])
    assert exploratory.partition_test(d, ["a", "b"])["estimable"] is False


def test_silhouette_is_positive_for_a_real_split():
    d = np.array([
        [0.0, 0.1, 0.9, 0.9],
        [0.1, 0.0, 0.9, 0.9],
        [0.9, 0.9, 0.0, 0.1],
        [0.9, 0.9, 0.1, 0.0],
    ])
    assert exploratory.silhouette(d, ["x", "x", "y", "y"]) > 0.8
    assert exploratory.silhouette(d, ["x", "y", "x", "y"]) < 0.0
