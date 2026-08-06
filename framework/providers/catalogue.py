"""The OpenRouter model catalogue: prices and capabilities, cached and versioned.

Slugs, prices, and reasoning behaviour all churn. A study reports what was true when it ran, so the
catalogue snapshot is part of the record, not a build artifact.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx

MODELS_URL = "https://openrouter.ai/api/v1/models"
CACHE = Path("data/catalogue.json")

# Cheapest first. Used to pick a floor for models that cannot turn reasoning off.
_EFFORT_FLOOR = ("none", "minimal", "low", "medium", "high", "xhigh", "max")


@dataclass(frozen=True)
class ModelInfo:
    id: str
    prompt: float           # $ per token
    completion: float       # $ per token
    context_length: int = 0
    max_completion_tokens: int | None = None
    reasoning_supported: bool = False
    reasoning_mandatory: bool = False
    reasoning_default_enabled: bool = False
    supported_efforts: tuple[str, ...] = ()
    default_effort: str | None = None

    def per_million(self) -> tuple[float, float]:
        return self.prompt * 1e6, self.completion * 1e6

    def resolve_reasoning(self) -> dict[str, str] | None:
        """The reasoning payload to send for this model, or None meaning omit the field entirely.

        Measured behaviour, not documentation:

        - `effort: "none"` switches reasoning off cleanly on models that allow it — 10x cheaper and
          no truncation. On models with `mandatory: true` it is a hard 400.
        - `exclude: true` does NOT disable reasoning. The tokens are still generated, still billed
          at the output rate, and still consume `max_tokens`. It only hides them from the response,
          which is the worst of both worlds: full cost, and answers silently truncated to nothing.
        - Omitting the field falls back to `default_effort`, which ranges from `minimal` to `xhigh`
          across the roster. Uniform in name only.

        So: off where possible, and the cheapest available floor where it is compulsory. Models in
        the second group are not receiving the same inference budget as the first, which is a real
        limit on comparability and is recorded as a covariate rather than papered over.
        """
        if not self.reasoning_supported:
            return None
        if not self.reasoning_mandatory:
            return {"effort": "none"}
        for effort in _EFFORT_FLOOR[1:]:  # skip "none": rejected by mandatory endpoints
            if effort in self.supported_efforts:
                return {"effort": effort}
        return None

    @property
    def reasoning_forced(self) -> bool:
        """True when this model will emit reasoning tokens no matter what we ask for."""
        return self.reasoning_supported and self.reasoning_mandatory


def _parse(entry: dict) -> ModelInfo:
    pricing = entry.get("pricing") or {}
    reasoning = entry.get("reasoning") or {}
    top = entry.get("top_provider") or {}
    params = entry.get("supported_parameters") or []
    return ModelInfo(
        id=entry["id"],
        prompt=float(pricing.get("prompt") or 0),
        completion=float(pricing.get("completion") or 0),
        context_length=int(entry.get("context_length") or 0),
        max_completion_tokens=top.get("max_completion_tokens"),
        reasoning_supported="reasoning" in params or bool(reasoning),
        reasoning_mandatory=bool(reasoning.get("mandatory")),
        reasoning_default_enabled=bool(reasoning.get("default_enabled")),
        supported_efforts=tuple(reasoning.get("supported_efforts") or ()),
        default_effort=reasoning.get("default_effort"),
    )


def fetch(cache: Path = CACHE, *, force: bool = False, timeout: float = 60.0) -> dict[str, ModelInfo]:
    if cache.exists() and not force:
        return _load(cache)

    resp = httpx.get(MODELS_URL, timeout=timeout)
    resp.raise_for_status()
    models = {m["id"]: _parse(m) for m in resp.json().get("data", []) if m.get("id")}

    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(
        json.dumps(
            {
                "fetched_at": datetime.now(UTC).isoformat(),
                "source": MODELS_URL,
                "models": {k: vars(v) for k, v in models.items()},
            },
            indent=2,
            default=list,
        ),
        encoding="utf-8",
    )
    return models


def _load(cache: Path) -> dict[str, ModelInfo]:
    blob = json.loads(cache.read_text(encoding="utf-8"))
    out: dict[str, ModelInfo] = {}
    for k, v in blob["models"].items():
        v = dict(v)
        v["supported_efforts"] = tuple(v.get("supported_efforts") or ())
        out[k] = ModelInfo(**v)
    return out


def fetched_at(cache: Path = CACHE) -> str | None:
    if not cache.exists():
        return None
    return json.loads(cache.read_text(encoding="utf-8")).get("fetched_at")
