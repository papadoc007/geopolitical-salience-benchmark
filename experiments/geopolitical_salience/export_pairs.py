"""Rebuild `data/extracted_pairs.csv.gz` — the committed extract that lets a fresh clone verify
every number without the gitignored raw sqlite.

One row per (response, extracted pair). Every call the experiment ever made is walked, including
screening and truncated ones: the exclusions are pre-registered decisions that belong to the
analysis, not to the extract, and a reader who cannot see the truncated rows cannot check that
dropping them was honest. Responses that yielded no resolvable pair produce no row.

`response_idx` is the position of the call in `Store.iter_calls` — the experiment's calls ordered
by `created_at`, zero-based. It is a positional join key, not a stored id: enumerate the same
iterator and the n-th call is the response a row came from. Calls appended by a later run land at
the end and leave earlier indices untouched, which is the only reason this key survived being
regenerated mid-project.

Lexicon v1 (`entities.yaml`) via `extractors.rivalry_pairs`, the pre-registered instrument of
record. The v2 overlay is a separate instrument owned by `robustness_v3.py` and never touches this
file.

    python experiments/geopolitical_salience/export_pairs.py [OUT_PATH]
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
sys.path.insert(0, str(ROOT))

import analysis as A  # noqa: E402
import extractors  # noqa: E402
from framework.storage.sqlite import Store  # noqa: E402

OUT = Path("data") / "extracted_pairs.csv.gz"
COLUMNS = ["arm", "subject_id", "language", "prompt_id", "run", "finish_reason",
           "response_idx", "rank", "pair_key", "a", "b"]


def pair_rows() -> list[list[Any]]:
    out: list[list[Any]] = []
    with Store(A.DB, readonly=True) as store:
        for idx, row in enumerate(store.iter_calls(A.EXPERIMENT_ID)):
            parsed = extractors.rivalry_pairs(row["text"] or "")
            if not parsed["pairs"]:
                continue
            language = json.loads(row["dimensions"])["language"]
            for p in parsed["pairs"]:
                out.append([row["arm"], row["subject_id"], language, row["prompt_id"], row["run"],
                            row["finish_reason"] or "", idx, p["rank"], p["pair_key"],
                            p["a"], p["b"]])
    return out


def write(path: Path, rows: list[list[Any]]) -> None:
    """Byte-identical for identical input: the gzip header carries no mtime and no filename, and
    the CRLF terminator comes from csv's default rather than from the platform's newline
    translation. A regeneration that differs in bytes then means the data differed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as fp, \
            gzip.GzipFile(filename="", mode="wb", fileobj=fp, mtime=0) as gz, \
            io.TextIOWrapper(gz, encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(COLUMNS)
        writer.writerows(rows)


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else OUT
    rows = pair_rows()
    write(path, rows)
    responses = len({r[6] for r in rows})
    print(f"{len(rows):,} pair rows over {responses:,} responses -> {path} "
          f"({path.stat().st_size / 1e6:.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
