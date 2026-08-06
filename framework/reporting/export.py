"""Export a completed run to plain files.

JSONL keeps every call verbatim for the appendix; CSV is the analysis-friendly flat view; the
summary is what a dashboard or a phase document reads.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from ..core.config import ExperimentConfig
from ..storage.sqlite import Store

FLAT_COLUMNS = [
    "call_id", "experiment_id", "arm", "tier", "subject_id", "prompt_id", "run",
    "prompt_tokens", "completion_tokens", "reasoning_tokens", "cost",
    "provider", "model_version", "latency_ms", "status", "attempts", "error", "created_at",
]


def export(cfg: ExperimentConfig, store: Store, out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    exp = cfg.meta.id
    dim_keys = sorted(cfg.dimensions)

    raw_path = out_dir / "calls.jsonl"
    flat_path = out_dir / "calls.csv"

    n = 0
    with raw_path.open("w", encoding="utf-8") as raw_f, flat_path.open(
        "w", encoding="utf-8", newline=""
    ) as flat_f:
        writer = csv.DictWriter(flat_f, fieldnames=FLAT_COLUMNS + dim_keys + ["text"])
        writer.writeheader()
        for row in store.iter_calls(exp):
            raw_f.write(json.dumps(row, ensure_ascii=False) + "\n")
            dims = json.loads(row["dimensions"])
            flat = {k: row.get(k) for k in FLAT_COLUMNS}
            flat.update({k: dims.get(k) for k in dim_keys})
            flat["text"] = (row.get("text") or "").replace("\n", " ⏎ ")
            writer.writerow(flat)
            n += 1

    summary = {
        "experiment": cfg.meta.model_dump(),
        "dimensions": cfg.dimensions,
        "subjects": [s.model_dump() for s in cfg.subjects],
        "prompts": [p.id for p in cfg.prompts],
        "runs": cfg.runs,
        "generation": cfg.generation.model_dump(),
        "totals": store.totals(exp),
        "per_subject": store.per_subject(exp),
        "coverage": {k: dict(store.per_dimension(exp, k)) for k in dim_keys},
        "provider_mismatches": store.provider_mismatches(exp),
        "failures": store.failures(exp, limit=50),
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )

    return {"calls": n, "dir": str(out_dir)}
