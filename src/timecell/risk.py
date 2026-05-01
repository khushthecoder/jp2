"""Task 1 — Portfolio Risk Calculator.

Computes crash-scenario risk metrics for a portfolio:
post-crash value, expense runway, ruin test, largest-risk asset,
and concentration warning.
"""

from __future__ import annotations

import math
from typing import Any

from .portfolio import Portfolio


CONCENTRATION_LIMIT_PCT = 40.0
RUIN_TEST_MIN_MONTHS = 12


def compute_risk_metrics(
    portfolio: Portfolio | dict[str, Any],
    crash_severity: float = 1.0,
) -> dict[str, Any]:
    """Compute crash-scenario risk metrics.

    Args:
        portfolio: Either a Portfolio dataclass or the raw dict from the brief.
        crash_severity: 1.0 = full expected crash (Task 1 default).
                        0.5 = moderate crash (Task 1 bonus scenario).
    """
    if isinstance(portfolio, dict):
        portfolio = Portfolio.from_dict(portfolio)

    if not portfolio.assets:
        raise ValueError("Portfolio has no assets")

    total = portfolio.total_value_inr
    expenses = portfolio.monthly_expenses_inr

    post_crash_value = 0.0
    largest_risk_score = -1.0
    largest_risk_asset: str | None = None

    for asset in portfolio.assets:
        asset_value = total * (asset.allocation_pct / 100.0)
        crash_factor = 1.0 + (asset.expected_crash_pct / 100.0) * crash_severity
        post_crash_value += asset_value * crash_factor

        risk_score = asset.allocation_pct * abs(asset.expected_crash_pct)
        if risk_score > largest_risk_score:
            largest_risk_score = risk_score
            largest_risk_asset = asset.name

    if expenses <= 0:
        runway_months: float = math.inf
    else:
        runway_months = post_crash_value / expenses

    concentration_warning = any(
        a.allocation_pct > CONCENTRATION_LIMIT_PCT for a in portfolio.assets
    )

    return {
        "post_crash_value": round(post_crash_value, 2),
        "runway_months": (
            round(runway_months, 1) if math.isfinite(runway_months) else math.inf
        ),
        "ruin_test": "PASS" if runway_months > RUIN_TEST_MIN_MONTHS else "FAIL",
        "largest_risk_asset": largest_risk_asset,
        "concentration_warning": concentration_warning,
    }
