"""Tests for backend/metrics/stock_valuation.py — Buffett Indicator (Phase 11).

The Buffett Indicator is the ratio (US non-financial corporate equities market
cap) / (US GDP) × 100. Numerator comes from FRED NCBEILQ027S (in **Millions**
of USD per its metadata — divide by 1000 to get Billions).

These tests verify the regime classification and the unit-conversion logic
without touching the network. The actual FRED call is exercised in
test_regression_fred_units.py.

CONTRACT (verified 2026-07-06 against live `/api/macro/buffett-indicator`):
  * REGIME_THRESHOLDS = list of 5-tuples
        (lo, hi, category_key, human_label, color_class)
  * classify_regime(pct) -> {"category", "label", "color"}
  * compute_buffett_indicator(period) -> {
        "as_of", "latest": {"buffett_pct", "equity_mcap_usd_b", "gdp_usd_b"},
        "regime": {"category", "label", "color"},
        "percentile_rank", "history_summary", "regime_thresholds",
        "data_points", "window_points", "window_period",
        "series": [{date, buffett_pct, equity_mcap_usd_b, gdp_usd_b}, ...],
        "interpretation", "methodology"
    }
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from metrics.stock_valuation import (
    REGIME_THRESHOLDS,
    classify_regime,
    compute_buffett_indicator,
)


# ---------------------------------------------------------------------------
# Regime thresholds
# ---------------------------------------------------------------------------
EXPECTED_KEYS = {
    "deep_value",
    "undervalued",
    "fair_value_low",
    "fair_value_high",
    "modestly_overvalued",
    "significantly_overvalued",
    "extreme_overvalued",
}


class TestRegimeThresholds:
    def test_thresholds_are_sorted_ascending_by_upper_bound(self):
        """Each bucket's upper bound must be < the next bucket's upper bound."""
        uppers = [t[1] for t in REGIME_THRESHOLDS]
        assert uppers == sorted(uppers)

    def test_lowest_bound_is_zero(self):
        assert REGIME_THRESHOLDS[0][0] == 0.0

    def test_highest_bound_is_infinite(self):
        """The final bucket (extreme_overvalued) must be open-ended so any
        reading > 200% still classifies."""
        assert REGIME_THRESHOLDS[-1][1] == math.inf

    def test_all_seven_buckets_present(self):
        """We deliberately use 7 buckets; verify they're all there."""
        keys = {t[2] for t in REGIME_THRESHOLDS}
        assert keys == EXPECTED_KEYS

    def test_no_overlapping_buckets(self):
        """Each [lo, hi) range must be disjoint."""
        for i in range(len(REGIME_THRESHOLDS) - 1):
            lo_i, hi_i, *_ = REGIME_THRESHOLDS[i]
            lo_next, *_ = REGIME_THRESHOLDS[i + 1]
            assert hi_i == lo_next, (
                f"Bucket {i} upper {hi_i} doesn't chain to bucket {i+1} lower {lo_next}"
            )


# ---------------------------------------------------------------------------
# classify_regime
# ---------------------------------------------------------------------------
class TestClassifyRegime:
    """Tests for the 7-bucket regime classifier (pure function)."""

    @pytest.mark.parametrize("value,expected_category", [
        (40.0,  "deep_value"),
        (60.0,  "undervalued"),
        (85.0,  "fair_value_low"),
        (110.0, "fair_value_high"),
        (135.0, "modestly_overvalued"),
        (175.0, "significantly_overvalued"),
        (250.0, "extreme_overvalued"),
    ])
    def test_known_inputs_map_to_correct_buckets(self, value: float, expected_category: str):
        result = classify_regime(value)
        assert result["category"] == expected_category
        assert "label" in result and result["label"]
        assert "color" in result and result["color"]

    @pytest.mark.parametrize("value,expected_category", [
        (49.99,  "deep_value"),
        (50.0,   "undervalued"),
        (74.99,  "undervalued"),
        (75.0,   "fair_value_low"),
        (99.99,  "fair_value_low"),
        (100.0,  "fair_value_high"),
        (124.99, "fair_value_high"),
        (125.0,  "modestly_overvalued"),
        (149.99, "modestly_overvalued"),
        (150.0,  "significantly_overvalued"),
        (199.99, "significantly_overvalued"),
        (200.0,  "extreme_overvalued"),
        (1000.0, "extreme_overvalued"),
    ])
    def test_boundary_values(self, value: float, expected_category: str):
        """Values at the boundary belong to the UPPER bucket
        (lo <= pct < hi means the threshold is inclusive on the lower side)."""
        result = classify_regime(value)
        assert result["category"] == expected_category

    def test_negative_value_returns_unknown(self):
        """Defensive: negative readings shouldn't crash."""
        result = classify_regime(-5.0)
        assert result["category"] == "unknown"


# ---------------------------------------------------------------------------
# compute_buffett_indicator — pure-function tests via monkeypatched fetcher
# ---------------------------------------------------------------------------
class TestComputeBuffettIndicator:
    """End-to-end test of compute_buffett_indicator with a stubbed FRED layer."""

    def _make_aligned_quarterly(self, mcap_millions: float, gdp_billions: float, n: int = 24):
        """Build two FRED-style quarterly Series that share an index.

        IMPORTANT unit conventions (must match what compute_buffett_indicator does):
          * mcap_millions : raw value as FRED publishes NCBEILQ027S, in USD millions
                            (US ~$70T total = 70,000,000 in this unit)
          * gdp_billions  : raw value as FRED publishes GDP, in USD billions
                            (US ~$30T = 30,000 in this unit)
          * ratio = (mcap_millions / 1000) / gdp_billions * 100  -> percent
        """
        idx = pd.date_range("2020-01-01", periods=n, freq="QS")
        mcap = pd.Series(np.linspace(mcap_millions * 0.5, mcap_millions, n), index=idx, name="NCBEILQ027S")
        gdp = pd.Series(np.linspace(gdp_billions * 0.95, gdp_billions, n), index=idx, name="GDP")
        return mcap, gdp

    @pytest.mark.asyncio
    async def test_units_conversion_millions_to_billions(self, monkeypatch):
        """NCBEILQ027S is in MILLIONS of USD per FRED metadata.

        If we forget the /1000 conversion, the ratio will be 1000x too large
        (e.g. 220,000% instead of 220%). Verify that compute_buffett_indicator
        does the conversion correctly.

        Realistic 2025 US numbers (~$70T mcap, ~$30T GDP -> ratio ~233%):
          mcap_millions = 70_000_000  ($70T)
          gdp_billions  = 30_000      ($30T)
          ratio         = (70_000_000 / 1000) / 30_000 * 100
                        = 70_000 / 30_000 * 100 = 233.33%
        """
        from metrics import stock_valuation

        mcap, gdp = self._make_aligned_quarterly(mcap_millions=70_000_000, gdp_billions=30_000)

        async def fake_ensure(indicator: str, fetcher):
            if "NCBEILQ" in indicator:
                return pd.DataFrame({indicator: mcap.values}, index=mcap.index)
            if indicator == "GDP":
                return pd.DataFrame({indicator: gdp.values}, index=gdp.index)
            raise ValueError(f"unexpected indicator {indicator!r}")

        monkeypatch.setattr(stock_valuation, "_ensure_macro", fake_ensure)

        result = await compute_buffett_indicator(period="20y")
        # ~233% expected, NOT ~233,000% (which would mean we forgot /1000)
        assert 200 < result["latest"]["buffett_pct"] < 250
        assert result["latest"]["buffett_pct"] < 1000, "Forgot the M->B conversion!"

        # equity_mcap_usd_b must be in BILLIONS (~70,000), not millions (~70M)
        assert 50_000 < result["latest"]["equity_mcap_usd_b"] < 100_000
        # gdp_usd_b must be in billions as FRED publishes it (~30,000)
        assert 20_000 < result["latest"]["gdp_usd_b"] < 50_000

    @pytest.mark.asyncio
    async def test_latest_reflects_most_recent_quarter(self, monkeypatch):
        """The 'latest' reading should reflect the most recent quarter, not
        the oldest."""
        from metrics import stock_valuation

        # ~80T mcap, ~30T GDP -> ratio ~267%
        mcap, gdp = self._make_aligned_quarterly(mcap_millions=80_000_000, gdp_billions=30_000)
        # Bump the last quarter's market cap by 30%
        mcap.iloc[-1] = mcap.iloc[-1] * 1.30

        async def fake_ensure(indicator: str, fetcher):
            if "NCBEILQ" in indicator:
                return pd.DataFrame({indicator: mcap.values}, index=mcap.index)
            return pd.DataFrame({indicator: gdp.values}, index=gdp.index)

        monkeypatch.setattr(stock_valuation, "_ensure_macro", fake_ensure)
        result = await compute_buffett_indicator(period="20y")

        # The most recent quarter's mcap is ~30% above the mean -> ratio
        # should be ~267% * 1.30 ~ 347% (extreme_overvalued).
        assert result["latest"]["buffett_pct"] > 300.0
        assert result["regime"]["category"] == "extreme_overvalued"

    @pytest.mark.asyncio
    async def test_extreme_overvalued_classification(self, monkeypatch):
        """A ratio > 200% should classify as 'extreme_overvalued'."""
        from metrics import stock_valuation

        # ~70T mcap, ~30T GDP -> ratio ~233%
        mcap, gdp = self._make_aligned_quarterly(mcap_millions=70_000_000, gdp_billions=30_000)

        async def fake_ensure(indicator: str, fetcher):
            if "NCBEILQ" in indicator:
                return pd.DataFrame({indicator: mcap.values}, index=mcap.index)
            return pd.DataFrame({indicator: gdp.values}, index=gdp.index)

        monkeypatch.setattr(stock_valuation, "_ensure_macro", fake_ensure)
        result = await compute_buffett_indicator(period="20y")

        assert result["regime"]["category"] == "extreme_overvalued"
        assert result["regime"]["color"] == "red"
        assert "bubble" in result["regime"]["label"].lower() or "extreme" in result["regime"]["label"].lower()

    @pytest.mark.asyncio
    async def test_response_shape_matches_contract(self, monkeypatch):
        """Verify the response shape matches the documented contract."""
        from metrics import stock_valuation

        mcap, gdp = self._make_aligned_quarterly(mcap_millions=60_000_000, gdp_billions=30_000)

        async def fake_ensure(indicator: str, fetcher):
            if "NCBEILQ" in indicator:
                return pd.DataFrame({indicator: mcap.values}, index=mcap.index)
            return pd.DataFrame({indicator: gdp.values}, index=gdp.index)

        monkeypatch.setattr(stock_valuation, "_ensure_macro", fake_ensure)
        result = await compute_buffett_indicator(period="20y")

        # Top-level keys
        for k in (
            "as_of", "latest", "regime", "percentile_rank",
            "history_summary", "regime_thresholds", "data_points",
            "window_points", "window_period", "series",
            "interpretation", "methodology",
        ):
            assert k in result, f"Missing key: {k}"

        # latest keys
        for k in ("buffett_pct", "equity_mcap_usd_b", "gdp_usd_b"):
            assert k in result["latest"], f"Missing latest.{k}"

        # regime keys
        for k in ("category", "label", "color"):
            assert k in result["regime"], f"Missing regime.{k}"

        # regime_thresholds is the API-facing 5-tuples serialised as dicts
        assert isinstance(result["regime_thresholds"], list)
        assert len(result["regime_thresholds"]) == 7
        for t in result["regime_thresholds"]:
            for k in ("min_pct", "max_pct", "category", "label", "color"):
                assert k in t, f"Missing regime_thresholds.{k}"

        # series entries
        assert isinstance(result["series"], list)
        if result["series"]:
            s0 = result["series"][0]
            for k in ("date", "buffett_pct", "equity_mcap_usd_b", "gdp_usd_b"):
                assert k in s0, f"Missing series[0].{k}"

    @pytest.mark.asyncio
    async def test_period_5y_uses_smaller_window(self, monkeypatch):
        """A 5y period should produce fewer series points than 20y."""
        from metrics import stock_valuation

        # Build a 30-year quarterly history so all windows have data
        # mcap grows from $20T -> $60T; gdp from $8T -> $30T (realistic 1995-2025)
        idx = pd.date_range("1995-01-01", periods=120, freq="QS")
        mcap = pd.Series(np.linspace(20_000_000, 60_000_000, 120), index=idx, name="NCBEILQ027S")
        gdp = pd.Series(np.linspace(8_000, 30_000, 120), index=idx, name="GDP")

        async def fake_ensure(indicator: str, fetcher):
            if "NCBEILQ" in indicator:
                return pd.DataFrame({indicator: mcap.values}, index=mcap.index)
            return pd.DataFrame({indicator: gdp.values}, index=gdp.index)

        monkeypatch.setattr(stock_valuation, "_ensure_macro", fake_ensure)

        r5  = await compute_buffett_indicator(period="5y")
        r20 = await compute_buffett_indicator(period="20y")

        assert r5["window_points"]  < r20["window_points"]
        assert r5["window_period"]  == "5y"
        assert r20["window_period"] == "20y"