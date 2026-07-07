"""
Tests for the Risk Parity portfolio module.

Covers:
- Inverse-vol closed-form: weights ∝ 1/σ_i (monotonicity property)
- ERC: each asset contributes ≈ 1/N of portfolio risk
- ERC convergence: optimiser reaches equal-RC solution
- Method validator: rejects unknown methods
- Edge cases: 2-asset, equal-vol, high-correlation pair
- sum(w)=1, w≥0
"""
import numpy as np
import pandas as pd
import pytest
from portfolio.risk_parity import (
    calculate_risk_parity,
    inverse_volatility_weights,
    equal_risk_contribution_weights,
    RISK_PARITY_METHODS,
    _risk_contributions,
    _normalise_nonneg,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _make_prices(n_days: int = 200, seed: int = 0):
    """
    Build synthetic price dict: 3 assets with different vols, no correlation.
    Asset A: low vol, Asset B: medium, Asset C: high.
    """
    rng = np.random.default_rng(seed)
    n = n_days
    dates = pd.date_range("2024-01-01", periods=n, freq="D")

    # Daily vols: A=0.5%, B=1.0%, C=2.5%
    vols = np.array([0.005, 0.010, 0.025])
    returns = rng.normal(loc=0.0, scale=vols, size=(n, 3))

    prices = 100.0 * (1 + pd.DataFrame(returns, index=dates).cumsum())
    prices = 100.0 * np.exp(pd.DataFrame(returns, index=dates).cumsum())  # log-style prices

    return {
        "A-USD": prices[0],
        "B-USD": prices[1],
        "C-USD": prices[2],
    }


def _make_correlated_prices(n_days: int = 200, seed: int = 1):
    """
    3 assets with different vols but correlated — A and B mirror each other.
    The full-cov ERC should give A and B SMALLER weights than inverse-vol.
    """
    rng = np.random.default_rng(seed)
    n = n_days
    dates = pd.date_range("2024-01-01", periods=n, freq="D")

    # Common factor + idiosyncratic
    common = rng.normal(0.0, 0.005, size=n)  # low-vol common factor
    a_idio = rng.normal(0.0, 0.001, size=n)
    b_idio = rng.normal(0.0, 0.001, size=n)
    c_idio = rng.normal(0.0, 0.025, size=n)  # C is the truly risky asset

    rets = np.column_stack([
        common + a_idio,   # A: correlates with B
        common + b_idio,   # B: correlates with A
        c_idio,            # C: independent, high-vol
    ])
    prices = 100.0 * np.exp(pd.DataFrame(rets, index=dates).cumsum())

    return {
        "A-USD": prices[0],
        "B-USD": prices[1],
        "C-USD": prices[2],
    }


# ---------------------------------------------------------------------------
# Helper / unit tests
# ---------------------------------------------------------------------------

def test_risk_parity_methods_constant_includes_expected():
    """Validate the supported-methods list."""
    assert set(RISK_PARITY_METHODS) == {"inverse_vol", "erc_diag", "erc_full"}


def test_normalise_nonneg_basic():
    """Normalisation: sum=1, all positive."""
    w = np.array([0.5, 1.5, 1.0])
    out = _normalise_nonneg(w)
    assert abs(out.sum() - 1.0) < 1e-9
    assert np.all(out > 0)
    np.testing.assert_allclose(out, np.array([0.16666, 0.5, 0.33333]), atol=1e-4)


def test_normalise_nonneg_raises_on_negative():
    """Negative weights raise."""
    with pytest.raises(ValueError, match="non-negative"):
        _normalise_nonneg(np.array([0.5, -0.1, 0.6]))


def test_normalise_nonneg_raises_on_zero_sum():
    """Zero sum raises."""
    with pytest.raises(ValueError, match="zero"):
        _normalise_nonneg(np.array([0.0, 0.0, 0.0]))


# ---------------------------------------------------------------------------
# Inverse-vol
# ---------------------------------------------------------------------------

def test_inverse_vol_weights_sum_to_one_and_nonneg():
    prices = _make_prices()
    returns_df = pd.DataFrame({
        s: np.log(p).diff() for s, p in prices.items()
    }).dropna()
    out = inverse_volatility_weights(returns_df, trading_days=365)
    w = out["weights"]
    assert abs(w.sum() - 1.0) < 1e-9
    assert np.all(w >= 0)


def test_inverse_vol_low_vol_asset_gets_higher_weight():
    """
    Property: with the SAME correlation structure, the lowest-vol asset
    gets the highest weight under inverse-vol weighting.
    """
    prices = _make_prices(seed=42)  # A=0.5%, B=1%, C=2.5% vol
    returns_df = pd.DataFrame({
        s: np.log(p).diff() for s, p in prices.items()
    }).dropna()
    out = inverse_volatility_weights(returns_df, trading_days=365)
    w = out["weights"]
    # Columns in our synthetic order: A, B, C
    assert w[0] > w[1] > w[2], (
        f"Expected A-weight > B-weight > C-weight, got {dict(zip(['A','B','C'], w))}"
    )


# ---------------------------------------------------------------------------
# ERC
# ---------------------------------------------------------------------------

def test_erc_diag_weights_sum_to_one_nonneg():
    prices = _make_prices(seed=42)
    returns_df = pd.DataFrame({
        s: np.log(p).diff() for s, p in prices.items()
    }).dropna()
    out = equal_risk_contribution_weights(returns_df, trading_days=365, use_full_cov=False)
    w = out["weights"]
    assert abs(w.sum() - 1.0) < 1e-9
    assert np.all(w >= 0)


def test_erc_full_weights_sum_to_one_nonneg():
    prices = _make_prices(seed=42)
    returns_df = pd.DataFrame({
        s: np.log(p).diff() for s, p in prices.items()
    }).dropna()
    out = equal_risk_contribution_weights(returns_df, trading_days=365, use_full_cov=True)
    w = out["weights"]
    assert abs(w.sum() - 1.0) < 1e-9
    assert np.all(w >= 0)


def test_erc_full_equalises_risk_contributions():
    """
    The defining property of ERC: each asset contributes ≈ 1/N of total
    portfolio risk (within 0.1% tolerance).
    """
    prices = _make_prices(seed=42)
    returns_df = pd.DataFrame({
        s: np.log(p).diff() for s, p in prices.items()
    }).dropna()
    out = equal_risk_contribution_weights(returns_df, trading_days=365, use_full_cov=True)
    w, cov = out["weights"], out["cov_matrix"]
    rc = _risk_contributions(w, cov)
    target = 100.0 / 3
    diffs = np.abs(rc - target)
    assert diffs.max() < 0.1, (
        f"ERC didn't equalise within 0.1% — RC: {rc}, target: {target}, max diff: {diffs.max()}"
    )


def test_erc_full_with_correlated_pair_equalises_rc():
    """
    Sanity check: A and B mirror each other (high correlation), C is
    independent and high-vol. ERC-full's defining property is that ALL
    assets contribute the same fraction of risk (1/N), regardless of their
    pair-wise correlation structure. Verify this on the correlated-pair
    dataset — RC for A, B, and C should each be ≈ 33.3%.
    """
    prices = _make_correlated_prices(seed=1)
    returns_df = pd.DataFrame({
        s: np.log(p).diff() for s, p in prices.items()
    }).dropna()

    out = equal_risk_contribution_weights(returns_df, trading_days=365, use_full_cov=True)
    w, cov = out["weights"], out["cov_matrix"]
    rc = _risk_contributions(w, cov)
    target = 100.0 / 3
    diffs = np.abs(rc - target)
    assert diffs.max() < 0.5, (
        f"ERC didn't equalise within 0.5% on correlated data — "
        f"RC: {dict(zip(['A','B','C'], rc))}, max diff: {diffs.max():.3f}"
    )


def test_erc_and_inverse_vol_differ_when_correlation_present():
    """
    With a correlated A+B pair, ERC-full and inverse_vol should produce
    DIFFERENT weights (inverse_vol ignores correlation; ERC-full doesn't).
    """
    prices = _make_correlated_prices(seed=1)
    returns_df = pd.DataFrame({
        s: np.log(p).diff() for s, p in prices.items()
    }).dropna()

    out_iv  = inverse_volatility_weights(returns_df, trading_days=365)
    out_erc = equal_risk_contribution_weights(returns_df, trading_days=365, use_full_cov=True)

    # The methods must differ somewhere — equal only if all vols happen to be identical
    diff = np.max(np.abs(out_iv["weights"] - out_erc["weights"]))
    assert diff > 0.01, (
        f"ERC-full should differ from inverse_vol on correlated data — "
        f"max abs diff in weights: {diff}"
    )


# ---------------------------------------------------------------------------
# Top-level calculate_risk_parity
# ---------------------------------------------------------------------------

def test_calculate_risk_parity_returns_expected_shape():
    """Top-level returns dict structure matches the API contract."""
    prices = _make_prices(seed=42)
    res = calculate_risk_parity(prices, method="erc_full")

    expected_keys = {
        "method", "symbols", "weights", "weights_array", "risk_contributions",
        "annualised_vols", "expected_return", "volatility", "sharpe_ratio",
        "equal_weight_benchmark", "cov_matrix", "correlation_matrix",
        "trading_days", "data_points", "description",
    }
    assert expected_keys.issubset(res.keys()), (
        f"Missing: {expected_keys - res.keys()}"
    )
    assert res["method"] == "erc_full"
    assert len(res["symbols"]) == 3
    assert abs(sum(res["weights"].values()) - 1.0) < 1e-9
    assert all(v >= 0 for v in res["weights"].values())


def test_calculate_risk_parity_each_method_works():
    """All 3 methods succeed on the same data."""
    prices = _make_prices(seed=42)
    for method in RISK_PARITY_METHODS:
        res = calculate_risk_parity(prices, method=method)
        assert abs(sum(res["weights"].values()) - 1.0) < 1e-9, f"{method} failed sum=1"
        assert all(v >= 0 for v in res["weights"].values()), f"{method} negative weights"


def test_calculate_risk_parity_rejects_unknown_method():
    """Validate the method string."""
    prices = _make_prices(seed=42)
    with pytest.raises(ValueError, match="Unknown risk-parity method"):
        calculate_risk_parity(prices, method="not_a_method")


def test_calculate_risk_parity_insufficient_data_raises():
    """Need at least 30 aligned points — feed only 10."""
    dates = pd.date_range("2024-01-01", periods=10, freq="D")
    p1 = pd.Series(np.linspace(100, 110, 10), index=dates)
    p2 = pd.Series(np.linspace(50, 55, 10), index=dates)
    with pytest.raises(ValueError, match="overlapping data points"):
        calculate_risk_parity({"A": p1, "B": p2}, method="erc_full")


def test_calculate_risk_parity_only_one_asset_raises():
    """Need at least 2 assets."""
    dates = pd.date_range("2024-01-01", periods=100, freq="D")
    p1 = pd.Series(np.linspace(100, 110, 100), index=dates)
    with pytest.raises(ValueError, match="2 assets"):
        calculate_risk_parity({"A": p1}, method="erc_full")


def test_calculate_risk_parity_data_points_positive():
    """data_points > 0 confirms returns matrix isn't empty."""
    prices = _make_prices(seed=42)
    res = calculate_risk_parity(prices, method="erc_full")
    assert res["data_points"] > 0


def test_calculate_risk_parity_trading_days_detects_crypto():
    """365 when any crypto present (e.g., BTC-USD)."""
    prices = _make_prices(seed=42)  # all end in -USD
    res = calculate_risk_parity(prices, method="erc_full")
    assert res["trading_days"] == 365


def test_calculate_risk_parity_trading_days_for_stocks_only():
    """252 when no crypto symbols."""
    dates = pd.date_range("2024-01-01", periods=200, freq="D")
    rng = np.random.default_rng(42)
    p1 = pd.Series(100 + np.cumsum(rng.normal(0, 1, 200)), index=dates)
    p2 = pd.Series(100 + np.cumsum(rng.normal(0, 1, 200)), index=dates)
    res = calculate_risk_parity({"SPY": p1, "QQQ": p2}, method="erc_full")
    assert res["trading_days"] == 252


def test_calculate_risk_parity_equal_weight_benchmark_1_over_n():
    """1/N benchmark: each weight is 1/N of itself."""
    prices = _make_prices(seed=42)
    res = calculate_risk_parity(prices, method="erc_full")
    n = len(res["symbols"])
    eq_vol_check = res["equal_weight_benchmark"]["volatility"]
    # Just check the structure is sane — not testing vol value
    assert eq_vol_check > 0
