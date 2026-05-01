# Timecell Intern Assessment — Jay Patel

Submission for the Timecell.ai Engineering Intern technical test.

This repo is structured as a small library (`src/timecell/`) with one module per
task and thin entry-point scripts in `scripts/`. The design choice that ties the
four tasks together is that **Task 1's risk engine is a pure function** —
Tasks 3 and 4 reuse it by composition rather than reimplementing the math.

## Quickstart

```bash
git clone https://github.com/Jaypatel41/timecell-intern-jay-patel.git
cd timecell-intern-jay-patel

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# put your ANTHROPIC_API_KEY in .env

# Task 1
python scripts/run_risk.py

# Task 2
python scripts/run_market.py

# Task 3
python scripts/run_explainer.py            # default tone: experienced
python scripts/run_explainer.py beginner

# Task 4
python scripts/run_stress.py "what if BTC crashes 70% and gold rallies 20%?"

# Tests
pytest

# Optional: bonus Streamlit dashboard (wraps all 4 tasks in a browser UI)
streamlit run app.py
# -> http://localhost:8501
```

## Bonus: Streamlit dashboard

The CLI in `scripts/` is the primary submission. [app.py](app.py) is a single-file
browser UI that wraps the same underlying functions — risk math, market fetcher,
explainer, and stress test — in a tabbed Streamlit interface. It exists to make
the work easier to demo visually, not to replace the terminal experience the
brief explicitly favours.

## Repo layout

```
src/timecell/
  portfolio.py    Shared Portfolio/Asset dataclasses
  risk.py         Task 1: compute_risk_metrics()
  market.py       Task 2: parallel price fetcher with graceful failure
  explainer.py    Task 3: Claude-powered portfolio explanation
  stress.py       Task 4: NL scenario -> shocks -> risk metrics
scripts/          Thin CLI entry points, one per task
tests/            pytest covering Task 1 math + edge cases
examples/         Sample portfolios used by all scripts
```

## Task 1 — Portfolio Risk Calculator

Implementation in [src/timecell/risk.py](src/timecell/risk.py).

**Edge cases handled** (each has a test in [tests/test_risk.py](tests/test_risk.py)):
- Zero monthly expenses → infinite runway, not divide-by-zero
- 100% cash portfolio → post-crash value equals starting value
- Concentration check uses strict `>` 40% (40% itself does not warn)
- Positive `expected_crash_pct` is rejected at the dataclass boundary
- Empty asset list raises explicitly
- Both `dict` and `Portfolio` inputs are accepted

**Bonus** — moderate crash scenario (50% of expected severity) is computed
side-by-side via the `crash_severity` parameter, and the CLI script renders
a unicode bar chart of allocations without external plotting libraries.

## Task 2 — Live Market Data Fetch

Implementation in [src/timecell/market.py](src/timecell/market.py).

- Uses `yfinance` for NIFTY50 + Reliance, `pycoingecko` for BTC + ETH
- Each fetch wrapped in `try/except`; failures surface in the table as
  `[red]FAIL[/]` rather than crashing siblings
- All fetches run in parallel via `ThreadPoolExecutor`
- Output via `rich.table.Table`

## Task 3 — AI-Powered Portfolio Explainer

Implementation in [src/timecell/explainer.py](src/timecell/explainer.py).

**LLM choice:** Google Gemini (`gemini-2.5-flash`). Used for both Task 3 and
Task 4 — Gemini's free tier is generous enough to develop against without
billing setup. The Timecell brief explicitly allows any major LLM provider.

**Prompt design** — three iterations, each fixing a specific failure mode:

1. **v1 (free-form text).** System prompt + user prompt asked the model to
   "explain the risk." Got rambling 8-sentence answers and inconsistent
   verdict labels ("Moderate", "Risky", "Mixed"). Parsing was a regex mess.
2. **v2 (JSON in prompt).** Asked the model to return a JSON blob with the
   four fields. Worked, but ~1 in 10 calls returned prose around the JSON or
   trailing commas.
3. **v3 (Pydantic schema, current).** Switched to Gemini's `response_schema`
   with a Pydantic model. The API now guarantees the output shape, the
   `verdict` field is constrained to the three allowed `Literal` values, and
   parsing is just `json.loads`. Zero parse failures across testing.

**Key design choice:** Gemini receives the **pre-computed risk metrics from
Task 1** rather than the raw portfolio. The model is good at language and bad
at arithmetic; pre-computing eliminates an entire class of hallucination.

**Robustness:** Gemini's free tier hits transient 503s under load. A small
retry helper ([_gemini.py](src/timecell/_gemini.py)) wraps every call with
exponential backoff so one flaky minute doesn't kill the demo.

**Bonus** — tone parameter (`beginner` / `experienced` / `expert`) injected
into the user message. Tested by running the same portfolio through all three
tones — `beginner` outputs use FD/EMI analogies, `expert` outputs reference
drawdown and concentration risk by name.

## Task 4 — Natural-Language Stress-Test CLI

Implementation in [src/timecell/stress.py](src/timecell/stress.py).

This is the open-problem submission. The pitch: a wealth-management UI is the
wrong shape for "what if" questions, but a terminal that takes plain English is
exactly right — and that maps directly to Sandeep's "Claude Code, terminal not
dashboard" framing in the brief.

**Pipeline:**
1. User types a scenario, e.g. `"what if BTC crashes 70% and gold rallies 20%?"`
2. Gemini parses it into `[{"asset": "BTC", "shock_pct": -70}, ...]` via the
   same Pydantic-schema pattern used in Task 3
3. Shocks are applied to the portfolio (rallies clamp to 0% loss for the
   crash-survival math — we're testing downside, not upside)
4. Task 1's `compute_risk_metrics()` runs on the shocked portfolio
5. Result rendered as a `rich` table

**Why this idea:** it composes Tasks 1 + 3, demonstrates the LLM as a parser
(not just a generator), and produces something a Timecell user would actually
use. Total LLM calls per query: 1.

## How I used AI tools

I built this with Claude Code in the terminal. The places where AI was most
useful:

- **Task 1 edge-case generation** — I asked Claude to enumerate edge cases for
  a portfolio risk function before writing the tests. It surfaced the
  zero-expenses and exactly-40%-concentration cases I would have missed.
- **Task 3 prompt iteration** — I had Claude critique my v1 prompt and explain
  why the verdict labels were drifting. That conversation directly produced
  the structured-output schema.
- **Code review** — after each module, I asked Claude to spot bugs and
  suggest cleanups. The rationale for trusting pre-computed metrics in
  Task 3 came out of one of these reviews.

I read and understood every line that landed in this repo.

## Hardest part

The hardest part was Task 3's prompt design — specifically getting consistent
output without overconstraining the language. The breakthrough was realising
that "structured" and "natural" are not opposed: tool use gives me schema
guarantees on the four fields, but inside each field Claude is still free to
write the way a human advisor would. Once I made that switch, every other
problem (parse failures, drifting verdict labels, tone consistency across
runs) disappeared.
