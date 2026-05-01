"""Task 3 — AI-Powered Portfolio Explainer.

Calls Gemini with the portfolio's computed risk metrics and asks for a
plain-English explanation in the voice of a friendly Indian wealth advisor.

Design choice: we feed Gemini the *computed metrics* (from Task 1) rather
than the raw portfolio. The LLM does the language; our code does the math.
Structured output is guaranteed via response_schema (Pydantic), so there is
no fragile JSON parsing.
"""

from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, Field

from .portfolio import Portfolio
from .risk import compute_risk_metrics

Tone = Literal["beginner", "experienced", "expert"]
Verdict = Literal["Aggressive", "Balanced", "Conservative"]


class Explanation(BaseModel):
    summary: str = Field(
        description="3-4 sentence plain-English summary of the portfolio's risk level."
    )
    doing_well: str = Field(
        description="One specific thing the investor is doing well, with reasoning."
    )
    consider_changing: str = Field(
        description="One specific thing to consider changing, and why."
    )
    verdict: Verdict = Field(description="One-line verdict.")


SYSTEM_PROMPT = """You are a senior wealth advisor at an Indian family office.
You speak with high-net-worth Indian families about their portfolios in plain,
honest language — never sales-y, never jargon-heavy. You assume the family
cares about long-term capital preservation and a stable monthly runway in INR.

You receive:
1. A portfolio (assets and allocations)
2. Pre-computed risk metrics from a stress-test scenario

Your job is NOT to recompute the math. Trust the metrics provided.
Your job is to explain what they mean for this family in plain English."""


TONE_GUIDANCE = {
    "beginner": (
        "The reader is new to investing. Avoid all jargon. Use simple analogies "
        "(monthly salary, EMI, fixed deposit). Keep sentences short."
    ),
    "experienced": (
        "The reader has 5-10 years of investing experience. You can use terms "
        "like 'allocation', 'drawdown', 'concentration risk' without defining them."
    ),
    "expert": (
        "The reader is sophisticated (CA, CFA, family office principal). "
        "Be precise and quantitative. You may reference Sharpe, max drawdown, "
        "tail risk, correlation regimes."
    ),
}


def _build_prompt(
    portfolio: Portfolio,
    metrics: dict[str, Any],
    tone: Tone,
) -> str:
    portfolio_view = {
        "total_value_inr": portfolio.total_value_inr,
        "monthly_expenses_inr": portfolio.monthly_expenses_inr,
        "assets": [
            {
                "name": a.name,
                "allocation_pct": a.allocation_pct,
                "expected_crash_pct": a.expected_crash_pct,
            }
            for a in portfolio.assets
        ],
    }
    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"Tone guidance: {TONE_GUIDANCE[tone]}\n\n"
        f"Portfolio:\n{json.dumps(portfolio_view, indent=2)}\n\n"
        f"Pre-computed risk metrics (full crash scenario):\n"
        f"{json.dumps(metrics, indent=2, default=str)}\n\n"
        "Respond with a structured Explanation object."
    )


def explain_portfolio(
    portfolio: Portfolio | dict[str, Any],
    tone: Tone = "experienced",
    model: str | None = None,
) -> dict[str, Any]:
    """Generate a plain-English explanation of the portfolio's risk."""
    if isinstance(portfolio, dict):
        portfolio = Portfolio.from_dict(portfolio)

    from ._gemini import call_gemini_structured

    metrics = compute_risk_metrics(portfolio)
    raw = call_gemini_structured(
        prompt=_build_prompt(portfolio, metrics, tone),
        response_schema=Explanation,
        model=model,
        temperature=0.4,
    )

    return {
        "raw": raw,
        "structured": json.loads(raw),
        "metrics": metrics,
    }
