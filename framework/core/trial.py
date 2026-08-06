"""One cell of an experiment grid.

`dimensions` is an open dict rather than fixed fields. That single choice is what lets the same
engine run `language x subject x question` for GSB and `agent x scenario x environment` for
somebody else's experiment without touching the runner, the storage layer, or the control panel.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

Message = dict[str, str]


def canonical_json(obj: Any) -> str:
    """Stable serialization: key order never affects the bytes."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def hash_messages(messages: Sequence[Message]) -> str:
    return hashlib.sha256(canonical_json(list(messages)).encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class Trial:
    experiment_id: str
    subject_id: str
    prompt_id: str
    dimensions: Mapping[str, str]
    run: int
    params: Mapping[str, Any]
    messages: tuple[Message, ...]
    prompt_hash: str
    arm: str = "main"
    tier: int = 0

    @classmethod
    def create(
        cls,
        *,
        experiment_id: str,
        subject_id: str,
        prompt_id: str,
        dimensions: Mapping[str, str],
        run: int,
        params: Mapping[str, Any],
        messages: Sequence[Message],
        arm: str = "main",
        tier: int = 0,
    ) -> Trial:
        return cls(
            experiment_id=experiment_id,
            subject_id=subject_id,
            prompt_id=prompt_id,
            dimensions=dict(dimensions),
            run=run,
            params=dict(params),
            messages=tuple(messages),
            prompt_hash=hash_messages(messages),
            arm=arm,
            tier=tier,
        )

    def identity(self) -> dict[str, Any]:
        """Everything the call_id is derived from.

        `messages` is represented by `prompt_hash` rather than included verbatim: editing a prompt
        file changes the hash and therefore invalidates the cached call, which is the behaviour we
        want, while the id stays short and the raw text lives in storage.
        """
        return {
            "experiment_id": self.experiment_id,
            "subject_id": self.subject_id,
            "prompt_id": self.prompt_id,
            "dimensions": dict(self.dimensions),
            "run": self.run,
            "params": dict(self.params),
            "arm": self.arm,
            "tier": self.tier,
            "prompt_hash": self.prompt_hash,
        }

    @property
    def call_id(self) -> str:
        return hashlib.sha256(canonical_json(self.identity()).encode("utf-8")).hexdigest()[:32]

    def label(self) -> str:
        dims = " ".join(f"{k}={v}" for k, v in sorted(self.dimensions.items()))
        return f"{self.subject_id} {self.prompt_id} {dims} r{self.run}"
