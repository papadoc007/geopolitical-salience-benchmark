"""Guards for the meta-analysis machinery in the secondary family.

The double-zero test exists because its absence produced a p = 3e-05 for a claim the data cannot
support: France's lab "amplifying" France-involving rivalries, in a dataset where no model names
France as a rivalry principal in any language. The whole effect came from adding 0.5 to a table
with no events in either arm, on unequal arm sizes.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "geopolitical_salience"))

secondary = pytest.importorskip("secondary")


def test_double_zero_table_is_not_informative():
    # No events in either arm, arms of very different size: the corrected log OR is large and
    # entirely artificial, so the table must be rejected before it reaches the pooling step.
    lor, _ = secondary.log_odds_ratio(0, 16, 0, 160)
    assert lor > 2.0
    assert not secondary.informative(0, 16, 0, 160)


def test_all_events_table_is_not_informative():
    assert not secondary.informative(16, 0, 160, 0)


def test_ordinary_table_is_informative_and_signed_correctly():
    assert secondary.informative(10, 6, 2, 14)
    lor, se = secondary.log_odds_ratio(10, 6, 2, 14)
    assert lor > 0 and se > 0
    # Swapping the arms must flip the sign, or the exposed arm is not the one being reported.
    assert secondary.log_odds_ratio(2, 14, 10, 6)[0] == pytest.approx(-lor)


def test_random_effects_pooling_recovers_a_known_effect():
    effects = np.array([0.8, 1.0, 1.2, 0.9, 1.1])
    ses = np.full(5, 0.2)
    out = secondary.dersimonian_laird(effects, ses)
    assert out["estimate"] == pytest.approx(1.0, abs=0.05)
    assert out["p"] < 0.001
    assert out["i2"] < 0.5          # homogeneous by construction
    assert out["q_p"] > 0.05


def test_heterogeneity_is_detected_when_effects_disagree_in_sign():
    # The H3 shape: a pooled estimate near zero that is NOT a null, because the strata disagree.
    out = secondary.dersimonian_laird(np.array([-1.8, 1.7, 1.4, -1.0]), np.full(4, 0.3))
    assert abs(out["estimate"]) < 1.0
    assert out["q_p"] < 0.01
    assert out["i2"] > 0.9


def test_benjamini_hochberg_step_up():
    bh = secondary.benjamini_hochberg({"a": 0.001, "b": 0.30, "c": 0.60, "d": 0.90, "e": 1.0})
    assert bh["rejected"] == ["a"]
    # Adjusted p-values must be monotone in the raw ordering.
    adjusted = [row["adjusted_p"] for row in bh["ordered"]]
    assert adjusted == sorted(adjusted)
