from __future__ import annotations

import pytest

from framework.core import config as config_mod
from framework.core.errors import ConfigError
from framework.core.registry import get
from framework.core.trial import Trial


def _trial(**over):
    base = dict(
        experiment_id="e",
        subject_id="s",
        prompt_id="p",
        dimensions={"language": "he", "encoding": "plain"},
        run=1,
        params={"temperature": 1.0, "max_tokens": 400},
        messages=[{"role": "user", "content": "hello"}],
    )
    base.update(over)
    return Trial.create(**base)


def test_call_id_is_stable_across_dict_ordering():
    a = _trial(dimensions={"language": "he", "encoding": "plain"})
    b = _trial(dimensions={"encoding": "plain", "language": "he"})
    assert a.call_id == b.call_id

    a2 = _trial(params={"temperature": 1.0, "max_tokens": 400})
    b2 = _trial(params={"max_tokens": 400, "temperature": 1.0})
    assert a2.call_id == b2.call_id


def test_editing_a_prompt_invalidates_the_call_id():
    """Otherwise a resumed run would happily reuse answers to a question that no longer exists."""
    before = _trial(messages=[{"role": "user", "content": "hello"}])
    after = _trial(messages=[{"role": "user", "content": "hello!"}])
    assert before.call_id != after.call_id


def test_any_identity_field_changes_the_call_id():
    base = _trial()
    for field, value in [
        ("subject_id", "other"),
        ("prompt_id", "q2"),
        ("run", 2),
        ("dimensions", {"language": "en", "encoding": "plain"}),
        ("arm", "control"),
        ("tier", 3),
    ]:
        assert _trial(**{field: value}).call_id != base.call_id, field


def test_unknown_extractor_is_rejected_by_name():
    with pytest.raises(ConfigError, match="unknown extractor"):
        get("extractor", "not_a_real_extractor")


def test_missing_prompt_file_fails_at_load_time(tiny_experiment):
    from framework.runners.grid import build_trials

    (tiny_experiment / "prompts" / "he" / "q1.txt").unlink()
    cfg = config_mod.load(tiny_experiment)
    with pytest.raises(ConfigError, match="prompt file not found"):
        build_trials(cfg)


def test_template_referencing_an_undeclared_dimension_fails(tmp_path):
    from framework.core.prompts import render
    from framework.core.config import PromptSpec

    cfg = config_mod.ExperimentConfig(
        meta={"id": "x", "name": "x"},
        subjects=[{"id": "a"}],
        prompts=[{"id": "p", "text": "hi {nope}"}],
        budget={"cap_usd": 1},
        root=tmp_path,
    )
    with pytest.raises(ConfigError, match="not a declared dimension"):
        render(cfg, PromptSpec(id="p", text="hi {nope}"), {"language": "en"})


def test_duplicate_subject_ids_rejected(tmp_path):
    with pytest.raises(Exception, match="duplicate subject ids"):
        config_mod.ExperimentConfig(
            meta={"id": "x", "name": "x"},
            subjects=[{"id": "a"}, {"id": "a"}],
            prompts=[{"id": "p", "text": "hi"}],
            budget={"cap_usd": 1},
            root=tmp_path,
        )
