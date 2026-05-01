"""Shared portfolio data structures used across all tasks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Asset:
    name: str
    allocation_pct: float
    expected_crash_pct: float

    def __post_init__(self) -> None:
        if self.allocation_pct < 0:
            raise ValueError(f"{self.name}: allocation_pct cannot be negative")
        if self.expected_crash_pct > 0:
            raise ValueError(
                f"{self.name}: expected_crash_pct must be <= 0 "
                f"(got {self.expected_crash_pct}). Use -40 for a 40% crash."
            )


@dataclass(frozen=True)
class Portfolio:
    total_value_inr: float
    monthly_expenses_inr: float
    assets: list[Asset]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Portfolio":
        return cls(
            total_value_inr=float(data["total_value_inr"]),
            monthly_expenses_inr=float(data["monthly_expenses_inr"]),
            assets=[Asset(**a) for a in data["assets"]],
        )

    @property
    def allocation_sum(self) -> float:
        return sum(a.allocation_pct for a in self.assets)
