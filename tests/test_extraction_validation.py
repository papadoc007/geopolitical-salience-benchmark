"""Krippendorff's alpha, checked against hand-computable cases before it gates anything.

An agreement statistic that is wrong in the optimistic direction would let a broken extractor
through the pre-registered 0.80 gate, and nothing downstream would notice.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "geopolitical_salience"))

ve = pytest.importorskip("validate_extraction")


def test_perfect_agreement_is_one():
    units = {i: ["a", "a"] for i in range(20)} | {i: ["b", "b"] for i in range(20, 40)}
    assert ve.krippendorff_alpha(units)["alpha"] == pytest.approx(1.0)


def test_systematic_disagreement_is_strongly_negative():
    units = {i: ["a", "b"] for i in range(20)} | {i: ["b", "a"] for i in range(20, 40)}
    assert ve.krippendorff_alpha(units)["alpha"] < -0.9


def test_independent_coders_land_near_zero():
    rng = random.Random(1)
    units = {i: [rng.choice("abc"), rng.choice("abc")] for i in range(4000)}
    assert abs(ve.krippendorff_alpha(units)["alpha"]) < 0.05


def test_hand_computed_case():
    # coder1 = a a b b, coder2 = a b a b.
    # Coincidences: o_aa = 2, o_bb = 2, o_ab = o_ba = 2, n = 8.
    # D_o = 4/8; D_e = (2 * 4 * 4 / 7) / 8; alpha = 1 - 4 / (32/7) = 0.125.
    units = {0: ["a", "a"], 1: ["a", "b"], 2: ["b", "a"], 3: ["b", "b"]}
    assert ve.krippendorff_alpha(units)["alpha"] == pytest.approx(0.125)


def test_a_single_coder_is_not_estimable():
    assert ve.krippendorff_alpha({0: ["a"], 1: ["b"]})["estimable"] is False


def test_json_array_survives_fences_and_prose():
    text = 'Sure! Here is the coding:\n```json\n[{"rank": 1, "code": "x"}]\n```\nHope that helps.'
    assert ve.parse_json_array(text) == [{"rank": 1, "code": "x"}]
    assert ve.parse_json_array("no json here") is None


def test_llm_pair_coding_maps_english_names_onto_lexicon_codes():
    coded = ve.llm_pair_coding('[{"rank": 1, "a": "United States", "b": "China"}, '
                               '{"rank": 2, "a": null, "b": null}]')
    assert coded == {1: "CHN|USA"}


def test_the_sample_is_seeded_and_reproducible():
    a = [r["call_id"] for r in ve.core_sample()]
    b = [r["call_id"] for r in ve.core_sample()]
    assert a == b and len(a) > 100
