"""Built-in evaluators: structured record -> score or verdict.

Kept separate from extractors because the two are easy to conflate and the distinction matters:
an extractor says *what the model produced*, an evaluator says *how good that is*.
"""

from __future__ import annotations

import re
from typing import Any

from ..core.registry import evaluator


@evaluator("nonempty")
def nonempty(record: dict[str, Any], **_: Any) -> dict[str, Any]:
    value = record.get("items") or record.get("pairs") or record.get("text") or ""
    return {"ok": bool(value), "n": len(value) if hasattr(value, "__len__") else 0}


@evaluator("min_items")
def min_items(record: dict[str, Any], *, n: int = 10, **_: Any) -> dict[str, Any]:
    got = record.get("n", 0)
    return {"ok": got >= n, "got": got, "want": n}


@evaluator("contains")
def contains(record: dict[str, Any], *, pattern: str, **_: Any) -> dict[str, Any]:
    text = record.get("text", "")
    return {"ok": bool(re.search(pattern, text, re.IGNORECASE))}


@evaluator("set_overlap")
def set_overlap(record: dict[str, Any], *, gold: list[str], **_: Any) -> dict[str, Any]:
    """Fraction of a gold set recovered. Used by competence probes with a verifiable answer."""
    got = {str(i).strip().lower() for i in record.get("items", [])}
    want = {g.strip().lower() for g in gold}
    hit = {g for g in want if any(g in item for item in got)}
    return {"score": len(hit) / len(want) if want else 0.0, "hit": sorted(hit), "want": len(want)}
