"""Tests for backend/metrics/dca.py — Dollar-Cost Averaging simulator."""

from __future__ import annotations

import pandas as pd
import pytest

from metrics.dca import simulate_dca, interpret_dca_result


class TestSimulateDca:
    def test_constant_price_yields_break_even(self):
        """If the price never changes, total return should be 0%."""
        idx = pd.date_range("2024-01-01", periods=12, freq="MS")
        prices = pd.Series([100.0] * 12, index=idx)

        result = simulate_dca(
            prices=prices,
            amount_per_period=100.0,
            frequency="monthly",
        )

        assert result["total_invested"] == pytest.approx(1200.0)
        # avg_cost = 100, final price = 100 → final value = 1200 → return ≈ 0
        assert result["total_return_pct"] == pytest.approx(0.0, abs=1e-9)

    def test_dip_then_recovery_yields_profit(self):
        """DCA through a dip → recovery should yield a positive return when
        the recovery price is above the average cost."""
        idx = pd.date_range("2024-01-01", periods=12, freq="MS")
        # Price dips in the middle then recovers above starting price
        prices = pd.Series(
            [100, 100, 50, 50, 50, 50, 50, 50, 50, 80, 110, 120],
            index=idx,
        )

        result = simulate_dca(prices=prices, amount_per_period=100.0, frequency="monthly")

        # Bought more shares while cheap → average_cost < final price → profit
        assert result["average_cost"] < prices.iloc[-1]
        assert result["final_value"] > result["total_invested"]
        assert result["total_return_pct"] > 0

    def test_amounts_purchase_correct_share_count(self):
        """Each period's purchase = amount / price_at_period."""
        idx = pd.date_range("2024-01-01", periods=4, freq="MS")
        prices = pd.Series([100.0, 200.0, 50.0, 100.0], index=idx)

        result = simulate_dca(prices=prices, amount_per_period=100.0, frequency="monthly")

        shares_per_period = prices.apply(lambda p: 100.0 / p)
        expected_total_units = shares_per_period.sum()
        assert result["total_units"] == pytest.approx(expected_total_units, rel=1e-9)
        # Sanity: average_cost = total_invested / total_units
        assert result["average_cost"] == pytest.approx(
            result["total_invested"] / result["total_units"], rel=1e-9
        )

    def test_raises_on_empty_input(self):
        with pytest.raises(ValueError):
            simulate_dca(
                prices=pd.Series([], dtype=float),
                amount_per_period=100.0,
                frequency="monthly",
            )


class TestInterpretDcaResult:
    def test_interpretation_contains_label_and_description(self):
        idx = pd.date_range("2024-01-01", periods=4, freq="MS")
        result = simulate_dca(
            prices=pd.Series([100.0, 110.0, 120.0, 130.0], index=idx),
            amount_per_period=100.0,
            frequency="monthly",
        )
        interp = interpret_dca_result(result)
        assert "label" in interp
        assert "description" in interp
        assert len(interp["label"]) > 0