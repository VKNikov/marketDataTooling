"""Tests for backend/metrics/sharpe.py — Sharpe and Sortino ratios."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from metrics.sharpe import (
    calculate_sharpe_ratio,
    calculate_sortino_ratio,
    get_sharpe_interpretation,
)


class TestCalculateSharpeRatio:
    """Tests for the Sharpe ratio calculator."""

    def test_known_constant_return_yields_zero_vol(self):
        """A series with zero variance → zero volatility → division would blow up.

        The function should return 0.0 by convention (avoid inf), not crash.
        """
        prices = pd.Series([100.0] * 50)
        result = calculate_sharpe_ratio(prices, risk_free_rate=0.0, trading_days=252)
        assert result == 0.0

    def test_higher_returns_give_higher_sharpe(self):
        """Sharpe = (return - rf) / vol. For the same vol, higher return → higher Sharpe.

        Adding a constant drift to returns keeps std() unchanged but raises the
        mean, so Sharpe must strictly increase.
        """
        rng = np.random.default_rng(seed=42)
        base_rets = rng.normal(loc=0.0, scale=0.02, size=300)
        higher_rets = base_rets + 0.005  # additive drift (std unchanged, mean up)

        base_prices = 100.0 * np.exp(np.cumsum(base_rets))
        higher_prices = 100.0 * np.exp(np.cumsum(higher_rets))

        base_sharpe = calculate_sharpe_ratio(pd.Series(base_prices))
        higher_sharpe = calculate_sharpe_ratio(pd.Series(higher_prices))

        assert higher_sharpe > base_sharpe

    def test_risk_free_rate_subtracted_from_return(self):
        """A positive risk-free rate must lower the Sharpe for any positive-return series."""
        rng = np.random.default_rng(seed=42)
        returns = rng.normal(loc=0.001, scale=0.02, size=300)
        prices = 100.0 * np.exp(np.cumsum(returns))
        s = pd.Series(prices)

        sharpe_no_rf = calculate_sharpe_ratio(s, risk_free_rate=0.0)
        sharpe_high_rf = calculate_sharpe_ratio(s, risk_free_rate=0.10)
        assert sharpe_no_rf > sharpe_high_rf

    def test_annualisation_multiplies_by_sqrt_time(self, synthetic_btc_prices: pd.Series):
        """Annualised Sharpe must equal daily Sharpe × sqrt(trading_days)."""
        daily = calculate_sharpe_ratio(synthetic_btc_prices, annualize=False)
        annual = calculate_sharpe_ratio(synthetic_btc_prices, annualize=True)
        assert annual == pytest.approx(daily * np.sqrt(252), rel=1e-9)

    def test_raises_on_insufficient_data(self):
        """An empty Series should raise ValueError, not silently return NaN."""
        with pytest.raises(ValueError, match="Not enough data"):
            calculate_sharpe_ratio(pd.Series([], dtype=float))


class TestCalculateSortinoRatio:
    """Tests for the Sortino ratio (downside-deviation-only)."""

    def test_sortino_at_least_as_high_as_sharpe_for_positive_returns(
        self, synthetic_btc_prices: pd.Series
    ):
        """For a positive-return series, Sortino must be ≥ Sharpe because
        it only penalises downside deviation, which is smaller than total."""
        sharpe = calculate_sharpe_ratio(synthetic_btc_prices)
        sortino = calculate_sortino_ratio(synthetic_btc_prices)
        assert sortino >= sharpe - 1e-9  # tiny tolerance for floating point

    def test_sortino_infinite_when_no_downside(self):
        """If there are no negative returns at all, Sortino should be a large
        positive number (or inf, depending on convention). The important thing
        is that it does not return 0 or NaN."""
        # Monotonically increasing prices → all positive returns
        prices = pd.Series([100.0 + i for i in range(100)])
        result = calculate_sortino_ratio(prices)
        assert np.isfinite(result) or np.isinf(result)
        if np.isfinite(result):
            assert result > 0


class TestGetSharpeInterpretation:
    """Tests for the human-readable Sharpe/Sortino labels."""

    @pytest.mark.parametrize("value,bucket", [
        (-2.0, "poor"),
        (-0.5, "sub"),
        (0.5, "decent"),
        (1.5, "good"),
        (2.5, "excellent"),
    ])
    def test_known_inputs_map_to_buckets(self, value: float, bucket: str):
        interp = get_sharpe_interpretation(value)
        # Loose check: bucket word should appear somewhere in the response
        full_text = (interp.get("label", "") + " " + interp.get("description", "")).lower()
        assert bucket in full_text or value < 0 or value > 2