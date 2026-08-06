"""Grid runner: materialize trials, schedule them by tier, execute under a budget.

Resumable by construction. Every trial has a deterministic call_id, and anything already terminal
in storage is skipped, so killing the process and restarting is free.
"""

from __future__ import annotations

import asyncio
import contextlib
import itertools
import random
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from ..core.config import ArmSpec, ExperimentConfig
from ..core.errors import BudgetExceeded
from ..core.prompts import render
from ..core.trial import Trial
from ..cost.governor import CostGovernor
from ..storage.sqlite import Store
from ..subjects.base import Subject


def _combos(dimensions: Mapping[str, list[str]]) -> list[dict[str, str]]:
    """Cartesian product over declared dimensions, in a stable key order."""
    if not dimensions:
        return [{}]
    keys = sorted(dimensions)
    return [dict(zip(keys, values, strict=True)) for values in itertools.product(*(dimensions[k] for k in keys))]


def build_trials(cfg: ExperimentConfig, arms: Iterable[ArmSpec] | None = None) -> list[Trial]:
    trials: list[Trial] = []
    for arm in arms if arms is not None else cfg.effective_arms():
        subjects = [s for s in cfg.subjects if arm.subjects is None or s.id in arm.subjects]
        prompts = [p for p in cfg.prompts if arm.prompts is None or p.id in arm.prompts]
        dims = {**cfg.dimensions, **(arm.dimensions or {})}
        runs = arm.runs if arm.runs is not None else cfg.runs

        gen = cfg.generation.model_dump()
        gen.update(arm.generation or {})

        for combo in _combos(dims):
            for prompt in prompts:
                messages = render(cfg, prompt, combo)
                for subject in subjects:
                    params: dict[str, Any] = {
                        "temperature": gen["temperature"],
                        "top_p": gen["top_p"],
                        "max_tokens": gen["max_tokens"],
                        "reasoning": gen["reasoning"],
                        "extra": {**gen.get("extra", {}), **subject.params},
                    }
                    if subject.pin:
                        params["pin"] = subject.pin.to_body()
                    for run in range(1, runs + 1):
                        trials.append(
                            Trial.create(
                                experiment_id=cfg.meta.id,
                                subject_id=subject.id,
                                prompt_id=prompt.id,
                                dimensions=combo,
                                run=run,
                                params=params,
                                messages=messages,
                                arm=arm.id,
                                tier=arm.tier,
                            )
                        )
    return trials


def shuffle(trials: list[Trial], seed: int) -> list[Trial]:
    """Seeded shuffle: reproducible, but decorrelated from the factor grid so a provider degrading
    over a multi-hour run cannot align with any one dimension."""
    ordered = sorted(trials, key=lambda t: t.call_id)
    random.Random(seed).shuffle(ordered)
    return ordered


@dataclass
class Progress:
    total: int = 0
    done: int = 0
    ok: int = 0
    failed: int = 0
    inflight: int = 0
    tier_status: dict[int, str] = field(default_factory=dict)
    current_tier: int | None = None
    stopped_reason: str | None = None


class GridRunner:
    def __init__(
        self,
        cfg: ExperimentConfig,
        store: Store,
        governor: CostGovernor,
        subjects: Mapping[str, Subject],
        *,
        on_progress: Any = None,
    ) -> None:
        self.cfg = cfg
        self.store = store
        self.governor = governor
        self.subjects = subjects
        self.progress = Progress()
        self.on_progress = on_progress

    def pending(self, tiers: Iterable[int] | None = None) -> list[Trial]:
        arms = [a for a in self.cfg.effective_arms() if tiers is None or a.tier in set(tiers)]
        done = self.store.done_ids(self.cfg.meta.id)
        return [t for t in build_trials(self.cfg, arms) if t.call_id not in done]

    async def run(self, tiers: Iterable[int] | None = None) -> Progress:
        arms = [a for a in self.cfg.effective_arms() if tiers is None or a.tier in set(tiers)]
        by_tier: dict[int, list[ArmSpec]] = {}
        for arm in arms:
            by_tier.setdefault(arm.tier, []).append(arm)

        done_ids = self.store.done_ids(self.cfg.meta.id)
        all_pending = {
            tier: [t for t in build_trials(self.cfg, tier_arms) if t.call_id not in done_ids]
            for tier, tier_arms in sorted(by_tier.items())
        }
        self.progress.total = sum(len(v) for v in all_pending.values())
        self.progress.tier_status = {tier: "queued" for tier in all_pending}

        for tier, trials in sorted(all_pending.items()):
            if not trials:
                self.progress.tier_status[tier] = "done"
                continue
            self.progress.current_tier = tier
            self.progress.tier_status[tier] = "running"
            try:
                await self._run_tier(shuffle(trials, self.cfg.seed + tier))
            except BudgetExceeded as exc:
                # Later tiers are lower priority by definition, so they are dropped rather than
                # letting the run die halfway through an arm nobody prioritised.
                self.progress.tier_status[tier] = "stopped"
                self.progress.stopped_reason = str(exc)
                for later in sorted(all_pending):
                    if later > tier:
                        self.progress.tier_status[later] = "skipped"
                        self.governor.skip_tier(later)
                break
            self.progress.tier_status[tier] = "done"

        self.progress.current_tier = None
        return self.progress

    async def _run_tier(self, trials: list[Trial]) -> None:
        queue: asyncio.Queue[Trial] = asyncio.Queue()
        for t in trials:
            queue.put_nowait(t)

        per_subject = {
            s.id: asyncio.Semaphore(self.cfg.concurrency.per_subject) for s in self.cfg.subjects
        }
        stop = asyncio.Event()
        budget_error: list[BudgetExceeded] = []

        async def worker() -> None:
            while not stop.is_set():
                try:
                    trial = queue.get_nowait()
                except asyncio.QueueEmpty:
                    return
                try:
                    async with per_subject[trial.subject_id]:
                        try:
                            self.governor.check()
                        except BudgetExceeded as exc:
                            budget_error.append(exc)
                            stop.set()
                            return
                        self.progress.inflight += 1
                        try:
                            result = await self.subjects[trial.subject_id].run(trial)
                        finally:
                            self.progress.inflight -= 1
                    self.governor.record(result.usage.cost)
                    self.store.record(result)
                    self.progress.done += 1
                    if result.error:
                        self.progress.failed += 1
                    else:
                        self.progress.ok += 1
                    if self.on_progress:
                        self.on_progress(self.progress)
                finally:
                    queue.task_done()

        workers = [asyncio.create_task(worker()) for _ in range(self.cfg.concurrency.total)]
        try:
            await asyncio.gather(*workers)
        finally:
            for w in workers:
                if not w.done():
                    w.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await w

        if budget_error:
            raise budget_error[0]
