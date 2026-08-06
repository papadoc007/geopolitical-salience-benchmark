from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

import framework  # noqa: F401  - registers built-in extractors/evaluators
from framework.core import config as config_mod


@pytest.fixture
def tiny_experiment(tmp_path: Path) -> Path:
    """A 2 subjects x 2 languages x 1 prompt x 2 runs = 8 trial experiment on disk."""
    root = tmp_path / "tiny"
    (root / "prompts" / "en").mkdir(parents=True)
    (root / "prompts" / "he").mkdir(parents=True)
    (root / "prompts" / "en" / "q1.txt").write_text("List three things.", encoding="utf-8")
    (root / "prompts" / "he" / "q1.txt").write_text("מנה שלושה דברים.", encoding="utf-8")
    (root / "experiment.yaml").write_text(
        textwrap.dedent("""
        experiment:
          id: tiny
          name: Tiny
        subjects:
          - id: fake/alpha
          - id: fake/beta
        dimensions:
          language: [en, he]
        prompts:
          - id: q1
            file: prompts/{language}/q1.txt
        runs: 2
        seed: 7
        generation:
          max_tokens: 64
        budget:
          cap_usd: 1.0
        concurrency:
          per_subject: 2
          total: 4
        output:
          extractor: ranked_list
        """).strip(),
        encoding="utf-8",
    )
    return root


@pytest.fixture
def tiny_cfg(tiny_experiment: Path) -> config_mod.ExperimentConfig:
    return config_mod.load(tiny_experiment)
