"""The reuse guide points at experiments/hello_models. These tests are what stop the guide from
drifting away from working code without something going red."""

from __future__ import annotations

from pathlib import Path

import pytest

from framework.core import config as config_mod
from framework.core.registry import get, load_plugins
from framework.runners.grid import build_trials

HELLO = Path(__file__).resolve().parents[1] / "experiments" / "hello_models"


@pytest.fixture(scope="module")
def cfg():
    c = config_mod.load(HELLO)
    load_plugins(c.root, c.plugins)
    return c


def test_the_template_experiment_loads_and_builds(cfg):
    trials = build_trials(cfg)
    # 3 subjects x 1 language x 2 prompts x 2 runs
    assert len(trials) == 12
    assert len({t.call_id for t in trials}) == 12


def test_it_stays_cheap_enough_to_run_casually(cfg):
    assert cfg.budget.cap_usd <= 1.0
    assert cfg.generation.max_tokens <= 256


def test_reasoning_is_off_by_default(cfg):
    """Reasoning tokens are billed at the output rate with no ceiling — the template must not
    quietly teach people to leave them on."""
    assert cfg.generation.reasoning.get("exclude") is True


def test_declared_plugins_all_resolve(cfg):
    for kind, name in (("extractor", cfg.output.extractor), ("evaluator", cfg.output.evaluator)):
        if name:
            assert callable(get(kind, name))


def test_every_prompt_file_referenced_actually_exists(cfg):
    for prompt in cfg.prompts:
        for lang in cfg.dimensions["language"]:
            assert (cfg.root / prompt.file.format(language=lang)).exists()
