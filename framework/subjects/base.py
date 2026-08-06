"""The system under test.

A Subject is whatever answers a Trial: a hosted model today, and — without the runner changing —
a local endpoint, a bare HTTP service, or a multi-step agent later. Only the OpenRouter
implementation exists. The interface is here so adding those is not painful; none of them are
built, because none of them have a caller yet.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..core.result import Result
from ..core.trial import Trial


@runtime_checkable
class Subject(Protocol):
    id: str

    async def run(self, trial: Trial) -> Result: ...
