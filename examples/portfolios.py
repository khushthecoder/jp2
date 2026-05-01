"""Sample portfolios for testing all four tasks."""

# The portfolio from the brief.
SAMPLE = {
    "total_value_inr": 10_000_000,
    "monthly_expenses_inr": 80_000,
    "assets": [
        {"name": "BTC", "allocation_pct": 30, "expected_crash_pct": -80},
        {"name": "NIFTY50", "allocation_pct": 40, "expected_crash_pct": -40},
        {"name": "GOLD", "allocation_pct": 20, "expected_crash_pct": -15},
        {"name": "CASH", "allocation_pct": 10, "expected_crash_pct": 0},
    ],
}

AGGRESSIVE = {
    "total_value_inr": 5_000_000,
    "monthly_expenses_inr": 150_000,
    "assets": [
        {"name": "BTC", "allocation_pct": 50, "expected_crash_pct": -80},
        {"name": "ETH", "allocation_pct": 25, "expected_crash_pct": -85},
        {"name": "NIFTY50", "allocation_pct": 20, "expected_crash_pct": -40},
        {"name": "CASH", "allocation_pct": 5, "expected_crash_pct": 0},
    ],
}

CONSERVATIVE = {
    "total_value_inr": 20_000_000,
    "monthly_expenses_inr": 100_000,
    "assets": [
        {"name": "GOLD", "allocation_pct": 30, "expected_crash_pct": -15},
        {"name": "FD", "allocation_pct": 30, "expected_crash_pct": 0},
        {"name": "NIFTY50", "allocation_pct": 25, "expected_crash_pct": -40},
        {"name": "CASH", "allocation_pct": 15, "expected_crash_pct": 0},
    ],
}

ALL_CASH = {
    "total_value_inr": 1_000_000,
    "monthly_expenses_inr": 50_000,
    "assets": [
        {"name": "CASH", "allocation_pct": 100, "expected_crash_pct": 0},
    ],
}