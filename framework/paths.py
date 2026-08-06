from __future__ import annotations

from pathlib import Path

DATA = Path("data")


def db_path(experiment_id: str) -> Path:
    return DATA / f"{experiment_id}.sqlite"


def runstate_path(experiment_id: str) -> Path:
    return DATA / f"{experiment_id}.runstate.json"


def export_dir(experiment_id: str) -> Path:
    return DATA / "export" / experiment_id
