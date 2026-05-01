"""Streamlit dashboard — bonus UI on top of the four CLI tasks.

The CLI in scripts/ is the primary submission. This file just wraps the same
underlying functions (compute_risk_metrics, fetch_all, explain_portfolio,
run_stress_test) behind a browser UI so the work is easier to demo visually.

Run:  streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from examples.portfolios import AGGRESSIVE, ALL_CASH, CONSERVATIVE, SAMPLE
from timecell.explainer import explain_portfolio
from timecell.market import fetch_all, fetch_coingecko, fetch_yfinance
from timecell.portfolio import Portfolio
from timecell.risk import compute_risk_metrics
from timecell.stress import run_stress_test

load_dotenv()

st.set_page_config(page_title="Timecell — Portfolio Risk", layout="wide")

PRESETS = {
    "Sample (from brief)": SAMPLE,
    "Aggressive": AGGRESSIVE,
    "Conservative": CONSERVATIVE,
    "All Cash": ALL_CASH,
}


# ---------------------------------------------------------------------------
# Sidebar — portfolio editor
# ---------------------------------------------------------------------------

st.sidebar.title("Portfolio")

preset_name = st.sidebar.selectbox("Preset", list(PRESETS.keys()))
preset = PRESETS[preset_name]

total_value = st.sidebar.number_input(
    "Total value (INR)",
    min_value=0,
    value=int(preset["total_value_inr"]),
    step=100_000,
    format="%d",
)
monthly_expenses = st.sidebar.number_input(
    "Monthly expenses (INR)",
    min_value=0,
    value=int(preset["monthly_expenses_inr"]),
    step=10_000,
    format="%d",
)

st.sidebar.markdown("**Assets** (edit allocations and crash assumptions)")
assets_df = st.sidebar.data_editor(
    pd.DataFrame(preset["assets"]),
    num_rows="dynamic",
    use_container_width=True,
    key=f"assets_{preset_name}",
)

portfolio_dict = {
    "total_value_inr": total_value,
    "monthly_expenses_inr": monthly_expenses,
    "assets": assets_df.to_dict(orient="records"),
}

try:
    portfolio = Portfolio.from_dict(portfolio_dict)
except (ValueError, TypeError) as exc:
    st.sidebar.error(f"Invalid portfolio: {exc}")
    st.stop()

allocation_sum = sum(a["allocation_pct"] for a in portfolio_dict["assets"])
if abs(allocation_sum - 100) > 0.01:
    st.sidebar.warning(f"Allocations sum to {allocation_sum}% (should be 100%)")


# ---------------------------------------------------------------------------
# Main — four tabs, one per task
# ---------------------------------------------------------------------------

st.title("Timecell — Portfolio Risk Dashboard")
st.caption(
    "Bonus Streamlit UI on top of the four CLI tasks. "
    "All math and LLM calls reuse the exact same functions as the terminal scripts."
)

tab1, tab2, tab3, tab4 = st.tabs(
    ["Risk Metrics", "Live Market", "AI Explainer", "Stress Test"]
)


# Tab 1 — Risk metrics ------------------------------------------------------

with tab1:
    st.subheader("Crash-scenario risk metrics")

    full = compute_risk_metrics(portfolio, crash_severity=1.0)
    moderate = compute_risk_metrics(portfolio, crash_severity=0.5)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Post-crash value", f"₹{full['post_crash_value']:,.0f}")
    c2.metric(
        "Runway",
        (
            f"{full['runway_months']:.1f} months"
            if full["runway_months"] != float("inf")
            else "∞"
        ),
    )
    c3.metric("Ruin test", full["ruin_test"])
    c4.metric("Largest risk", full["largest_risk_asset"])

    if full["concentration_warning"]:
        st.warning("Concentration warning: at least one asset exceeds 40%.")

    comparison = pd.DataFrame(
        {
            "Metric": list(full.keys()),
            "Full crash": [str(v) for v in full.values()],
            "Moderate (50%) crash": [str(v) for v in moderate.values()],
        }
    )
    st.dataframe(comparison, hide_index=True, use_container_width=True)

    st.subheader("Allocation")
    alloc_df = pd.DataFrame(
        [{"Asset": a.name, "Allocation %": a.allocation_pct} for a in portfolio.assets]
    )
    st.bar_chart(alloc_df, x="Asset", y="Allocation %")


# Tab 2 — Live market -------------------------------------------------------

with tab2:
    st.subheader("Live market data")
    st.caption("yfinance for stocks/index, CoinGecko for crypto. Free APIs only.")

    if st.button("Fetch latest prices"):
        with st.spinner("Fetching..."):
            quotes = fetch_all(
                [
                    lambda: fetch_yfinance("^NSEI", currency="INR"),
                    lambda: fetch_yfinance("RELIANCE.NS", currency="INR"),
                    lambda: fetch_coingecko("bitcoin", vs_currency="usd"),
                    lambda: fetch_coingecko("ethereum", vs_currency="usd"),
                ]
            )

        rows = []
        for q in quotes:
            rows.append(
                {
                    "Asset": q.asset,
                    "Price": f"{q.price:,.2f}" if q.ok else "—",
                    "Currency": q.currency,
                    "Fetched at": q.fetched_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "Status": "OK" if q.ok else f"FAIL: {q.error}",
                }
            )
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)


# Tab 3 — AI explainer ------------------------------------------------------

with tab3:
    st.subheader("AI-powered plain-English explanation")
    st.caption("Powered by Gemini 2.5 Flash with Pydantic structured output.")

    tone = st.radio(
        "Tone",
        ["beginner", "experienced", "expert"],
        index=1,
        horizontal=True,
    )

    if st.button("Generate explanation", key="explain_btn"):
        with st.spinner("Asking Gemini..."):
            try:
                result = explain_portfolio(portfolio, tone=tone)  # type: ignore[arg-type]
            except Exception as exc:
                st.error(f"LLM call failed: {exc}")
                st.stop()

        s = result["structured"]
        verdict_color = {
            "Aggressive": "🔴",
            "Balanced": "🟡",
            "Conservative": "🟢",
        }.get(s["verdict"], "⚪")
        st.markdown(f"### Verdict: {verdict_color} {s['verdict']}")

        st.markdown("#### Summary")
        st.info(s["summary"])

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("#### Doing well")
            st.success(s["doing_well"])
        with col_b:
            st.markdown("#### Consider changing")
            st.warning(s["consider_changing"])

        with st.expander("Raw API response"):
            st.code(result["raw"], language="json")


# Tab 4 — Stress test -------------------------------------------------------

with tab4:
    st.subheader("Natural-language stress test")
    st.caption(
        'Type any "what if" scenario in plain English. Gemini parses it into '
        "per-asset shocks; the risk engine recomputes the metrics."
    )

    examples = [
        "what if BTC crashes 70% and gold rallies 20%?",
        "all crypto goes to zero",
        "NIFTY drops 30% and gold drops 10%",
    ]
    chosen = st.selectbox("Example scenarios", [""] + examples)
    scenario = st.text_input(
        "Scenario",
        value=chosen,
        placeholder="e.g. what if BTC crashes 80%?",
    )

    if st.button("Run stress test", key="stress_btn") and scenario.strip():
        with st.spinner("Asking Gemini and running the risk engine..."):
            try:
                result = run_stress_test(portfolio, scenario)
            except Exception as exc:
                st.error(f"Stress test failed: {exc}")
                st.stop()

        st.markdown(f"**Gemini's parse:** {result['parsed']['rationale']}")

        shocks_df = pd.DataFrame(
            [
                {"Asset": k, "Shock %": f"{v:+.1f}%"}
                for k, v in result["parsed"]["shocks"].items()
            ]
        )
        st.dataframe(shocks_df, hide_index=True, use_container_width=True)

        m = result["metrics"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Post-shock value", f"₹{m['post_crash_value']:,.0f}")
        c2.metric(
            "Runway",
            (
                f"{m['runway_months']:.1f} months"
                if m["runway_months"] != float("inf")
                else "∞"
            ),
        )
        c3.metric("Ruin test", m["ruin_test"])
