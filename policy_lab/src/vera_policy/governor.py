"""Average-budget virtual queues, not a hard-deadline scheduler."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class VirtualQueue:
    budget_per_slot: float
    backlog: float = 0.0

    def __post_init__(self) -> None:
        if self.budget_per_slot < 0 or self.backlog < 0:
            raise ValueError("budget and backlog must be non-negative")

    def update(self, consumed: float) -> float:
        if consumed < 0:
            raise ValueError("consumed must be non-negative")
        self.backlog = max(0.0, self.backlog + consumed - self.budget_per_slot)
        return self.backlog

    def shadow_price(self, gain: float = 1.0) -> float:
        if gain < 0:
            raise ValueError("gain must be non-negative")
        return gain * self.backlog
