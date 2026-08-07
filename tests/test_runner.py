"""End-to-end runner exercise with a fake subject: the whole loop, no network, no spend."""

from __future__ import annotations

import pytest

from framework.core.config import ExperimentConfig
from framework.core.result import Provenance, Result, Usage
from framework.core.trial import Trial
from framework.cost.governor import CostGovernor
from framework.runners.grid import GridRunner, build_trials, shuffle
from framework.storage.sqlite import Store


class FakeSubject:
    """Satisfies the Subject protocol. Adding a real Ollama or agent subject means writing one of
    these against a live backend — the runner does not change."""

    def __init__(self, subject_id: str, *, cost: float = 0.01, fail: bool = False) -> None:
        self.id = subject_id
        self.cost = cost
        self.fail = fail
        self.calls: list[Trial] = []

    async def run(self, trial: Trial) -> Result:
        self.calls.append(trial)
        return Result(
            trial=trial,
            text="" if self.fail else "1. alpha\n2. beta",
            request={"model": self.id},
            raw={},
            usage=Usage(prompt_tokens=4, completion_tokens=6, total_tokens=10, cost=self.cost),
            provenance=Provenance(provider="fake", status=200, latency_ms=3),
            error="PermanentError: boom" if self.fail else None,
        )


def _subjects(cfg: ExperimentConfig, **kw) -> dict[str, FakeSubject]:
    return {s.id: FakeSubject(s.id, **kw) for s in cfg.subjects}


def test_grid_size_is_the_product_of_declared_factors(tiny_cfg):
    # 2 subjects x 2 languages x 1 prompt x 2 runs
    assert len(build_trials(tiny_cfg)) == 8
    assert len({t.call_id for t in build_trials(tiny_cfg)}) == 8


def test_prompts_are_rendered_per_dimension(tiny_cfg):
    by_lang = {t.dimensions["language"]: t.messages[-1]["content"] for t in build_trials(tiny_cfg)}
    assert by_lang["en"] == "List three things."
    assert by_lang["he"] == "מנה שלושה דברים."


def test_shuffle_is_reproducible_but_not_grid_ordered(tiny_cfg):
    trials = build_trials(tiny_cfg)
    a = [t.call_id for t in shuffle(trials, seed=7)]
    b = [t.call_id for t in shuffle(trials, seed=7)]
    c = [t.call_id for t in shuffle(trials, seed=8)]
    assert a == b
    assert a != c


async def test_full_run_then_resume_does_nothing(tiny_cfg, tmp_path):
    store = Store(tmp_path / "t.sqlite")
    subjects = _subjects(tiny_cfg)
    gov = CostGovernor(cap_usd=1.0)

    progress = await GridRunner(tiny_cfg, store, gov, subjects).run()
    assert (progress.done, progress.ok, progress.failed) == (8, 8, 0)
    assert gov.spent == pytest.approx(0.08)

    # Second pass: everything is already terminal, so nothing is dispatched.
    fresh = _subjects(tiny_cfg)
    again = await GridRunner(tiny_cfg, store, CostGovernor(cap_usd=1.0), fresh).run()
    assert again.total == 0
    assert all(not s.calls for s in fresh.values())
    store.close()


async def test_failures_are_recorded_and_retryable(tiny_cfg, tmp_path):
    store = Store(tmp_path / "t.sqlite")
    progress = await GridRunner(
        tiny_cfg, store, CostGovernor(cap_usd=1.0), _subjects(tiny_cfg, fail=True)
    ).run()
    assert progress.failed == 8
    assert len(store.failures("tiny")) == 8

    store.clear_failed("tiny")
    retried = _subjects(tiny_cfg)
    after = await GridRunner(tiny_cfg, store, CostGovernor(cap_usd=1.0), retried).run()
    assert after.ok == 8
    store.close()


async def test_governor_stops_the_run_partway(tiny_cfg, tmp_path):
    """The cap is a hard ceiling, not advice: the run stops rather than finishing over budget."""
    store = Store(tmp_path / "t.sqlite")
    gov = CostGovernor(cap_usd=0.05, abort_at=0.9)  # threshold 0.045 -> ~4 calls at $0.01

    progress = await GridRunner(tiny_cfg, store, gov, _subjects(tiny_cfg)).run()

    assert progress.stopped_reason is not None
    assert 0 < progress.done < 8
    assert gov.spent <= gov.cap_usd
    store.close()


async def test_resume_respects_money_already_spent(tiny_cfg, tmp_path):
    """A resumed run that forgot prior spend would blow straight through the cap."""
    db = tmp_path / "t.sqlite"
    store = Store(db)
    await GridRunner(tiny_cfg, store, CostGovernor(cap_usd=0.05), _subjects(tiny_cfg)).run()
    spent = store.spent("tiny")
    store.close()

    with Store(db, readonly=True) as ro:
        assert ro.spent("tiny") == pytest.approx(spent)
    assert spent > 0


async def test_a_malformed_json_body_retries_instead_of_killing_the_run(monkeypatch):
    """The bug that ended a 25-minute run at 8,597 calls. A 200 whose body is not JSON escaped the
    retry loop entirely and propagated out through asyncio.gather, taking the process with it —
    the one failure mode the backoff did not cover."""
    import httpx
    from framework.core.errors import TransientError
    from framework.providers.openrouter import OpenRouterProvider

    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    provider = OpenRouterProvider(attempts=2, base_delay=0.0, max_delay=0.0)

    calls = {"n": 0}

    async def flaky(_url, **_kw):
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(200, text="<html>gateway hiccup</html>")
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    monkeypatch.setattr(provider.client, "post", flaky)
    result = await provider.chat({"model": "x", "messages": []})
    assert calls["n"] == 2, "must have retried the malformed body"
    assert result.raw["choices"][0]["message"]["content"] == "ok"

    # Exhausting the retries surfaces a TransientError rather than a raw JSONDecodeError.
    always_bad = OpenRouterProvider(attempts=2, base_delay=0.0, max_delay=0.0)

    async def broken(_url, **_kw):
        return httpx.Response(200, text="not json")

    monkeypatch.setattr(always_bad.client, "post", broken)
    with pytest.raises(TransientError, match="malformed JSON"):
        await always_bad.chat({"model": "x", "messages": []})
