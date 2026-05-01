"""Task 3 entry point: explain a portfolio using Claude."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

from examples.portfolios import SAMPLE
from timecell.explainer import explain_portfolio

load_dotenv()


def main() -> None:
    console = Console()
    tone = sys.argv[1] if len(sys.argv) > 1 else "experienced"
    if tone not in {"beginner", "experienced", "expert"}:
        console.print(f"[red]Unknown tone: {tone}[/]")
        sys.exit(1)

    result = explain_portfolio(SAMPLE, tone=tone)  # type: ignore[arg-type]

    console.rule("[bold]Raw API Response")
    console.print_json(result["raw"])

    console.rule("[bold]Structured Output")
    structured = result["structured"]
    if structured is None:
        console.print("[red]No structured output returned.[/]")
        sys.exit(1)

    console.print(Panel(structured["summary"], title="Summary"))
    console.print(Panel(structured["doing_well"], title="Doing well", style="green"))
    console.print(
        Panel(structured["consider_changing"], title="Consider changing", style="yellow")
    )
    console.print(Panel(f"[bold]{structured['verdict']}[/]", title="Verdict"))


if __name__ == "__main__":
    main()
