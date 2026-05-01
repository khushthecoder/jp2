"""Task 1 entry point: print risk metrics for a sample portfolio."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rich.console import Console
from rich.table import Table

from examples.portfolios import SAMPLE
from timecell.portfolio import Portfolio
from timecell.risk import compute_risk_metrics


def bar(value_pct: float, width: int = 30) -> str:
    filled = int(width * value_pct / 100)
    return "█" * filled + "░" * (width - filled)


def main() -> None:
    console = Console()
    portfolio = Portfolio.from_dict(SAMPLE)

    full = compute_risk_metrics(portfolio, crash_severity=1.0)
    moderate = compute_risk_metrics(portfolio, crash_severity=0.5)

    console.rule("[bold]Allocation Breakdown")
    for a in portfolio.assets:
        console.print(
            f"  {a.name:<10} {a.allocation_pct:>5.1f}%  {bar(a.allocation_pct)}"
        )

    table = Table(title="Risk Metrics — Full vs Moderate Crash")
    table.add_column("Metric", style="cyan")
    table.add_column("Full crash", style="red")
    table.add_column("Moderate (50%) crash", style="yellow")

    for key in (
        "post_crash_value",
        "runway_months",
        "ruin_test",
        "largest_risk_asset",
        "concentration_warning",
    ):
        table.add_row(key, str(full[key]), str(moderate[key]))

    console.print(table)


if __name__ == "__main__":
    main()
