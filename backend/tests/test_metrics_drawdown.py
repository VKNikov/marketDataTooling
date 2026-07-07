"""Tests for backend/metrics/drawdown.py — max drawdown and Calmar."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from metrics.drawdown import (
    calculate_max_drawdown,
    calculate_drawdown_series,
    calculate_calmar_ratio,
    get_drawdown_interpretation,
)


class TestCalculateMaxDrawdown:
    """calculate_max_drawdown returns a dict — verify each key."""

    def test_known_v_shape(self):
        """100 → 50 → 75 → 40. Max drawdown = -60% from peak of 100."""
        prices = pd.Series([100.0, 50.0, 75.0, 40.0])
        result = calculate_max_drawdown(prices)
        assert isinstance(result, dict)
        assert result["max_drawdown"] == pytest.approx(-0.60, abs=1e-9)
        assert result["max_drawdown_pct"] == pytest.approx(-60.0, abs=1e-6)
        assert result["in_drawdown"] is True

    def test_monotonic_increase_has_zero_drawdown(self):
        """A series that only goes up has zero drawdown."""
        prices = pd.Series([100.0, 110.0, 120.0, 130.0, 150.0])
        result = calculate_max_drawdown(prices)
        assert result["max_drawdown"] == pytest.approx(0.0, abs=1e-12)
        assert result["in_drawdown"] is False

    def test_returns_dict_with_required_keys(self):
        """Verify the API contract: every key the frontend reads must be present."""
        prices = pd.Series([100.0, 110.0, 120.0, 90.0, 95.0])
        result = calculate_max_drawdown(prices)
        required = {"max_drawdown", "max_drawdown_pct", "peak_date",
                    "trough_date", "current_drawdown", "in_drawdown"}
        assert required.issubset(result.keys())


class TestCalculateDrawdownSeries:
    def test_first_element_is_zero(self, synthetic_btc_prices: pd.Series):
        dd = calculate_drawdown_series(synthetic_btc_prices)
        assert dd.iloc[0] == pytest.approx(0.0, abs=1e-12)

    def test_series_values_never_positive(self, synthetic_btc_prices: pd.Series):
        dd = calculate_drawdown_series(synthetic_btc_prices)
        assert (dd <= 0).all()

    def test_matches_max_drawdown_at_min(self, synthetic_btc_prices: pd.Series):
        """Min of drawdown series should match the max_drawdown scalar."""
        dd = calculate_drawdown_series(synthetic_btc_prices)
        result = calculate_max_drawdown(synthetic_btc_prices)
        assert dd.min() == pytest.approx(result["max_drawdown"], abs=1e-9)


class TestCalculateCalmarRatio:
    """calculate_calmar_ratio(prices, trading_days=252) returns a float."""

    def test_zero_drawdown_returns_zero(self):
        """When there's no drawdown, Calmar is undefined → return 0 by convention."""
        prices = pd.Series([100.0, 110.0, 120.0, 130.0])
        result = calculate_calmar_ratio(prices)
        assert result == 0.0

    def test_positive_calmar_for_real_vol_series(self, synthetic_btc_prices: pd.Series):
        """Calmar = CAGR / |max drawdown|. For a typical BTC series with positive
        CAGR, the Calmar should be a positive number."""
        result = calculate_calmar_ratio(synthetic_btc_prices)
        assert isinstance(result, float)
        # Bound: a sane BTC Calmar over 500 days is somewhere in 0.05–5.0.
        assert 0 < result < 10

    def test_signature_uses_trading_days_not_period_years(self):
        """Regression: signature must use ``trading_days``, not ``period_years``."""
        import inspect
        params = list(inspect.signature(calculate_calmar_ratio).parameters.keys())
        assert "trading_days" in params
        assert "period_years" not in params


class TestGetDrawdownInterpretation:
    """get_drawdown_interpretation returns a dict with category + description."""

    def test_returns_dict(self):
        interp = get_drawdown_interpretation(-0.30)
        assert isinstance(interp, dict)
        assert "category" in interp or "description" in interp

    def test_zero_drawdown_maps_to_a_label(self):
        """0% drawdown should not crash and should give a sensible label."""
        interp = get_drawdown_interpretation(0.0)
        assert isinstance(interp, dict)

    def test_known_inputs(self):
        """Just verify the function doesn't raise on a range of inputs."""
        for dd in [-0.05, -0.15, -0.30, -0.50, -0.70, -0.85]:
            interp = get_drawdown_interpretation(dd)
            assert isinstance(interp, dict)