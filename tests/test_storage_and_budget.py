from __future__ import annotations

import json

import pytest

from framework.core.errors import BudgetExceeded
from framework.core.result import Provenance, Result, Usage
from framework.core.trial import Trial
from framework.cost.governor import CostGovernor
from framework.reporting import runstate
from framework.storage.sqlite import Store


def _trial(lang="en", run=1, subject="fake/alpha"):
    return Trial.create(
        experiment_id="tiny",
        subject_id=subject,
        prompt_id="q1",
        dimensions={"language": lang},
        run=run,
        params={"max_tokens": 64},
        messages=[{"role": "user", "content": "hi"}],
    )


def _result(trial, *, cost=0.01, error=None):
    return Result(
        trial=trial,
        text="" if error else "1. a\n2. b",
        request={"model": trial.subject_id},
        raw={},
        usage=Usage(prompt_tokens=5, completion_tokens=7, total_tokens=12, cost=cost),
        provenance=Provenance(provider="fake", status=200, latency_ms=12),
        error=error,
    )


def test_resume_skips_completed_calls(tmp_path):
    with Store(tmp_path / "t.sqlite") as store:
        t = _trial()
        assert store.done_ids("tiny") == set()
        store.record(_result(t))
        assert store.done_ids("tiny") == {t.call_id}
        # Re-recording the same trial must not double-count spend.
        store.record(_result(t))
        assert store.spent("tiny") == pytest.approx(0.01)


def test_failed_calls_are_terminal_until_explicitly_retried(tmp_path):
    with Store(tmp_path / "t.sqlite") as store:
        t = _trial()
        store.record(_result(t, error="TransientError: exhausted"))
        assert t.call_id in store.done_ids("tiny")
        assert len(store.failures("tiny")) == 1

        assert store.clear_failed("tiny") == 1
        assert store.done_ids("tiny") == set()


def test_per_dimension_coverage_is_generic(tmp_path):
    """The panel asks for whatever dimension keys the experiment declared; nothing is hardcoded."""
    with Store(tmp_path / "t.sqlite") as store:
        for lang in ("en", "en", "he"):
            store.record(_result(_trial(lang=lang, run=hash(lang) % 5 + len(lang))))
        # distinct runs so call_ids differ
        store.record(_result(_trial(lang="he", run=99)))
        counts = store.per_dimension("tiny", "language")
        assert counts["en"] >= 1 and counts["he"] >= 1
        assert store.per_dimension("tiny", "not_a_dimension") == {}


def test_truncated_calls_are_counted_separately_from_failures(tmp_path):
    """A truncated answer arrives as HTTP 200 with plausible-looking text. It is not a failure and
    it is not valid data, so it needs its own counter or it disappears into the success column."""
    with Store(tmp_path / "t.sqlite") as store:
        good = _result(_trial(run=1))
        good.provenance.finish_reason = "stop"
        store.record(good)

        cut = _result(_trial(run=2))
        cut.provenance.finish_reason = "length"
        store.record(cut)

        totals = store.totals("tiny")
        assert totals["calls"] == 2
        assert totals["failed"] == 0      # neither is an error
        assert totals["truncated"] == 1   # but one is unusable
        assert cut.truncated and not good.truncated

        per_subject = store.per_subject("tiny")[0]
        assert per_subject["truncated"] == 1


def test_provider_mismatch_is_detected(tmp_path):
    with Store(tmp_path / "t.sqlite") as store:
        pinned = Trial.create(
            experiment_id="tiny", subject_id="fake/alpha", prompt_id="q1",
            dimensions={"language": "en"}, run=1,
            params={"pin": {"order": ["expected-provider"], "allow_fallbacks": False}},
            messages=[{"role": "user", "content": "hi"}],
        )
        store.record(_result(pinned))  # served by "fake", not "expected-provider"
        assert store.provider_mismatches("tiny") == 1


def test_governor_aborts_at_the_soft_threshold():
    gov = CostGovernor(cap_usd=10.0, abort_at=0.9)
    gov.check()
    gov.record(8.99)
    gov.check()          # still under 9.00
    gov.record(0.02)
    with pytest.raises(BudgetExceeded, match=r"9\.00"):
        gov.check()


def test_governor_leaves_headroom_for_inflight_calls():
    """Aborting at 90% is what stops calls already dispatched from breaching the real cap."""
    gov = CostGovernor(cap_usd=55.0, abort_at=0.9)
    assert gov.abort_threshold == pytest.approx(49.5)
    assert gov.can_afford(49.0)
    assert not gov.can_afford(50.0)


def test_runstate_write_is_atomic(tmp_path):
    """A reader must never see a truncated document, even if the writer dies mid-write."""
    path = tmp_path / "state.json"
    runstate.write(path, {"done": 1})
    runstate.write(path, {"done": 2, "payload": "x" * 100_000})
    assert json.loads(path.read_text(encoding="utf-8"))["done"] == 2
    assert not list(tmp_path.glob("*.tmp")), "temp file should be renamed, not left behind"


def test_runstate_read_tolerates_a_missing_file(tmp_path):
    assert runstate.read(tmp_path / "nope.json") is None
