"""OpenRouter transport: auth, retries, backoff, provenance capture.

Deliberately thin. It knows about HTTP and about OpenRouter's response shape, and nothing about
experiments.
"""

from __future__ import annotations

import asyncio
import os
import random
import time
from dataclasses import dataclass
from typing import Any

import httpx

from ..core.errors import PermanentError, TransientError

BASE_URL = "https://openrouter.ai/api/v1"

# 408 and 429 are worth retrying despite being 4xx; everything else in that range means the request
# itself is wrong and retrying just burns time.
_RETRYABLE_4XX = {408, 409, 425, 429}


@dataclass
class Call:
    raw: dict[str, Any]
    status: int
    latency_ms: int
    attempts: int


class OpenRouterProvider:
    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = BASE_URL,
        timeout: float = 120.0,
        attempts: int = 5,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        app_url: str | None = None,
        app_title: str | None = None,
    ) -> None:
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY", "")
        if not self.api_key:
            raise PermanentError("OPENROUTER_API_KEY is not set (copy .env.example to .env)")
        self.base_url = base_url.rstrip("/")
        self.attempts = attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        # Optional attribution headers so runs are identifiable in the OpenRouter dashboard.
        if app_url or os.environ.get("OPENROUTER_APP_URL"):
            headers["HTTP-Referer"] = app_url or os.environ["OPENROUTER_APP_URL"]
        if app_title or os.environ.get("OPENROUTER_APP_TITLE"):
            headers["X-Title"] = app_title or os.environ["OPENROUTER_APP_TITLE"]
        self.client = httpx.AsyncClient(timeout=timeout, headers=headers)

    async def aclose(self) -> None:
        await self.client.aclose()

    async def chat(self, body: dict[str, Any]) -> Call:
        url = f"{self.base_url}/chat/completions"
        last: Exception | None = None

        for attempt in range(1, self.attempts + 1):
            started = time.perf_counter()
            try:
                resp = await self.client.post(url, json=body)
                latency_ms = int((time.perf_counter() - started) * 1000)

                if resp.status_code >= 500 or resp.status_code in _RETRYABLE_4XX:
                    last = TransientError(f"HTTP {resp.status_code}: {resp.text[:200]}")
                elif resp.status_code >= 400:
                    raise PermanentError(f"HTTP {resp.status_code}: {resp.text[:400]}")
                else:
                    raw = resp.json()
                    # OpenRouter surfaces upstream failures with a 200 and an `error` object.
                    if isinstance(raw, dict) and raw.get("error"):
                        msg = str(raw["error"])[:400]
                        code = (raw["error"] or {}).get("code") if isinstance(raw["error"], dict) else None
                        if isinstance(code, int) and (code >= 500 or code in _RETRYABLE_4XX):
                            last = TransientError(f"upstream {code}: {msg}")
                        else:
                            raise PermanentError(f"upstream error: {msg}")
                    else:
                        return Call(raw=raw, status=resp.status_code, latency_ms=latency_ms,
                                    attempts=attempt)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last = TransientError(f"{type(exc).__name__}: {exc}")
            except ValueError as exc:
                # A 200 whose body is not valid JSON: a truncated response, a proxy error page, a
                # stray keepalive frame. Rare — and it killed a 25-minute run at 8,597 calls,
                # because it was the one failure mode that escaped the retry loop and took the
                # whole process with it. Transient by nature; the same request succeeds on retry.
                last = TransientError(f"malformed JSON body: {exc}")

            if attempt < self.attempts:
                delay = min(self.max_delay, self.base_delay * 2 ** (attempt - 1))
                await asyncio.sleep(delay * (0.5 + random.random()))  # noqa: S311 - jitter, not crypto

        raise TransientError(f"exhausted {self.attempts} attempts: {last}")


def extract_text(raw: dict[str, Any]) -> str:
    choices = raw.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    return (message.get("content") or "").strip()
