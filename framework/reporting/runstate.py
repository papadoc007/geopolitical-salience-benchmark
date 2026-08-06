"""Atomic run-state snapshot.

The control panel can read SQLite directly, but a small JSON file also lets the panel run on a
different machine and later feeds a replay view in the public dashboard for free. Written with a
temp file plus `os.replace`, so a reader never sees a truncated document even if the writer is
killed mid-write.
"""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..core.config import ExperimentConfig
from ..cost.governor import CostGovernor
from ..runners.grid import Progress
from ..storage.sqlite import Store


def snapshot(
    cfg: ExperimentConfig,
    store: Store,
    governor: CostGovernor,
    progress: Progress,
    started_at: float,
) -> dict[str, Any]:
    elapsed = max(1e-6, time.monotonic() - started_at)
    rate = progress.done / elapsed  # calls per second
    remaining = max(0, progress.total - progress.done)
    totals = store.totals(cfg.meta.id)

    return {
        "experiment_id": cfg.meta.id,
        "name": cfg.meta.name,
        "updated_at": datetime.now(UTC).isoformat(),
        "elapsed_s": round(elapsed, 1),
        "total": progress.total,
        "done": progress.done,
        "ok": progress.ok,
        "failed": progress.failed,
        "inflight": progress.inflight,
        "calls_per_min": round(rate * 60, 1),
        "eta_s": round(remaining / rate) if rate > 0 and remaining else None,
        "truncated": totals.get("truncated") or 0,
        "reasoning_tokens": totals.get("reasoning_tokens") or 0,
        "cap_usd": governor.cap_usd,
        "spent_usd": round(governor.spent, 4),
        "abort_at_usd": round(governor.abort_threshold, 4),
        "tiers": {str(k): v for k, v in sorted(progress.tier_status.items())},
        "current_tier": progress.current_tier,
        "skipped_tiers": governor.skipped_tiers,
        "stopped_reason": progress.stopped_reason,
        "dimension_keys": sorted(cfg.dimensions),
        "dimensions": {
            key: dict(store.per_dimension(cfg.meta.id, key)) for key in sorted(cfg.dimensions)
        },
        "subjects": store.per_subject(cfg.meta.id),
        "recent": store.recent(cfg.meta.id, 15),
        "provider_mismatches": store.provider_mismatches(cfg.meta.id),
    }


def write(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def read(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
