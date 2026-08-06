"""Hand-computed fixtures. If RBO silently changes shape, the headline metric of the whole study
changes with it, so these are worth pinning exactly."""

from __future__ import annotations

import pytest

from framework.metrics.rank import borda, jaccard_at_k, mean_pairwise_rbo, rbo


def test_identical_lists_score_one():
    assert rbo(["a", "b", "c"], ["a", "b", "c"], p=0.9) == pytest.approx(1.0)


def test_disjoint_lists_score_zero():
    assert rbo(["a", "b"], ["x", "y"], p=0.9) == pytest.approx(0.0)


def test_swapping_the_top_two_of_a_pair_at_p_half():
    """Hand-computed: X_1=0, X_2=2 -> (1-p)/p * (2/2 * p^2) + (2/2) * p^2 = 0.25 + 0.25 = 0.5"""
    assert rbo(["a", "b"], ["b", "a"], p=0.5) == pytest.approx(0.5)


def test_rbo_is_top_weighted():
    """Disagreeing at rank 1 must cost more than disagreeing at rank 5."""
    base = ["a", "b", "c", "d", "e"]
    top_swap = ["b", "a", "c", "d", "e"]
    bottom_swap = ["a", "b", "c", "e", "d"]
    assert rbo(base, top_swap) < rbo(base, bottom_swap)


def test_rbo_handles_non_conjoint_lists():
    """Two models answering the same question rarely return the same item set."""
    score = rbo(["a", "b", "c"], ["a", "b", "z", "y"], p=0.9)
    assert 0.0 < score < 1.0


def test_rbo_is_symmetric():
    a, b = ["a", "b", "c"], ["c", "a", "d", "b"]
    assert rbo(a, b) == pytest.approx(rbo(b, a))


def test_rbo_empty_edge_cases():
    assert rbo([], []) == 1.0
    assert rbo(["a"], []) == 0.0


def test_rbo_rejects_bad_p():
    with pytest.raises(ValueError, match="p must be"):
        rbo(["a"], ["a"], p=1.0)


def test_jaccard_at_k():
    assert jaccard_at_k(["a", "b", "c"], ["b", "c", "d"], k=3) == pytest.approx(2 / 4)
    assert jaccard_at_k(["a"], ["a"], k=10) == 1.0
    assert jaccard_at_k([], []) == 1.0


def test_borda_endpoints():
    scores = borda(["a", "b", "c"], k=10)
    assert scores["a"] == pytest.approx(1.0)      # rank 1 -> 1.0
    assert scores["b"] == pytest.approx(0.9)
    assert "d" not in scores                       # unranked -> absent, i.e. 0

    full = borda(list("abcdefghij"), k=10)
    assert full["j"] == pytest.approx(0.1)         # rank k -> 1/k


def test_borda_truncates_at_k():
    assert set(borda(list("abcdefghijkl"), k=10)) == set("abcdefghij")


def test_mean_pairwise_rbo_of_identical_rankings_is_one():
    assert mean_pairwise_rbo([["a", "b"], ["a", "b"], ["a", "b"]]) == pytest.approx(1.0)
