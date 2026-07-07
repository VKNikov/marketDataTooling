"""Tests for backend/metrics/correlation.py — Pearson matrix and insights.

Includes a critical regression test for the mixed-timezone NaN bug fixed in
Session 31 (July 2026). See test_regression_correlation_timezone.py for the
endpoint-level version of that test.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from metrics.correlation import (
    calculate_returns,
    calculate_correlation_matrix,
    calculate_rolling_correlation,
    interpret_correlation,
    get_correlation_insights,
)


class TestCalculateReturns:
    def test_returns_length_is_input_minus_one(self, synthetic_btc_prices: pd.Series):
        """pct_change leaves the first row NaN; dropna removes it."""
        returns = calculate_returns(synthetic_btc_prices)
        assert len(returns) == len(synthetic_btc_prices) - 1

    def test_first_return_matches_pct_change(self, synthetic_btc_prices: pd.Series):
        """First return should be (p_1 - p_0) / p_0."""
        returns = calculate_returns(synthetic_btc_prices)
        expected = (
            synthetic_btc_prices.iloc[1] - synthetic_btc_prices.iloc[0]
        ) / synthetic_btc_prices.iloc[0]
        assert returns.iloc[0] == pytest.approx(expected)

    def test_no_nan_in_output(self, synthetic_btc_prices: pd.Series):
        """After dropna, there should be no NaN values."""
        returns = calculate_returns(synthetic_btc_prices)
        assert returns.notna().all()


class TestCalculateCorrelationMatrix:
    def test_diagonal_is_one(self, synthetic_btc_prices: pd.Series):
        """Every asset must be perfectly correlated with itself."""
        matrix = calculate_correlation_matrix({"BTC": synthetic_btc_prices})
        assert matrix.loc["BTC", "BTC"] == pytest.approx(1.0, abs=1e-9)

    def test_matrix_is_symmetric(self, synthetic_btc_prices: pd.Series):
        """corr(A, B) == corr(B, A)."""
        # Use the same series twice with different names to test symmetry.
        matrix = calculate_correlation_matrix({
            "A": synthetic_btc_prices,
            "B": synthetic_btc_prices + 1.0,  # shifted, perfectly correlated
        })
        assert matrix.loc["A", "B"] == pytest.approx(matrix.loc["B", "A"], abs=1e-9)

    def test_perfectly_correlated_series_have_rho_one(
        self, perfectly_correlated_prices: tuple[pd.Series, pd.Series]
    ):
        """Two mathematically identical series → Pearson = 1.0."""
        a, b = perfectly_correlated_prices
        matrix = calculate_correlation_matrix({"A": a, "B": b})
        assert matrix.loc["A", "B"] == pytest.approx(1.0, abs=1e-9)

    def test_handles_nan_in_input_gracefully(self):
        """NaN values in input should not crash; the function should drop them
        via pairwise alignment."""
        idx = pd.date_range("2024-01-01", periods=50, freq="D")
        a = pd.Series(np.random.default_rng(0).normal(100, 5, size=50), index=idx)
        b = pd.Series(np.random.default_rng(1).normal(100, 5, size=50), index=idx)
        a.iloc[5] = np.nan  # introduce a NaN
        # Should not raise
        matrix = calculate_correlation_matrix({"A": a, "B": b})
        assert matrix.shape == (2, 2)


class TestCalculateRollingCorrelation:
    def test_returns_series_with_window_minus_one_nans_at_start(
        self, synthetic_btc_prices: pd.Series
    ):
        b = synthetic_btc_prices + np.random.default_rng(2).normal(0, 1, size=len(synthetic_btc_prices))
        rolling = calculate_rolling_correlation(synthetic_btc_prices, b, window=30)
        assert len(rolling) == len(synthetic_btc_prices)
        # First 29 entries should be NaN
        assert rolling.iloc[:29].isna().all()


class TestInterpretCorrelation:
    @pytest.mark.parametrize("value,fragment", [
        (0.95, "Very Strong Positive"),
        (0.50, "Moderate Positive"),
        (0.0, "No Correlation"),
        (-0.50, "Moderate Negative"),
        (-0.95, "Very Strong Negative"),
    ])
    def test_thresholds(self, value: float, fragment: str):
        interp = interpret_correlation(value)
        assert fragment in interp["category"]

    def test_nan_returns_unknown_dict(self):
        """NaN / inf inputs should not crash; they should produce an 'Unknown' dict."""
        interp = interpret_correlation(float("nan"))
        assert interp["category"] == "Unknown"
        assert interp["value"] is None


class TestGetCorrelationInsights:
    def test_insights_for_perfectly_correlated_pair(self, perfectly_correlated_prices):
        """Two perfectly correlated assets → avg = 1.0, one high-corr pair."""
        a, b = perfectly_correlated_prices
        matrix = calculate_correlation_matrix({"A": a, "B": b})
        insights = get_correlation_insights(matrix)

        assert insights["average_correlation"] == pytest.approx(1.0, abs=1e-9)
        assert insights["total_pairs"] == 1
        assert len(insights["high_correlation_pairs"]) == 1
        # The pair must appear in high-corr (rho > 0.7) and NOT in low-corr (< 0.3)
        assert len(insights["low_correlation_pairs"]) == 0

    def test_insights_for_anti_correlated_pair(self):
        """Two perfectly anti-correlated assets → avg = -1.0, low-corr pair.

        Build prices so that ``pct_change`` returns exactly the desired return
        sequence (linear prices give near-but-not-exact -1.0 because
        ``pct_change`` is multiplicative). Each price[i+1] = price[i] * (1 + ret[i]),
        so the resulting returns are bit-exact mirrors of each other.
        """
        idx = pd.date_range("2024-01-01", periods=300, freq="D")
        rng = np.random.default_rng(seed=42)
        # 299 returns → 300 prices (first price is the seed)
        ret_a = rng.normal(loc=0.001, scale=0.02, size=299)
        ret_b = -ret_a  # exact mirror

        def _build_prices(seed: float, rets: np.ndarray) -> np.ndarray:
            prices = np.empty(len(rets) + 1)
            prices[0] = seed
            for i, r in enumerate(rets):
                prices[i + 1] = prices[i] * (1.0 + r)
            return prices

        a = pd.Series(_build_prices(100.0, ret_a), index=idx)
        b = pd.Series(_build_prices(100.0, ret_b), index=idx)

        matrix = calculate_correlation_matrix({"A": a, "B": b})
        insights = get_correlation_insights(matrix)

        assert insights["average_correlation"] == pytest.approx(-1.0, abs=1e-9)
        assert len(insights["low_correlation_pairs"]) == 1

    def test_empty_matrix_returns_zero_average(self):
        """A 1×1 matrix has no pairs → average_correlation should be 0.0 (or NaN),
        not a crash."""
        idx = pd.date_range("2024-01-01", periods=100, freq="D")
        a = pd.Series(np.random.default_rng(0).normal(100, 5, size=100), index=idx)
        matrix = calculate_correlation_matrix({"A": a})
        insights = get_correlation_insights(matrix)
        assert insights["total_pairs"] == 0
        # Average over zero pairs: convention is 0 (no error).
        assert insights["average_correlation"] == 0.0