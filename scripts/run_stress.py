"""Task 4 entry point: natural-language stress-test CLI.

Examples:
  python scripts/run_stress.py "what if BTC crashes 70% and gold rallies 20%?"
  python scripts/run_stress.py "all crypto goes to zero"
  python scripts/run_stress.py "NIFTY drops 30%"
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from examples.portfolios import SAMPLE
from timecell.stress import run_stress_test

load_dotenv()


def main() -> None:
    console = Console()
    if len(sys.argv) < 2:
        console.print("[red]Usage: run_stress.py '<scenario in plain english>'[/]")
        sys.exit(1)

    scenario = " ".join(sys.argv[1:])
    result = run_stress_test(SAMPLE, scenario)

    console.print(Panel(scenario, title="Scenario"))
    console.print(Panel(result["parsed"]["rationale"], title="Gemini's parse"))

    shocks_table = Table(title="Per-asset shocks")
    shocks_table.add_column("Asset")
    shocks_table.add_column("Shock %", justify="right")
    for name, shock in result["parsed"]["shocks"].items():
        shocks_table.add_row(name, f"{shock:+.1f}%")
    console.print(shocks_table)

    metrics_table = Table(title="Resulting risk metrics")
    metrics_table.add_column("Metric")
    metrics_table.add_column("Value")
    for k, v in result["metrics"].items():
        metrics_table.add_row(k, str(v))
    console.print(metrics_table)


if __name__ == "__main__":
    main()
