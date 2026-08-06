"""Model prices and dry-run projection.

A dry run that prints one number invites a nasty surprise, because output length is the dominant
term and it is not known in advance. `project` therefore returns a range: an expected case and the
worst case where every response runs to `max_tokens`.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx

from ..core.errors import ConfigError

MODELS_URL = "https://openrouter.ai/api/v1/models"
CACHE = Path("data/pricing.json")


@dataclass(frozen=True)
class Price:
    """Per-token, as OpenRouter reports it."""

    prompt: float
    completion: float
    context_length: int = 0

    def per_million(self) -> tuple[float, float]:
        return self.prompt * 1e6, self.completion * 1e6


def fetch(cache: Path = CACHE, *, force: bool = False, timeout: float = 30.0) -> dict[str, Price]:
    """Pull the live catalogue, cache it, and record when. Slugs and prices both churn; the paper
    reports what was true at run time, so the timestamp is part of the data."""
    if cache.exists() and not force:
        return _load(cache)

    resp = httpx.get(MODELS_URL, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json().get("data", [])

    table = {
        m["id"]: {
            "prompt": float(m.get("pricing", {}).get("prompt") or 0),
            "completion": float(m.get("pricing", {}).get("completion") or 0),
            "context_length": int(m.get("context_length") or 0),
        }
        for m in payload
        if m.get("id")
    }
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(
        json.dumps({"fetched_at": datetime.now(UTC).isoformat(), "models": table}, indent=2),
        encoding="utf-8",
    )
    return {k: Price(**v) for k, v in table.items()}


def _load(cache: Path) -> dict[str, Price]:
    blob = json.loads(cache.read_text(encoding="utf-8"))
    return {k: Price(**v) for k, v in blob["models"].items()}


def fetched_at(cache: Path = CACHE) -> str | None:
    if not cache.exists():
        return None
    return json.loads(cache.read_text(encoding="utf-8")).get("fetched_at")


_LATIN = re.compile(r"[A-Za-z0-9\s\.,;:!\?'\"()\-]")


def estimate_tokens(text: str) -> int:
    """Crude but script-aware token estimate.

    A flat chars/4 rule underestimates Hebrew, Arabic, Devanagari and Cyrillic by 2x and CJK by
    nearly 3x, which is exactly the wrong direction for a multilingual budget. Characters are
    bucketed by script and weighted separately. This is for projection only — real accounting
    always uses the `usage` the provider returns.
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
    prices: dict[str, Price],
    trials: list,
    *,
    expected_output_fraction: float = 0.7,
) -> dict[str, float | int]:
    """Projected cost for a list of Trials, as a range."""
    expected = worst = 0.0
    in_tokens = 0
    missing: set[str] = set()

    for t in trials:
        price = prices.get(t.subject_id)
        if price is None:
            missing.add(t.subject_id)
            continue
        prompt_text = "".join(m.get("content", "") for m in t.messages)
        n_in = estimate_tokens(prompt_text)
        max_out = int(t.params.get("max_tokens") or 400)
        in_tokens += n_in
        cost_in = n_in * price.prompt
        expected += cost_in + max_out * expected_output_fraction * price.completion
        worst += cost_in + max_out * price.completion

    if missing:
        raise ConfigError(
            "no price found for: " + ", ".join(sorted(missing)) + ". Run `crossrun sync` first."
        )

    return {
        "calls": len(trials),
        "input_tokens": in_tokens,
        "expected_usd": round(expected, 4),
        "worst_case_usd": round(worst, 4),
    }
