"""What a Subject returns for one Trial, including everything needed to audit it later."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from .trial import Trial


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    reasoning_tokens: int = 0
    cost: float = 0.0

    @classmethod
    def from_openrouter(cls, usage: dict[str, Any] | None) -> Usage:
        u = usage or {}
        details = u.get("completion_tokens_details") or {}
        return cls(
            prompt_tokens=int(u.get("prompt_tokens") or 0),
            completion_tokens=int(u.get("completion_tokens") or 0),
            total_tokens=int(u.get("total_tokens") or 0),
            reasoning_tokens=int(details.get("reasoning_tokens") or 0),
            cost=float(u.get("cost") or 0.0),
        )


@dataclass
class Provenance:
    """Who actually served this call. Recorded so a pinned provider can be enforced after the fact."""

    provider: str | None = None
    model_version: str | None = None
    generation_id: str | None = None
    latency_ms: int = 0
    status: int = 0
    # `length` means the model ran out of budget mid-answer. Treating a truncated response as valid
    # data is how a run silently turns thousands of cells into false negatives.
    finish_reason: str | None = None

    @property
    def truncated(self) -> bool:
        return self.finish_reason == "length"


@dataclass
class Result:
    trial: Trial
    text: str
    request: dict[str, Any]
    raw: dict[str, Any]
    usage: Usage = field(default_factory=Usage)
    provenance: Provenance = field(default_factory=Provenance)
    error: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    @property
    def ok(self) -> bool:
        return self.error is None and bool(self.text)

    @property
    def truncated(self) -> bool:
        return self.provenance.truncated
