"""Integration tests for /api/analyze/correlation/rolling.

Uses the ``client`` + ``fake_fetcher`` fixtures from conftest.py so we never
hit yfinance/FRED. The endpoint must handle mixed-timezone inputs cleanly
(lesson from session 31: BTC=UTC, SPY=America/New_York silently broke the
correlation matrix into all-NaN; the same alignment logic is reused here).
"""

from __future__ import annotations

import pandas as pd
import pytest

# All tests in this module use the shared fixtures from conftest.py


class TestRollingCorrelationEndpoint:
    """Smoke + structural tests for the rolling-correlation endpoint."""

    def _setup_pair(
        self,
        fake_fetcher,
        symbol_a: str,
        prices_a: pd.Series,
        symbol_b: str,
        prices_b: pd.Series,
    ):
        fake_fetcher.add_price(symbol_a, prices_a)
        fake_fetcher.add_price(symbol_b, prices_b)

    def test_returns_full_series_and_summary(
        self, client, fake_fetcher, synthetic_btc_prices, synthetic_spy_prices
    ):
        self._setup_pair(fake_fetcher, "BTC-USD", synthetic_btc_prices, "SPY", synthetic_spy_prices)
        r = client.get(
            "/api/analyze/correlation/rolling",
            params={"symbol_a": "BTC-USD", "symbol_b": "SPY", "period": "2y", "window": 30},
        )
        assert r.status_code == 200
        body = r.json()
        # Structural keys
        for key in ("symbol_a", "symbol_b", "period", "window", "data_points",
                    "start_date", "end_date", "series", "summary", "interpretation"):
            assert key in body, f"Missing key: {key}"
        assert body["symbol_a"] == "BTC-USD"
        assert body["symbol_b"] == "SPY"
        assert body["window"] == 30
        # Series shape — one entry per trading day after warmup
        assert len(body["series"]) == body["data_points"]
        for point in body["series"]:
            assert set(point.keys()) == {"date", "value"}
            assert -1.0 <= point["value"] <= 1.0

    def test_summary_values_within_bounds(
        self, client, fake_fetcher, synthetic_btc_prices, synthetic_spy_prices
    ):
        self._setup_pair(fake_fetcher, "BTC-USD", synthetic_btc_prices, "SPY", synthetic_spy_prices)
        r = client.get(
            "/api/analyze/correlation/rolling",
            params={"symbol_a": "BTC-USD", "symbol_b": "SPY", "period": "2y", "window": 30},
        )
        body = r.json()
        s = body["summary"]
        # All rolling correlations are bounded
        assert -1.0 <= s["current"] <= 1.0
        assert -1.0 <= s["min"] <= 1.0
        assert -1.0 <= s["max"] <= 1.0
        assert s["min"] <= s["mean"] <= s["max"]
        assert s["std"] >= 0
        assert s["regime_changes"] >= 0

    def test_handles_mixed_timezones(
        self, client, fake_fetcher, synthetic_btc_prices, synthetic_spy_prices
    ):
        """Mixed-tz inputs (UTC vs America/New_York) must NOT produce all-NaN.

        Regression for the bug discovered in session 31 — without date-stripping,
        pct_change() on a tz-mixed DataFrame silently returns all-NaN, which JSON
        encodes as null and crashes the frontend.
        """
        # The synthetic_*_prices fixtures use a tz-naive DatetimeIndex (conftest
        # uses pd.date_range without tz). To really exercise mixed-tz handling,
        # add a tz-aware variant on top.
        btc_tz = synthetic_btc_prices.copy()
        btc_tz.index = btc_tz.index.tz_localize("UTC")
        spy_tz = synthetic_spy_prices.copy()
        spy_tz.index = spy_tz.index.tz_localize("America/New_York")

        self._setup_pair(fake_fetcher, "BTC-USD", btc_tz, "SPY", spy_tz)
        r = client.get(
            "/api/analyze/correlation/rolling",
            params={"symbol_a": "BTC-USD", "symbol_b": "SPY", "period": "2y", "window": 30},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        # Should produce real numbers, not all-NaN
        assert body["data_points"] > 100
        assert body["summary"]["current"] is not None
        assert -1.0 <= body["summary"]["current"] <= 1.0

    def test_same_symbol_returns_perfect_correlation(
        self, client, fake_fetcher, synthetic_btc_prices
    ):
        """Degenerate case: rolling corr of a series with itself is always 1.0."""
        self._setup_pair(fake_fetcher, "BTC-USD", synthetic_btc_prices, "BTC-USD", synthetic_btc_prices)
        r = client.get(
            "/api/analyze/correlation/rolling",
            params={"symbol_a": "BTC-USD", "symbol_b": "BTC-USD", "period": "1y", "window": 30},
        )
        assert r.status_code == 200
        body = r.json()
        # Every point must be ~1.0 (allow tiny floating-point noise)
        for point in body["series"]:
            assert point["value"] == pytest.approx(1.0, abs=1e-9)
        s = body["summary"]
        assert s["current"] == pytest.approx(1.0, abs=1e-9)
        assert s["min"] == pytest.approx(1.0, abs=1e-9)
        assert s["max"] == pytest.approx(1.0, abs=1e-9)

    def test_404_for_unknown_symbol(self, client, fake_fetcher):
        """Unknown symbol → clean 404, not 500 (lesson from session 33)."""
        r = client.get(
            "/api/analyze/correlation/rolling",
            params={"symbol_a": "UNKNOWN-XYZ", "symbol_b": "SPY", "period": "1y", "window": 30},
        )
        assert r.status_code == 404
        body = r.json()
        assert "detail" in body

    def test_window_size_changes_smoothing(
        self, client, fake_fetcher, synthetic_btc_prices, synthetic_spy_prices
    ):
        """A larger window → smoother rolling corr (lower std of the series)."""
        self._setup_pair(fake_fetcher, "BTC-USD", synthetic_btc_prices, "SPY", synthetic_spy_prices)

        r30 = client.get(
            "/api/analyze/correlation/rolling",
            params={"symbol_a": "BTC-USD", "symbol_b": "SPY", "period": "2y", "window": 30},
        ).json()
        r90 = client.get(
            "/api/analyze/correlation/rolling",
            params={"symbol_a": "BTC-USD", "symbol_b": "SPY", "period": "2y", "window": 90},
        ).json()

        # Shorter window = more data points, more variance
        assert r30["data_points"] > r90["data_points"]
        assert r30["summary"]["std"] >= r90["summary"]["std"] - 1e-9

    def test_interpretation_block_present(
        self, client, fake_fetcher, synthetic_btc_prices, synthetic_spy_prices
    ):
        """interpretation must mirror the shape of the static /api/analyze/correlation interp."""
        self._setup_pair(fake_fetcher, "BTC-USD", synthetic_btc_prices, "SPY", synthetic_spy_prices)
        r = client.get(
            "/api/analyze/correlation/rolling",
            params={"symbol_a": "BTC-USD", "symbol_b": "SPY", "period": "1y", "window": 30},
        )
        interp = r.json()["interpretation"]
        for key in ("value", "category", "strength", "description"):
            assert key in interp, f"Missing interpretation key: {key}"
        assert -1.0 <= interp["value"] <= 1.0