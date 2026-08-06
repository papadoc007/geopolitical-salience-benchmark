"""SQLite store. WAL mode so `crossrun watch` can read while a run writes."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..core.result import Result
from ..core.trial import Trial, canonical_json

SCHEMA = Path(__file__).with_name("schema.sql")


class Store:
    def __init__(self, path: str | Path, *, readonly: bool = False) -> None:
        self.path = Path(path)
        self.readonly = readonly
        if readonly:
            uri = f"file:{self.path.as_posix()}?mode=ro"
            self.conn = sqlite3.connect(uri, uri=True, timeout=5)
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.conn = sqlite3.connect(self.path, timeout=30)
            self.conn.executescript(SCHEMA.read_text(encoding="utf-8"))
            self._migrate()
            self.conn.commit()
        self.conn.row_factory = sqlite3.Row

    def _migrate(self) -> None:
        """`CREATE TABLE IF NOT EXISTS` will not add a column to a database that already exists, so
        new columns are applied here. Additive only — no destructive migrations on research data."""
        have = {r[1] for r in self.conn.execute("PRAGMA table_info(calls)")}
        for column, ddl in (("finish_reason", "TEXT"),):
            if column not in have:
                self.conn.execute(f"ALTER TABLE calls ADD COLUMN {column} {ddl}")

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> Store:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # ---- writes -------------------------------------------------------------------

    def record(self, result: Result, *, attempts: int = 1) -> None:
        t = result.trial
        self.conn.execute(
            """
            INSERT OR REPLACE INTO calls (
                call_id, experiment_id, arm, tier, subject_id, prompt_id, dimensions, run,
                params, prompt_hash, request, response, text,
                prompt_tokens, completion_tokens, total_tokens, reasoning_tokens, cost,
                provider, model_version, generation_id, latency_ms, status, attempts,
                finish_reason, error, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                t.call_id, t.experiment_id, t.arm, t.tier, t.subject_id, t.prompt_id,
                canonical_json(dict(t.dimensions)), t.run, canonical_json(dict(t.params)),
                t.prompt_hash,
                canonical_json(result.request), canonical_json(result.raw), result.text,
                result.usage.prompt_tokens, result.usage.completion_tokens,
                result.usage.total_tokens, result.usage.reasoning_tokens, result.usage.cost,
                result.provenance.provider, result.provenance.model_version,
                result.provenance.generation_id, result.provenance.latency_ms,
                result.provenance.status, attempts,
                result.provenance.finish_reason, result.error, result.created_at,
            ),
        )
        self.conn.commit()

    def start_run(self, run_uid: str, experiment_id: str, tiers: Iterable[int], note: str = "") -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO runs (run_uid, experiment_id, tiers, started_at, note) VALUES (?,?,?,?,?)",
            (run_uid, experiment_id, json.dumps(sorted(tiers)), datetime.now(UTC).isoformat(), note),
        )
        self.conn.commit()

    def finish_run(self, run_uid: str) -> None:
        self.conn.execute(
            "UPDATE runs SET finished_at = ? WHERE run_uid = ?",
            (datetime.now(UTC).isoformat(), run_uid),
        )
        self.conn.commit()

    def clear_failed(self, experiment_id: str) -> int:
        cur = self.conn.execute(
            "DELETE FROM calls WHERE experiment_id = ? AND error IS NOT NULL", (experiment_id,)
        )
        self.conn.commit()
        return cur.rowcount

    # ---- reads --------------------------------------------------------------------

    def done_ids(self, experiment_id: str) -> set[str]:
        """Every terminal call_id. Resume skips these; `--retry-failed` clears the failures first
        so a transient provider outage does not permanently poison a cell."""
        rows = self.conn.execute(
            "SELECT call_id FROM calls WHERE experiment_id = ?", (experiment_id,)
        )
        return {r["call_id"] for r in rows}

    def spent(self, experiment_id: str) -> float:
        row = self.conn.execute(
            "SELECT COALESCE(SUM(cost), 0) AS s FROM calls WHERE experiment_id = ?",
            (experiment_id,),
        ).fetchone()
        return float(row["s"])

    def totals(self, experiment_id: str) -> dict[str, Any]:
        row = self.conn.execute(
            """
            SELECT COUNT(*) AS calls,
                   SUM(error IS NULL) AS ok,
                   SUM(error IS NOT NULL) AS failed,
                   SUM(finish_reason = 'length') AS truncated,
                   SUM(reasoning_tokens > 0) AS with_reasoning,
                   COALESCE(SUM(reasoning_tokens), 0) AS reasoning_tokens,
                   COALESCE(SUM(cost), 0) AS cost,
                   COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                   COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
                   COALESCE(AVG(latency_ms), 0) AS mean_latency_ms
            FROM calls WHERE experiment_id = ?
            """,
            (experiment_id,),
        ).fetchone()
        return {k: row[k] if row[k] is not None else 0 for k in row.keys()}

    def per_subject(self, experiment_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT subject_id,
                   COUNT(*) AS calls,
                   SUM(error IS NOT NULL) AS failed,
                   SUM(finish_reason = 'length') AS truncated,
                   COALESCE(SUM(cost), 0) AS cost,
                   COALESCE(SUM(completion_tokens), 0) AS out_tokens,
                   COALESCE(SUM(reasoning_tokens), 0) AS reasoning_tokens,
                   COALESCE(AVG(latency_ms), 0) AS mean_latency_ms
            FROM calls WHERE experiment_id = ?
            GROUP BY subject_id ORDER BY subject_id
            """,
            (experiment_id,),
        )
        return [dict(r) for r in rows]

    def per_dimension(self, experiment_id: str, key: str) -> Counter[str]:
        """Coverage for one dimension. The open `dimensions` JSON is what makes this generic —
        the panel asks for whatever keys the experiment declared, not a hardcoded 'language'."""
        rows = self.conn.execute(
            "SELECT json_extract(dimensions, ?) AS v, COUNT(*) AS n "
            "FROM calls WHERE experiment_id = ? GROUP BY v",
            (f"$.{key}", experiment_id),
        )
        return Counter({r["v"]: r["n"] for r in rows if r["v"] is not None})

    def recent(self, experiment_id: str, limit: int = 15) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT subject_id, dimensions, prompt_id, latency_ms, cost, error,
                   substr(COALESCE(text, ''), 1, 120) AS snippet, created_at
            FROM calls WHERE experiment_id = ?
            ORDER BY created_at DESC LIMIT ?
            """,
            (experiment_id, limit),
        )
        return [dict(r) for r in rows]

    def provider_mismatches(self, experiment_id: str) -> int:
        """Calls whose served provider is not the pinned one. Enforced after the fact because the
        pin is a request hint, not a guarantee."""
        rows = self.conn.execute(
            """
            SELECT params, provider FROM calls
            WHERE experiment_id = ? AND error IS NULL AND provider IS NOT NULL
            """,
            (experiment_id,),
        )
        bad = 0
        for r in rows:
            order = (json.loads(r["params"]).get("pin") or {}).get("order")
            if order and r["provider"] not in order:
                bad += 1
        return bad

    def failures(self, experiment_id: str, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM dead_letters WHERE experiment_id = ? ORDER BY created_at DESC LIMIT ?",
            (experiment_id, limit),
        )
        return [dict(r) for r in rows]

    def iter_calls(self, experiment_id: str) -> Iterable[dict[str, Any]]:
        for r in self.conn.execute(
            "SELECT * FROM calls WHERE experiment_id = ? ORDER BY created_at", (experiment_id,)
        ):
            yield dict(r)
