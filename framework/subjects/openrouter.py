from __future__ import annotations

from typing import Any

from ..core.errors import PermanentError, TransientError
from ..core.result import Provenance, Result, Usage
from ..core.trial import Trial
from ..providers.catalogue import ModelInfo
from ..providers.openrouter import OpenRouterProvider, extract_text


class OpenRouterSubject:
    """One model at fixed inference settings."""

    def __init__(
        self,
        subject_id: str,
        provider: OpenRouterProvider,
        info: ModelInfo | None = None,
    ) -> None:
        self.id = subject_id
        self.provider = provider
        self.info = info

    def resolve_reasoning(self, requested: Any) -> dict[str, Any] | None:
        """`auto` means: ask the catalogue what this specific model needs.

        There is no single reasoning setting that is correct for every model, which is why this is
        resolved per subject rather than written once in the config. See
        `ModelInfo.resolve_reasoning` for the measured behaviour behind the rule.
        """
        if requested == "auto":
            return self.info.resolve_reasoning() if self.info else None
        return requested or None

    def build_body(self, trial: Trial) -> dict[str, Any]:
        p = dict(trial.params)
        body: dict[str, Any] = {
            "model": self.id,
            "messages": [dict(m) for m in trial.messages],
            "temperature": p.get("temperature", 1.0),
            "top_p": p.get("top_p", 1.0),
            "max_tokens": p.get("max_tokens", 400),
        }
        reasoning = self.resolve_reasoning(p.get("reasoning", "auto"))
        if reasoning:
            body["reasoning"] = reasoning
        if p.get("pin"):
            # Never the Auto Router: every request names an explicit slug, and for open-weight
            # models the upstream provider and quantization are pinned too, so run-to-run
            # infrastructure drift cannot masquerade as model behaviour.
            body["provider"] = p["pin"]
        for k, v in (p.get("extra") or {}).items():
            body[k] = v
        return body

    async def run(self, trial: Trial) -> Result:
        body = self.build_body(trial)
        try:
            call = await self.provider.chat(body)
        except (TransientError, PermanentError) as exc:
            return Result(
                trial=trial,
                text="",
                request=body,
                raw={},
                provenance=Provenance(status=0),
                error=f"{type(exc).__name__}: {exc}",
            )

        raw = call.raw
        choice = (raw.get("choices") or [{}])[0]
        return Result(
            trial=trial,
            text=extract_text(raw),
            request=body,
            raw=raw,
            usage=Usage.from_openrouter(raw.get("usage")),
            provenance=Provenance(
                # `provider` is read defensively: it is present in practice but is not a documented
                # guarantee, and a missing value must not lose the rest of the record.
                provider=raw.get("provider"),
                model_version=raw.get("model"),
                generation_id=raw.get("id"),
                latency_ms=call.latency_ms,
                status=call.status,
                finish_reason=choice.get("finish_reason"),
            ),
        )
