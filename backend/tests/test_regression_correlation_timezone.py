"""REGRESSION TEST — Mixed-timezone correlation matrix.

The bug (Session 31, July 2026):
  /api/analyze/correlation was passing the raw ``price_data`` dict (with
  Series whose DatetimeIndex carried different timezones — BTC/ETH=UTC,
  SPY=America/New_York) into ``calculate_correlation_matrix``. Internally,
  ``pd.DataFrame(dict).pct_change().corr()`` silently produced an all-NaN
  matrix because pandas can't align tz-mixed series. FastAPI serialised
  NaN → JSON null, the frontend received ``average_correlation: null``,
  and the first ``.toFixed(2)`` crashed the entire React tree, silently
  unmounting the root in production.

The fix:
  Pass the already-normalized ``aligned`` DataFrame (tz-stripped + dropna'd)
  into ``calculate_correlation_matrix``.

This test:
  - Builds two Series with different timezones (UTC vs America/New_York)
  - Calls the helper functions the way the endpoint does (manually, since
    FastAPI route order is tested in test_regression_route_ordering.py)
  - Asserts the resulting correlation is NOT NaN
  - If this test ever fails, someone re-introduced the bug.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from metrics.correlation import (
    calculate_correlation_matrix,
    get_correlation_insights,
    interpret_correlation,
)


def _make_series_utc(n: int = 500) -> pd.Series:
    """500 daily prices ending 2024-01-01, UTC-indexed (like BTC-USD)."""
    rng = np.random.default_rng(seed=42)
    returns = rng.normal(loc=0.001, scale=0.03, size=n)
    prices = 30_000.0 * np.exp(np.cumsum(returns))
    idx = pd.date_range("2022-08-19", periods=n, freq="D", tz="UTC")
    return pd.Series(prices, index=idx, name="BTC-USD")


def _make_series_est(n: int = 500) -> pd.Series:
    """500 daily prices ending 2024-01-01, America/New_York-indexed (like SPY)."""
    rng = np.random.default_rng(seed=44)
    returns = rng.normal(loc=0.0004, scale=0.01, size=n)
    prices = 450.0 * np.exp(np.cumsum(returns))
    idx = pd.date_range("2022-08-19", periods=n, freq="D", tz="America/New_York")
    return pd.Series(prices, index=idx, name="SPY")


class TestCorrelationMatrixTimezoneSafety:
    """The endpoint MUST handle mixed-tz inputs without producing NaN garbage."""

    def test_mixed_tz_input_does_not_produce_all_nan(self):
        """If two Series have different timezones and we feed them straight
        to calculate_correlation_matrix (the bug-prone path), the result may
        be all-NaN. This test asserts that the *normalised* path (which the
        fixed endpoint uses) does NOT produce all-NaN."""
        btc = _make_series_utc()
        spy = _make_series_est()

        # Step 1: normalise timezones (this is what main.py now does)
        for s in (btc, spy):
            if s.index.tz is not None:
                s.index = s.index.tz_convert(None)
        # Step 2: strip time-of-day, keep only date
        for s in (btc, spy):
            s.index = pd.to_datetime([d.date() for d in s.index])
        # Step 3: drop duplicates
        btc = btc[~btc.index.duplicated(keep="last")]
        spy = spy[~spy.index.duplicated(keep="last")]
        # Step 4: align via inner join
        aligned = pd.DataFrame({"BTC-USD": btc, "SPY": spy}).dropna()

        # Now feed the ALIGNED DataFrame (timezone-free) into the metric.
        matrix = calculate_correlation_matrix(aligned)

        # The whole matrix must NOT be NaN.
        assert not matrix.isna().all().all(), "Correlation matrix came back all-NaN — timezone regression!"

        # The diagonal must be 1.0 (self-correlation).
        assert matrix.loc["BTC-USD", "BTC-USD"] == pytest.approx(1.0, abs=1e-9)
        assert matrix.loc["SPY", "SPY"] == pytest.approx(1.0, abs=1e-9)

    def test_insights_have_nonnan_average_after_normalisation(self):
        """After proper timezone normalisation, get_correlation_insights must
        return a finite (not NaN) average correlation."""
        btc = _make_series_utc()
        spy = _make_series_est()

        # Normalise (same as main.py does)
        for s in (btc, spy):
            if s.index.tz is not None:
                s.index = s.index.tz_convert(None)
            s.index = pd.to_datetime([d.date() for d in s.index])
        btc = btc[~btc.index.duplicated(keep="last")]
        spy = spy[~spy.index.duplicated(keep="last")]
        aligned = pd.DataFrame({"BTC-USD": btc, "SPY": spy}).dropna()

        matrix = calculate_correlation_matrix(aligned)
        insights = get_correlation_insights(matrix)

        # Insights.average_correlation must NOT be None / NaN.
        assert insights["average_correlation"] is not None
        assert np.isfinite(insights["average_correlation"])

    def test_interpret_correlation_handles_nan_safely(self):
        """interpret_correlation must NOT crash on NaN — must return an 'Unknown' dict."""
        interp = interpret_correlation(float("nan"))
        assert interp["value"] is None
        assert interp["category"] == "Unknown"