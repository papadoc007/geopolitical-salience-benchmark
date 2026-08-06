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


def test_max_tokens_is_generous(cfg):
    """max_tokens is a ceiling, not a charge. At 200 this experiment returned empty strings from
    four of twelve calls because models reasoned past the limit before writing a line."""
    assert cfg.generation.max_tokens >= 1000


def test_reasoning_is_resolved_per_model(cfg):
    """"auto" asks the catalogue what each model needs. A single hardcoded setting cannot be right
    for every model: `effort: none` is a hard error on mandatory-reasoning endpoints."""
    assert cfg.generation.reasoning == "auto"


def test_the_template_never_teaches_exclude(cfg):
    """`exclude: true` hides reasoning without stopping it — full cost, truncated answers. The
    template must not propagate it into everyone's copies."""
    reasoning = cfg.generation.reasoning
    assert not (isinstance(reasoning, dict) and reasoning.get("exclude"))


def test_declared_plugins_all_resolve(cfg):
    for kind, name in (("extractor", cfg.output.extractor), ("evaluator", cfg.output.evaluator)):
        if name:
            assert callable(get(kind, name))


def test_every_prompt_file_referenced_actually_exists(cfg):
    for prompt in cfg.prompts:
        for lang in cfg.dimensions["language"]:
            assert (cfg.root / prompt.file.format(language=lang)).exists()
