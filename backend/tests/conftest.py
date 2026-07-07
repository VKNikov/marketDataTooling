"""
Shared pytest fixtures for backend tests.

Fixtures:
- ``synthetic_btc_prices`` / ``synthetic_eth_prices`` / ``synthetic_spy_prices`` —
  deterministic pandas Series of prices (no I/O, no randomness, no time).
- ``synthetic_returns`` — daily returns from a price series.
- ``fake_fetcher`` — a ``DataFetcher`` whose yfinance/FRED calls return canned
  data. Inject via ``monkeypatch.setattr("main.get_fetcher", lambda: fake_fetcher)``.
- ``client`` — a FastAPI TestClient wrapping the real app with the fake
  fetcher already wired in.
- ``event_loop`` — session-scoped loop for async tests.

Tests MUST NOT hit yfinance or FRED directly. Always use ``fake_fetcher`` or
build a synthetic pandas Series inline.
"""

from __future__ import annotations

import math
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterator

import numpy as np
import pandas as pd
import pytest

# Make the backend importable when pytest runs from inside backend/
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


# ---------------------------------------------------------------------------
# Synthetic price data
# ---------------------------------------------------------------------------

def _date_range(n_days: int, start: str = "2024-01-01") -> pd.DatetimeIndex:
    """Return a tz-naive daily DatetimeIndex of length ``n_days``."""
    start_dt = pd.Timestamp(start)
    return pd.date_range(start_dt, periods=n_days, freq="D")


@pytest.fixture
def synthetic_btc_prices() -> pd.Series:
    """BTC-USD: geometric walk starting at $30,000, ~3% daily vol, 500 days.

    Naive index. Use this for tests that don't care about timezone handling.
    """
    rng = np.random.default_rng(seed=42)
    n = 500
    daily_returns = rng.normal(loc=0.001, scale=0.03, size=n)
    prices = 30_000.0 * np.exp(np.cumsum(daily_returns))
    return pd.Series(prices, index=_date_range(n), name="BTC-USD")


@pytest.fixture
def synthetic_eth_prices() -> pd.Series:
    """ETH-USD: geometric walk starting at $2,000, ~4% daily vol, 500 days."""
    rng = np.random.default_rng(seed=43)
    n = 500
    daily_returns = rng.normal(loc=0.0005, scale=0.04, size=n)
    prices = 2_000.0 * np.exp(np.cumsum(daily_returns))
    return pd.Series(prices, index=_date_range(n), name="ETH-USD")


@pytest.fixture
def synthetic_spy_prices() -> pd.Series:
    """SPY: geometric walk starting at $450, ~1% daily vol, 500 days."""
    rng = np.random.default_rng(seed=44)
    n = 500
    daily_returns = rng.normal(loc=0.0004, scale=0.01, size=n)
    prices = 450.0 * np.exp(np.cumsum(daily_returns))
    return pd.Series(prices, index=_date_range(n), name="SPY")


@pytest.fixture
def synthetic_returns(synthetic_btc_prices: pd.Series) -> pd.Series:
    """Daily returns derived from the BTC fixture, with NaN dropped."""
    return synthetic_btc_prices.pct_change(fill_method=None).dropna()


@pytest.fixture
def perfectly_correlated_prices() -> tuple[pd.Series, pd.Series]:
    """Two Series that are mathematically identical → correlation must be 1.0.

    Used to sanity-check that corr/cov helpers don't silently drop the second
    series, don't divide by zero, and don't timezone-strip the data.
    """
    idx = _date_range(252)
    prices = 100.0 + np.arange(252, dtype=float)
    return (
        pd.Series(prices, index=idx, name="A"),
        pd.Series(prices, index=idx, name="B"),
    )


# ---------------------------------------------------------------------------
# FakeDataFetcher — no I/O, deterministic responses
# ---------------------------------------------------------------------------

class FakeDataFetcher:
    """In-memory replacement for DataFetcher for tests.

    Holds price dicts keyed by symbol. ``fetch_price_history`` returns a
    DataFrame constructed from the stored Series plus a synthetic OHLCV
    wrapper. ``fetch_fred_data`` returns canned macro Series.

    Usage:
        fetcher = FakeDataFetcher()
        fetcher.add_price("BTC-USD", synthetic_btc_prices)
        monkeypatch.setattr("main.get_fetcher", lambda: fetcher)
    """

    def __init__(self) -> None:
        self.prices: dict[str, pd.Series] = {}
        self.fred: dict[str, pd.Series] = {}

    def add_price(self, symbol: str, prices: pd.Series) -> None:
        self.prices[symbol] = prices

    def add_fred(self, indicator: str, series: pd.Series) -> None:
        self.fred[indicator] = series

    async def fetch_price_history(
        self, symbol: str, period: str = "2y", interval: str = "1d"
    ) -> pd.DataFrame:
        if symbol not in self.prices:
            raise ValueError(f"FakeDataFetcher has no canned data for {symbol!r}")
        prices = self.prices[symbol]
        # Wrap in a minimal OHLCV DataFrame — most callers only need 'Close'.
        df = pd.DataFrame(
            {
                "Open": prices.values,
                "High": prices.values * 1.01,
                "Low": prices.values * 0.99,
                "Close": prices.values,
                "Adj Close": prices.values,
                "Volume": np.zeros(len(prices)),
            },
            index=prices.index,
        )
        return df

    async def fetch_fred_data(
        self, indicator: str, start_date: str | None = None, end_date: str | None = None
    ) -> pd.DataFrame:
        if indicator not in self.fred:
            raise ValueError(f"FakeDataFetcher has no canned FRED data for {indicator!r}")
        s = self.fred[indicator].copy()
        s.index.name = "date"
        df = pd.DataFrame({indicator: s.values}, index=s.index)
        df.index.name = "date"
        return df


@pytest.fixture
def fake_fetcher() -> FakeDataFetcher:
    """An empty FakeDataFetcher; populate in the test with ``add_price`` etc."""
    return FakeDataFetcher()


# ---------------------------------------------------------------------------
# FastAPI TestClient — wires fake_fetcher into the app
# ---------------------------------------------------------------------------

@pytest.fixture
def client(fake_fetcher: FakeDataFetcher, monkeypatch: pytest.MonkeyPatch):
    """FastAPI TestClient with the real app, but DataFetcher replaced.

    All endpoints that go through ``get_fetcher()`` will use ``fake_fetcher``.
    """
    # Import lazily so tests that don't need the app don't pay the import cost.
    from fastapi.testclient import TestClient
    from main import app, get_fetcher  # type: ignore

    def _override():
        return fake_fetcher

    app.dependency_overrides[get_fetcher] = _override
    # Also monkeypatch the module-level singleton for code that calls the
    # bare function (not the dependency injection form).
    monkeypatch.setattr("main.get_fetcher", _override)
    try:
        with TestClient(app) as c:
            yield c
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# asyncio loop
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def event_loop():
    """Session-scoped event loop for async tests."""
    import asyncio
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()