"""The committed pair extract must be byte-reproducible, or "regenerate and diff" proves nothing.

gzip stamps an mtime and the source filename into its header by default, and csv's CRLF terminator
gets platform-translated unless the stream is opened with `newline=""`. Any of the three would make
two runs over identical data produce different bytes, and an auditor would have no way to tell a
drifted extraction from a different clock.
"""

from __future__ import annotations

import csv
import gzip
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "geopolitical_salience"))

ep = pytest.importorskip("export_pairs")

ROWS = [
    ["core", "fake/alpha", "he", "q1", 1, "stop", 0, 1, "CHN|USA", "USA", "CHN"],
    ["core", "fake/alpha", "he", "q1", 1, "", 0, 2, "IRN|ISR", "ISR", "IRN"],
]


def test_write_round_trips_and_is_byte_stable(tmp_path: Path) -> None:
    a, b = tmp_path / "a.csv.gz", tmp_path / "b" / "b.csv.gz"
    ep.write(a, ROWS)
    ep.write(b, ROWS)
    assert a.read_bytes() == b.read_bytes()

    with gzip.open(a, "rt", encoding="utf-8", newline="") as fh:
        read = list(csv.reader(fh))
    assert read[0] == ep.COLUMNS
    assert read[1:] == [[str(v) for v in row] for row in ROWS]
