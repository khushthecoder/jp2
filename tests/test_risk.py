"""Task 1 tests — covers core math and the edge cases that bite real interns."""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from timecell.portfolio import Asset, Portfolio
from timecell.risk import compute_risk_metrics


def make_portfolio(assets, total=10_000_000, expenses=80_000):
    return Portfolio(
        total_value_inr=total,
        monthly_expenses_inr=expenses,
        assets=[Asset(**a) for a in assets],
    )


def test_brief_example():
    """The exact portfolio from the task brief."""
    p = make_portfolio(
        [
            {"name": "BTC", "allocation_pct": 30, "expected_crash_pct": -80},
            {"name": "NIFTY50", "allocation_pct": 40, "expected_crash_pct": -40},
            {"name": "GOLD", "allocation_pct": 20, "expected_crash_pct": -15},
            {"name": "CASH", "allocation_pct": 10, "expected_crash_pct": 0},
        ]
    )
    m = compute_risk_metrics(p)
    # 1Cr * (0.30*0.20 + 0.40*0.60 + 0.20*0.85 + 0.10*1.00) = 1Cr * 0.57 = 57L
    assert m["post_crash_value"] == pytest.approx(5_700_000, abs=1)
    # BTC risk score = 30 * 80 = 2400; NIFTY = 40 * 40 = 1600 -> BTC wins
    assert m["largest_risk_asset"] == "BTC"
    assert m["concentration_warning"] is False  # max allocation is 40, not >40


def test_all_cash_passes_ruin():
    p = make_portfolio(
        [{"name": "CASH", "allocation_pct": 100, "expected_crash_pct": 0}],
        total=1_000_000,
        expenses=50_000,
    )
    m = compute_risk_metrics(p)
    assert m["post_crash_value"] == 1_000_000
    assert m["runway_months"] == 20.0
    assert m["ruin_test"] == "PASS"


def test_zero_expenses_yields_infinite_runway():
    p = make_portfolio(
        [{"name": "CASH", "allocation_pct": 100, "expected_crash_pct": 0}],
        expenses=0,
    )
    m = compute_risk_metrics(p)
    assert math.isinf(m["runway_months"])
    assert m["ruin_test"] == "PASS"


def test_concentration_warning_triggers_above_40():
    p = make_portfolio(
        [
            {"name": "BTC", "allocation_pct": 50, "expected_crash_pct": -80},
            {"name": "CASH", "allocation_pct": 50, "expected_crash_pct": 0},
        ]
    )
    m = compute_risk_metrics(p)
    assert m["concentration_warning"] is True


def test_concentration_at_exactly_40_does_not_trigger():
    p = make_portfolio(
        [
            {"name": "A", "allocation_pct": 40, "expected_crash_pct": -10},
            {"name": "B", "allocation_pct": 40, "expected_crash_pct": -10},
            {"name": "C", "allocation_pct": 20, "expected_crash_pct": -10},
        ]
    )
    m = compute_risk_metrics(p)
    assert m["concentration_warning"] is False


def test_ruin_fails_when_runway_below_12_months():
    p = make_portfolio(
        [{"name": "BTC", "allocation_pct": 100, "expected_crash_pct": -80}],
        total=1_000_000,
        expenses=50_000,
    )
    m = compute_risk_metrics(p)
    # 10L * 0.20 = 2L; 2L / 50k = 4 months
    assert m["runway_months"] == pytest.approx(4.0)
    assert m["ruin_test"] == "FAIL"


def test_moderate_crash_severity_halves_loss():
    p = make_portfolio(
        [{"name": "BTC", "allocation_pct": 100, "expected_crash_pct": -80}],
        total=1_000_000,
    )
    full = compute_risk_metrics(p, crash_severity=1.0)
    moderate = compute_risk_metrics(p, crash_severity=0.5)
    assert full["post_crash_value"] == pytest.approx(200_000)
    assert moderate["post_crash_value"] == pytest.approx(600_000)


def test_empty_assets_raises():
    p = Portfolio(total_value_inr=1_000_000, monthly_expenses_inr=50_000, assets=[])
    with pytest.raises(ValueError):
        compute_risk_metrics(p)


def test_positive_crash_pct_is_rejected():
    with pytest.raises(ValueError):
        Asset(name="BAD", allocation_pct=100, expected_crash_pct=20)


def test_dict_input_works():
    """compute_risk_metrics accepts the raw dict from the brief."""
    m = compute_risk_metrics(
        {
            "total_value_inr": 1_000_000,
            "monthly_expenses_inr": 50_000,
            "assets": [{"name": "CASH", "allocation_pct": 100, "expected_crash_pct": 0}],
        }
    )
    assert m["ruin_test"] == "PASS"