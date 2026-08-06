"""Hard spending cap.

Cost comes from the `usage.cost` field OpenRouter returns on every response, so this tracks what
was actually charged rather than what we estimated. The governor aborts the run; it never silently
downgrades a model or truncates a grid.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..core.errors import BudgetExceeded


@dataclass
class CostGovernor:
    cap_usd: float
    abort_at: float = 0.9
    spent: float = 0.0
    skipped_tiers: list[int] = field(default_factory=list)

    @property
    def abort_threshold(self) -> float:
        return self.cap_usd * self.abort_at

    @property
    def remaining(self) -> float:
        return max(0.0, self.abort_threshold - self.spent)

    @property
    def fraction(self) -> float:
        return self.spent / self.cap_usd if self.cap_usd else 0.0

    def record(self, cost: float) -> None:
        self.spent += max(0.0, cost)

    def check(self) -> None:
        """Called before each dispatch. Raises once the soft threshold is crossed, leaving the
        remaining 10% of the cap as headroom for calls already in flight."""
        if self.spent >= self.abort_threshold:
            raise BudgetExceeded(
                f"spent ${self.spent:.2f} of ${self.cap_usd:.2f} cap "
                f"(abort at {self.abort_at:.0%} = ${self.abort_threshold:.2f})"
            )

    def can_afford(self, projected: float) -> bool:
        return self.spent + projected <= self.abort_threshold

    def skip_tier(self, tier: int) -> None:
        self.skipped_tiers.append(tier)
