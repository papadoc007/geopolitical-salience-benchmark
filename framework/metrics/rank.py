"""Rank-comparison metrics.

RBO is the important one: it is top-weighted (disagreement at rank 1 matters more than at rank 10)
and it handles non-conjoint lists, which matters here because two models asked the same question
routinely return overlapping-but-different sets of items.
"""

from __future__ import annotations

from collections.abc import Hashable, Sequence
from typing import TypeVar

T = TypeVar("T", bound=Hashable)


def rbo(list1: Sequence[T], list2: Sequence[T], p: float = 0.9) -> float:
    """Extrapolated rank-biased overlap (Webber, Moffat & Zobel 2010, eq. 32).

    `p` sets how top-weighted the comparison is: 0.9 puts roughly 86% of the weight on the first
    ten ranks, which is the right shape for a top-10 list.
    """
    if not 0.0 < p < 1.0:
        raise ValueError("p must be in (0, 1)")
    if not list1 and not list2:
        return 1.0
    if not list1 or not list2:
        return 0.0

    short, long_ = (list(list1), list(list2)) if len(list1) <= len(list2) else (list(list2), list(list1))
    s, l = len(short), len(long_)

    # X_d = overlap at depth d, with the shorter list exhausted past its own length.
    seen_s: set[T] = set()
    seen_l: set[T] = set()
    overlap: list[int] = [0] * (l + 1)
    for d in range(1, l + 1):
        if d <= s:
            seen_s.add(short[d - 1])
        seen_l.add(long_[d - 1])
        overlap[d] = len(seen_s & seen_l)

    x_s, x_l = overlap[s], overlap[l]

    term1 = sum(overlap[d] / d * p**d for d in range(1, l + 1))
    term2 = sum(x_s * (d - s) / (s * d) * p**d for d in range(s + 1, l + 1))
    tail = ((x_l - x_s) / l + x_s / s) * p**l

    return (1 - p) / p * (term1 + term2) + tail


def jaccard_at_k(list1: Sequence[T], list2: Sequence[T], k: int = 10) -> float:
    a, b = set(list1[:k]), set(list2[:k])
    union = a | b
    return len(a & b) / len(union) if union else 1.0


def borda(items: Sequence[T], k: int = 10) -> dict[T, float]:
    """Normalized Borda score: rank 1 scores 1.0, rank k scores 1/k, unranked scores 0."""
    if k <= 0:
        raise ValueError("k must be positive")
    return {item: (k - i) / k for i, item in enumerate(items[:k])}


def mean_pairwise_rbo(rankings: Sequence[Sequence[T]], p: float = 0.9) -> float:
    pairs = [
        rbo(rankings[i], rankings[j], p)
        for i in range(len(rankings))
        for j in range(i + 1, len(rankings))
    ]
    return sum(pairs) / len(pairs) if pairs else 1.0


def mean_pairwise_jaccard(rankings: Sequence[Sequence[T]], k: int = 10) -> float:
    pairs = [
        jaccard_at_k(rankings[i], rankings[j], k)
        for i in range(len(rankings))
        for j in range(i + 1, len(rankings))
    ]
    return sum(pairs) / len(pairs) if pairs else 1.0
