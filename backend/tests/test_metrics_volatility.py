"""Tests for backend/metrics/volatility.py — pure volatility calculations."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from metrics.volatility import (
    calculate_volatility,
    calculate_rolling_volatility,
    get_volatility_interpretation,
)


class TestCalculateVolatility:
    """Tests for the calculate_volatility function."""

    def test_constant_prices_have_zero_volatility(self):
        """A perfectly flat price series has zero daily returns and thus zero volatility."""
        prices = pd.Series([100.0] * 100)
        assert calculate_volatility(prices) == pytest.approx(0.0, abs=1e-12)

    def test_annualisation_factor_scales_with_sqrt_time(self):
        """Annualised vol should scale by sqrt(trading_days / 252).

        For a fixed set of daily returns, doubling trading_days must multiply
        volatility by sqrt(2).
        """
        rng = np.random.default_rng(seed=42)
        returns = rng.normal(loc=0.0, scale=0.01, size=500)
        prices = 100.0 * np.exp(np.cumsum(returns))
        s = pd.Series(prices)

        vol_252 = calculate_volatility(s, trading_days=252)
        vol_504 = calculate_volatility(s, trading_days=504)
        assert vol_504 == pytest.approx(vol_252 * np.sqrt(2.0), rel=1e-6)

    def test_unannualised_returns_daily_std(self):
        """annualize=False should return plain daily std (no scaling)."""
        rng = np.random.default_rng(seed=42)
        returns = rng.normal(loc=0.0, scale=0.01, size=300)
        prices = 100.0 * np.exp(np.cumsum(returns))
        s = pd.Series(prices)
        expected = s.pct_change(fill_method=None).dropna().std()
        assert calculate_volatility(s, annualize=False) == pytest.approx(expected)

    def test_raises_on_empty_input(self):
        """An empty Series should raise ValueError, not silently return NaN."""
        with pytest.raises(ValueError, match="Not enough data"):
            calculate_volatility(pd.Series([], dtype=float))

    def test_raises_on_single_value(self):
        """A single price has zero returns — should still raise (insufficient data)."""
        with pytest.raises(ValueError, match="Not enough data"):
            calculate_volatility(pd.Series([100.0]))

    @pytest.mark.parametrize("trading_days", [252, 365])
    def test_trading_days_kwarg_is_respected(self, trading_days):
        """Explicit trading_days kwarg should change the annualisation factor."""
        rng = np.random.default_rng(seed=42)
        returns = rng.normal(loc=0.0, scale=0.01, size=300)
        prices = 100.0 * np.exp(np.cumsum(returns))
        s = pd.Series(prices)
        vol = calculate_volatility(s, trading_days=trading_days)
        # Manual verification: daily_std * sqrt(trading_days)
        daily_std = s.pct_change(fill_method=None).dropna().std()
        assert vol == pytest.approx(daily_std * np.sqrt(trading_days), rel=1e-9)


class TestCalculateRollingVolatility:
    """Tests for calculate_rolling_volatility."""

    def test_returns_same_length_series(self, synthetic_btc_prices: pd.Series):
        """Rolling output must have one entry per input price (NaN-padded at the start)."""
        result = calculate_rolling_volatility(synthetic_btc_prices, window=30)
        assert len(result) == len(synthetic_btc_prices)
        # First 29 entries should be NaN (window not full yet)
        assert result.iloc[:29].isna().all()
        # 30th onwards should be finite
        assert result.iloc[30:].notna().all()

    def test_window_parameter_affects_smoothness(self, synthetic_btc_prices: pd.Series):
        """Larger windows → smoother (lower std of the rolling vol series)."""
        small = calculate_rolling_volatility(synthetic_btc_prices, window=10).dropna()
        big = calculate_rolling_volatility(synthetic_btc_prices, window=100).dropna()
        assert small.std() > big.std()

    def test_annualise_false_returns_daily_vol(self, synthetic_btc_prices: pd.Series):
        """annualize=False should produce values in the daily-std range, not annualised."""
        daily_vol = calculate_rolling_volatility(
            synthetic_btc_prices, window=30, annualize=False
        ).dropna()
        # Daily BTC vol is typically 0.02-0.05 — annualised would be ~0.4-0.8.
        assert daily_vol.max() < 0.20


class TestGetVolatilityInterpretation:
    """Tests for the human-readable interpretation strings."""

    @pytest.mark.parametrize("vol,label_fragment", [
        (0.10, "Low"),
        (0.20, "Moderate"),
        (0.40, "High"),
        (0.80, "Extreme"),
    ])
    def test_known_thresholds_map_to_expected_labels(self, vol: float, label_fragment: str):
        """Each bucket label must be reachable from a known input."""
        interp = get_volatility_interpretation(vol)
        assert label_fragment in interp["label"]

    def test_negative_input_treated_as_extreme_low(self):
        """Negative volatility should not happen in real data, but the function
        should still return a sensible string (not raise)."""
        interp = get_volatility_interpretation(-0.5)
        assert "label" in interp
        assert "description" in interp