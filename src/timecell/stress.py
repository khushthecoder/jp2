"""Task 4 — Natural-language stress-test CLI.

Type a scenario in plain English ("what if BTC crashes 70% and gold rallies 20%?").
Gemini parses it into a structured per-asset shock map. We apply the shocks to
the portfolio, recompute risk metrics, and render the result.

This composes Task 1 (risk math) + Task 3 (LLM language) — exactly the kind of
"Claude as the AI engine" composition the Timecell brief describes.
"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field

from .portfolio import Asset, Portfolio
from .risk import compute_risk_metrics


class AssetShock(BaseModel):
    asset: str = Field(description="Asset name exactly as it appears in the portfolio.")
    shock_pct: float = Field(
        description="Percent change. -40 = 40% crash, +20 = 20% rally."
    )


class ScenarioParse(BaseModel):
    shocks: list[AssetShock] = Field(
        description=(
            "One entry per affected asset. Only include assets the user "
            "actually mentioned (or asset classes that map to assets in "
            "the portfolio)."
        )
    )
    rationale: str = Field(description="One short sentence explaining the parse.")


PARSE_INSTRUCTIONS = """You convert a user's natural-language market scenario
into a per-asset shock map.

Rules:
- Only return shocks for assets actually present in the provided portfolio.
- If the user references an asset class generally (e.g. "crypto", "equities"),
  apply the shock to every matching asset in the portfolio.
- Use negative numbers for crashes, positive for rallies.
- If the user is vague, make a reasonable interpretation and explain it
  briefly in the rationale field."""


def parse_scenario(
    scenario: str,
    portfolio: Portfolio,
    model: str | None = None,
) -> dict[str, Any]:
    """Use Gemini to convert a plain-English scenario to per-asset shocks."""
    from ._gemini import call_gemini_structured

    asset_names = [a.name for a in portfolio.assets]
    prompt = (
        f"{PARSE_INSTRUCTIONS}\n\n"
        f"Portfolio assets: {asset_names}\n\n"
        f"User scenario: {scenario}\n\n"
        "Respond with a structured ScenarioParse object."
    )

    raw = call_gemini_structured(
        prompt=prompt,
        response_schema=ScenarioParse,
        model=model,
        temperature=0.2,
    )
    parsed = json.loads(raw)
    # Flatten list-of-pairs back into a {asset: shock_pct} dict for downstream use.
    parsed["shocks"] = {s["asset"]: s["shock_pct"] for s in parsed["shocks"]}
    return parsed


def apply_shocks(
    portfolio: Portfolio,
    shocks: dict[str, float],
) -> Portfolio:
    """Return a new Portfolio with each named asset's expected_crash_pct overridden.

    Rallies (positive shocks) are clamped to 0 — the risk model only cares about
    downside survival, not upside.
    """
    new_assets = [
        Asset(
            name=a.name,
            allocation_pct=a.allocation_pct,
            expected_crash_pct=min(shocks.get(a.name, a.expected_crash_pct), 0),
        )
        for a in portfolio.assets
    ]
    return Portfolio(
        total_value_inr=portfolio.total_value_inr,
        monthly_expenses_inr=portfolio.monthly_expenses_inr,
        assets=new_assets,
    )


def run_stress_test(
    portfolio: Portfolio | dict[str, Any],
    scenario: str,
) -> dict[str, Any]:
    """Full pipeline: parse scenario -> apply shocks -> compute metrics."""
    if isinstance(portfolio, dict):
        portfolio = Portfolio.from_dict(portfolio)

    parsed = parse_scenario(scenario, portfolio)
    shocked = apply_shocks(portfolio, parsed["shocks"])
    metrics = compute_risk_metrics(shocked)

    return {
        "scenario": scenario,
        "parsed": parsed,
        "metrics": metrics,
    }
