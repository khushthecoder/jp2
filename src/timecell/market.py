"""Task 2 — Live Market Data Fetch.

Fetches current prices for a mix of equities/indices and crypto from
free public APIs. Failures in one source do not block the others.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

logger = logging.getLogger(__name__)


@dataclass
class PriceQuote:
    asset: str
    price: float | None
    currency: str
    fetched_at: datetime
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.price is not None


def fetch_yfinance(ticker: str, currency: str = "INR") -> PriceQuote:
    """Fetch a stock/index price from Yahoo Finance."""
    try:
        import yfinance as yf

        data = yf.Ticker(ticker).history(period="1d")
        if data.empty:
            raise RuntimeError(f"No data returned for {ticker}")
        price = float(data["Close"].iloc[-1])
        return PriceQuote(ticker, price, currency, datetime.now())
    except Exception as exc:
        logger.warning("yfinance fetch failed for %s: %s", ticker, exc)
        return PriceQuote(ticker, None, currency, datetime.now(), str(exc))


def fetch_coingecko(coin_id: str, vs_currency: str = "usd") -> PriceQuote:
    """Fetch a crypto price from CoinGecko."""
    try:
        from pycoingecko import CoinGeckoAPI

        cg = CoinGeckoAPI()
        result = cg.get_price(ids=coin_id, vs_currencies=vs_currency)
        price = float(result[coin_id][vs_currency])
        return PriceQuote(
            coin_id.upper(), price, vs_currency.upper(), datetime.now()
        )
    except Exception as exc:
        logger.warning("coingecko fetch failed for %s: %s", coin_id, exc)
        return PriceQuote(
            coin_id.upper(),
            None,
            vs_currency.upper(),
            datetime.now(),
            str(exc),
        )


def fetch_all(jobs: list[Callable[[], PriceQuote]]) -> list[PriceQuote]:
    """Run fetch jobs in parallel; failures don't block siblings."""
    results: list[PriceQuote] = []
    with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        futures = [pool.submit(job) for job in jobs]
        for fut in as_completed(futures):
            results.append(fut.result())
    return results
