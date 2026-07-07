"""Tests for backend/metrics/var.py — Value at Risk and Conditional VaR."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from metrics.var import (
    calculate_var,
    calculate_cvar,
    calculate_var_bands,
    get_var_interpretation,
)


class TestCalculateVar:
    def test_returns_negative_for_positive_vol_series(self, synthetic_btc_prices: pd.Series):
        """VaR at 95% on a positive-vol series should be a negative number
        (it represents a loss)."""
        result = calculate_var(synthetic_btc_prices, confidence=0.95)
        var = result["var"] if isinstance(result, dict) else result
        assert var < 0

    def test_higher_confidence_gives_worse_var(self, synthetic_btc_prices: pd.Series):
        """99% VaR is a worse (more negative) number than 95% VaR."""
        var_95 = calculate_var(synthetic_btc_prices, confidence=0.95)["var"]
        var_99 = calculate_var(synthetic_btc_prices, confidence=0.99)["var"]
        assert var_99 < var_95

    def test_constant_returns_give_zero_var(self):
        """A perfectly constant return series has VaR of exactly 0."""
        prices = pd.Series([100.0] * 100)
        result = calculate_var(prices, confidence=0.95)
        var = result["var"] if isinstance(result, dict) else result
        assert var == pytest.approx(0.0, abs=1e-12)


class TestCalculateCvar:
    def test_cvar_worse_than_var(self, synthetic_btc_prices: pd.Series):
        """Conditional VaR (expected shortfall) must be ≤ VaR at the same confidence."""
        var = calculate_var(synthetic_btc_prices, confidence=0.95)["var"]
        cvar = calculate_cvar(synthetic_btc_prices, confidence=0.95)["cvar"]
        assert cvar <= var

    def test_cvar_negative_for_real_vol_series(self, synthetic_btc_prices: pd.Series):
        cvar = calculate_cvar(synthetic_btc_prices, confidence=0.95)["cvar"]
        assert cvar < 0


class TestCalculateVarBands:
    def test_bands_shape_matches_input(self, synthetic_btc_prices: pd.Series):
        """Output should be a DataFrame with same index as input prices."""
        bands = calculate_var_bands(synthetic_btc_prices, confidence=0.95)
        assert len(bands) == len(synthetic_btc_prices)

    def test_bands_columns_present(self, synthetic_btc_prices: pd.Series):
        """Output must contain the standard VaR band columns."""
        bands = calculate_var_bands(synthetic_btc_prices, confidence=0.95)
        expected = {"lower_95", "upper_95", "var_95"}
        assert expected.issubset(set(bands.columns))


class TestGetVarInterpretation:
    @pytest.mark.parametrize("var_pct,fragment", [
        (-0.005, "minimal"),
        (-0.02, "moderate"),
        (-0.05, "significant"),
        (-0.10, "extreme"),
    ])
    def test_thresholds_map_to_buckets(self, var_pct: float, fragment: str):
        interp = get_var_interpretation(var_pct)
        full = (
            interp.get("label", "") + " " + interp.get("description", "")
        ).lower()
        assert fragment in full