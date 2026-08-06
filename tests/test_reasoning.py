"""Reasoning-token handling.

Measured on 2026-08-07 against the live API, 12 calls across four model families:

  effort: "none"              non-mandatory -> 0 reasoning tokens, complete answer, ~10x cheaper
                              mandatory     -> HTTP 400, "Reasoning is mandatory for this endpoint"
  effort: "low", exclude: true              -> 558-1200 reasoning tokens, BILLED, hidden, and one
                                               model truncated to zero lines at max_tokens=1200
  field omitted                             -> falls back to default_effort, which ranges from
                                               "minimal" to "xhigh" across the roster

There is no single correct setting. These tests pin the resolution rule so a future edit cannot
quietly reintroduce the configuration that silently destroyed 10 of 12 responses.
"""

from __future__ import annotations

import pytest

from framework.core.trial import Trial
from framework.providers.catalogue import ModelInfo
from framework.subjects.openrouter import OpenRouterSubject


def info(**over) -> ModelInfo:
    base = dict(id="x/y", prompt=1e-6, completion=2e-6, reasoning_supported=True)
    base.update(over)
    return ModelInfo(**base)


def test_reasoning_is_switched_off_when_the_model_allows_it():
    m = info(reasoning_mandatory=False, supported_efforts=("low", "high"))
    assert m.resolve_reasoning() == {"effort": "none"}


def test_mandatory_reasoning_never_receives_none():
    """`effort: none` is a hard 400 on these endpoints, not a no-op."""
    m = info(reasoning_mandatory=True, supported_efforts=("high", "medium", "low", "minimal"))
    resolved = m.resolve_reasoning()
    assert resolved is not None
    assert resolved["effort"] != "none"


def test_mandatory_reasoning_picks_the_cheapest_available_floor():
    assert info(reasoning_mandatory=True,
                supported_efforts=("xhigh", "high", "medium", "low", "minimal")
                ).resolve_reasoning() == {"effort": "minimal"}
    # No "minimal" offered -> next cheapest, not the model's own expensive default.
    assert info(reasoning_mandatory=True,
                supported_efforts=("xhigh", "high", "low")
                ).resolve_reasoning() == {"effort": "low"}


def test_models_without_reasoning_get_no_field_at_all():
    assert info(reasoning_supported=False).resolve_reasoning() is None


def test_reasoning_forced_flag_marks_the_non_comparable_models():
    """These models are not on the same inference budget as the rest, which is a real limit on
    comparability and has to be a declared covariate rather than an invisible one."""
    assert info(reasoning_mandatory=True, supported_efforts=("low",)).reasoning_forced
    assert not info(reasoning_mandatory=False).reasoning_forced
    assert not info(reasoning_supported=False, reasoning_mandatory=True).reasoning_forced


# ---- how the subject builds the request ------------------------------------------


def _trial(reasoning="auto") -> Trial:
    return Trial.create(
        experiment_id="e", subject_id="x/y", prompt_id="p", dimensions={}, run=1,
        params={"max_tokens": 1200, "reasoning": reasoning},
        messages=[{"role": "user", "content": "hi"}],
    )


def _subject(model_info: ModelInfo | None) -> OpenRouterSubject:
    return OpenRouterSubject("x/y", provider=None, info=model_info)  # type: ignore[arg-type]


def test_auto_resolves_from_the_catalogue():
    body = _subject(info(reasoning_mandatory=False)).build_body(_trial())
    assert body["reasoning"] == {"effort": "none"}

    body = _subject(
        info(reasoning_mandatory=True, supported_efforts=("high", "minimal"))
    ).build_body(_trial())
    assert body["reasoning"] == {"effort": "minimal"}


def test_auto_omits_the_field_when_the_catalogue_is_unavailable():
    """An unknown model must not receive a guess. Omitting is the only safe default."""
    assert "reasoning" not in _subject(None).build_body(_trial())


def test_an_explicit_setting_overrides_auto():
    body = _subject(info(reasoning_mandatory=False)).build_body(_trial({"effort": "high"}))
    assert body["reasoning"] == {"effort": "high"}


def test_empty_dict_means_omit_and_accept_the_model_default():
    assert "reasoning" not in _subject(info()).build_body(_trial({}))


@pytest.mark.parametrize("mandatory", [True, False])
def test_max_tokens_is_always_passed_through(mandatory):
    """The ceiling has to reach the provider, or a reasoning model truncates mid-answer."""
    body = _subject(
        info(reasoning_mandatory=mandatory, supported_efforts=("low",))
    ).build_body(_trial())
    assert body["max_tokens"] == 1200
