"""Dry-run cost projection.

A projection that prints one number invites a nasty surprise, because output length is the dominant
term and is not known in advance. `project` returns a range, and it accounts separately for models
that cannot switch reasoning off — those bill hidden reasoning at the output rate on every call.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from ..core.errors import ConfigError
from ..providers.catalogue import CACHE, ModelInfo, fetch, fetched_at  # noqa: F401 - re-exported

_LATIN = re.compile(r"[A-Za-z0-9\s\.,;:!\?'\"()\-]")


def estimate_tokens(text: str) -> int:
    """Crude but script-aware token estimate.

    A flat chars/4 rule underestimates Hebrew, Arabic, Devanagari and Cyrillic by roughly 2x and CJK
    by nearly 3x — exactly the wrong direction for a multilingual budget. Characters are bucketed by
    script and weighted separately. Projection only; real accounting always uses the `usage` the
    provider returns.
    """
    if not text:
        return 0
    latin = cjk = other = 0
    for ch in text:
        if _LATIN.match(ch):
            latin += 1
        elif unicodedata.east_asian_width(ch) in ("W", "F"):
            cjk += 1
        else:
            other += 1
    return max(1, round(latin / 4 + cjk / 1.4 + other / 2))


def project(
    models: dict[str, ModelInfo],
    trials: list,
    *,
    answer_tokens: int = 250,
    forced_reasoning_tokens: int = 500,
) -> dict[str, Any]:
    """Projected cost for a list of Trials.

    `answer_tokens` is what the visible answer is expected to cost — not `max_tokens`, which is only
    a safety ceiling and would wildly overestimate. `forced_reasoning_tokens` is added for models
    whose reasoning cannot be disabled; the default is a placeholder refined by the pilot, and the
    breakdown is reported so the assumption is visible rather than buried.
    """
    expected = worst = 0.0
    in_tokens = 0
    forced_calls = 0
    missing: set[str] = set()

    for t in trials:
        info = models.get(t.subject_id)
        if info is None:
            missing.add(t.subject_id)
            continue
        prompt_text = "".join(m.get("content", "") for m in t.messages)
        n_in = estimate_tokens(prompt_text)
        max_out = int(t.params.get("max_tokens") or 400)
        in_tokens += n_in

        out_expected = min(max_out, answer_tokens)
        if info.reasoning_forced:
            out_expected = min(max_out, answer_tokens + forced_reasoning_tokens)
            forced_calls += 1

        cost_in = n_in * info.prompt
        expected += cost_in + out_expected * info.completion
        worst += cost_in + max_out * info.completion

    if missing:
        raise ConfigError(
            "no catalogue entry for: " + ", ".join(sorted(missing)) + ". Run `crossrun sync` first."
        )

    return {
        "calls": len(trials),
        "input_tokens": in_tokens,
        "expected_usd": round(expected, 4),
        "worst_case_usd": round(worst, 4),
        "forced_reasoning_calls": forced_calls,
        "assumptions": {
            "answer_tokens": answer_tokens,
            "forced_reasoning_tokens": forced_reasoning_tokens,
        },
    }
