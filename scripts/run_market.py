"""Task 2 entry point: fetch live prices and render a table."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rich.console import Console
from rich.table import Table

from timecell.market import fetch_all, fetch_coingecko, fetch_yfinance

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")


def main() -> None:
    console = Console()

    jobs = [
        lambda: fetch_yfinance("^NSEI", currency="INR"),
        lambda: fetch_yfinance("RELIANCE.NS", currency="INR"),
        lambda: fetch_coingecko("bitcoin", vs_currency="usd"),
        lambda: fetch_coingecko("ethereum", vs_currency="usd"),
    ]

    quotes = fetch_all(jobs)

    table = Table(title="Asset Prices")
    table.add_column("Asset")
    table.add_column("Price", justify="right")
    table.add_column("Currency")
    table.add_column("Fetched at")
    table.add_column("Status")

    for q in quotes:
        if q.ok:
            table.add_row(
                q.asset,
                f"{q.price:,.2f}",
                q.currency,
                q.fetched_at.strftime("%Y-%m-%d %H:%M:%S"),
                "[green]OK[/]",
            )
        else:
            table.add_row(
                q.asset,
                "—",
                q.currency,
                q.fetched_at.strftime("%Y-%m-%d %H:%M:%S"),
                f"[red]FAIL[/] {q.error}",
            )

    console.print(table)


if __name__ == "__main__":
    main()
