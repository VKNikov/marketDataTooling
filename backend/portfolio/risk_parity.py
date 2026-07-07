"""
Risk Parity Portfolio Construction.

Three methods:
- "inverse_vol"   : w_i ∝ 1/σ_i   (closed-form, ignores correlation)
- "erc_diag"      : equal risk contribution assuming diagonal covariance
- "erc_full"      : equal risk contribution on full covariance matrix (DEFAULT)

All methods enforce: w_i >= 0, sum(w_i) = 1.

The "ERC" formulation finds weights where each asset contributes the same
fraction to total portfolio risk:

    RC_i = w_i * (Σ w)_i / σ_p ≈ target = σ_p / N

This is solved by minimising the deviation from equal RC across all N
assets. We use scipy.optimize.minimize (SLSQP) with default bounds
0..1 and a sum-to-one equality constraint.

References:
- Qian, Edward & Gorman, Terry & Xu, Wenke. "Risk Parity Portfolios:
  Efficient Portfolios Through True Diversification at No Cost".
  PanAgora Asset Management research paper, 2005.
- Spinu, Florin. "An Algorithm for Computing Risk Parity Weights".
  SSRN 2013.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize

# Public list of supported methods (used by the endpoint validator)
RISK_PARITY_METHODS = ("inverse_vol", "erc_diag", "erc_full")


def _normalise_nonneg(weights: np.ndarray) -> np.ndarray:
    """Project any non-negative vector to sum to 1. Raises if any negative."""
    if np.any(weights < 0):
        raise ValueError("Weights must be non-negative; projection failed")
    total = float(weights.sum())
    if total <= 0:
        raise ValueError("Sum of weights is zero; cannot normalise")
    return weights / total


def inverse_volatility_weights(returns_df: pd.DataFrame, trading_days: int) -> dict[str, np.ndarray]:
    """
    Naive risk-parity: weight ∝ 1/σ_i.

    Each asset's weight is the inverse of its standard deviation of daily
    returns, scaled so weights sum to 1. This is the simplest closed-form
    approximation to true ERC and is a standard starting point.

    Note: ignores correlation — a high-vol asset whose returns are mostly
    uncorrelated with the others gets the same weight as one whose returns
    perfectly mirror another high-vol asset.
    """
    vols = returns_df.std().values * np.sqrt(trading_days)        # annualised vols
    inv = 1.0 / vols

    # Numerical safety: if any asset has zero volatility (e.g., synthetic test data),
    # fall back to equal weight for that slot.
    if np.any(~np.isfinite(inv)) or np.any(inv <= 0):
        inv = np.ones_like(inv)

    weights = _normalise_nonneg(inv)
    cov_matrix = returns_df.cov().values * trading_days
    return {"weights": weights, "cov_matrix": cov_matrix}


def _risk_contributions(weights: np.ndarray, cov_matrix: np.ndarray) -> np.ndarray:
    """Per-asset RC in % of total volatility (sums to 100 by construction)."""
    port_var = float(np.dot(weights, np.dot(cov_matrix, weights)))
    port_vol = float(np.sqrt(max(port_var, 0.0)))
    if port_vol == 0:
        return np.zeros_like(weights)
    marginal = np.dot(cov_matrix, weights) / port_vol
    return (weights * marginal / port_vol) * 100.0


def _erc_target(n: int) -> float:
    """Each asset should contribute 1/n of total risk."""
    return 100.0 / n


def _erc_objective(
    weights: np.ndarray,
    cov_matrix: np.ndarray,
    target_pct: float,
) -> float:
    """Sum of squared deviations of each asset's RC from the equal-risk target."""
    rc = _risk_contributions(weights, cov_matrix)
    return float(np.sum((rc - target_pct) ** 2))


def equal_risk_contribution_weights(
    returns_df: pd.DataFrame,
    trading_days: int,
    use_full_cov: bool = False,
    max_iter: int = 200,
) -> dict[str, np.ndarray]:
    """
    True Equal-Risk-Contribution (ERC) weights.

    With ``use_full_cov=False`` (erc_diag), uses diagonal covariance — fast,
    yields weights that are very close to inverse_volatility but iterate via
    optimsation (slight difference because SLSQP can handle non-trivial
    starting points). Default uses ``use_full_cov=True`` (erc_full) which
    properly accounts for cross-correlations.

    Algorithm: scipy SLSQP minimising sum-of-squared RC deviations from the
    equal target, with bounds 0..1 per asset and sum=1 equality. Initial
    point = inverse-vol weights.
    """
    n = len(returns_df.columns)
    if n < 2:
        raise ValueError("ERC needs at least 2 assets")

    if use_full_cov:
        cov_matrix = returns_df.cov().values * trading_days
    else:
        # Diagonal-only: variances along the diagonal, zeros elsewhere.
        cov_matrix = np.diag(np.diag(returns_df.cov().values) * trading_days)

    # Start from inverse-vol solution (good warm start)
    init = inverse_volatility_weights(returns_df, trading_days)["weights"]

    target_pct = _erc_target(n)
    bounds = tuple((0.0, 1.0) for _ in range(n))
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]

    result = minimize(
        fun=_erc_objective,
        x0=init,
        args=(cov_matrix, target_pct),
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": max_iter, "ftol": 1e-10},
    )

    if not result.success:
        # Fall back to inverse_vol if optimiser failed — better than raising
        weights = init
    else:
        weights = _normalise_nonneg(result.x)

    return {"weights": weights, "cov_matrix": cov_matrix}


def calculate_risk_parity(
    price_data: dict[str, pd.Series],
    method: str = "erc_full",
) -> dict:
    """
    Main entry point: compute risk-parity portfolio weights for a price dict.

    Args:
        price_data: dict of symbol -> pd.Series of close prices.
        method: one of "inverse_vol", "erc_diag", "erc_full".

    Returns:
        dict with keys:
          - weights: dict[symbol] -> float (sum to 1, all >= 0)
          - weights_array: np.ndarray in same column order as the returns matrix
          - symbols: list[str] (column order)
          - risk_contributions: dict[symbol] -> {weight, rc_pct} (sums to ~100)
          - method: str (echo of input)
          - cov_matrix: 2D list (annualised) for visualisation
          - correlation_matrix: 2D list (annualised correlation = corrcoef of returns)
          - annualised_vols: dict[symbol] -> float
          - expected_return, volatility, sharpe_ratio: portfolio-level stats
          - equal_weight_benchmark: same stats for 1/N portfolio
          - description: short plain-English explainer
    """
    if method not in RISK_PARITY_METHODS:
        raise ValueError(
            f"Unknown risk-parity method: {method!r}. "
            f"Choose one of {RISK_PARITY_METHODS}."
        )

    returns_df = _prepare_returns_for_rp(price_data)
    trading_days = _infer_trading_days_for_rp(returns_df.columns.tolist())

    if method == "inverse_vol":
        out = inverse_volatility_weights(returns_df, trading_days)
        cov = out["cov_matrix"]
        weights = out["weights"]
    elif method == "erc_diag":
        out = equal_risk_contribution_weights(returns_df, trading_days, use_full_cov=False)
        cov = out["cov_matrix"]
        weights = out["weights"]
    else:  # erc_full
        out = equal_risk_contribution_weights(returns_df, trading_days, use_full_cov=True)
        cov = out["cov_matrix"]
        weights = out["weights"]

    weights = _normalise_nonneg(weights)
    symbols = returns_df.columns.tolist()
    rc_pct = _risk_contributions(weights, cov)
    rc_dict = {sym: float(rc_pct[i]) for i, sym in enumerate(symbols)}

    # Portfolio stats (annualised)
    mean_returns = returns_df.mean().values * trading_days
    port_var = float(np.dot(weights, np.dot(cov, weights)))
    port_vol = float(np.sqrt(max(port_var, 0.0)))
    port_return = float(np.dot(weights, mean_returns))
    sharpe = (port_return - 0.0) / port_vol if port_vol > 0 else 0.0  # rf=0 for ratio comparison

    # Equal-weight benchmark
    n = len(symbols)
    eq_w = np.ones(n) / n
    eq_var = float(np.dot(eq_w, np.dot(cov, eq_w)))
    eq_vol = float(np.sqrt(max(eq_var, 0.0)))
    eq_return = float(np.dot(eq_w, mean_returns))

    # Per-symbol annualised vol
    vols = {sym: float(returns_df[sym].std() * np.sqrt(trading_days)) for sym in symbols}

    return {
        "method": method,
        "symbols": symbols,
        "weights": {sym: float(weights[i]) for i, sym in enumerate(symbols)},
        "weights_array": weights.tolist(),
        "risk_contributions": {
            sym: {"weight": float(weights[i]), "rc_pct": float(rc_pct[i])}
            for i, sym in enumerate(symbols)
        },
        "annualised_vols": vols,
        "expected_return": port_return,
        "volatility": port_vol,
        "sharpe_ratio": float(sharpe),
        "equal_weight_benchmark": {
            "expected_return": eq_return,
            "volatility": eq_vol,
            "sharpe_ratio": float((eq_return - 0.0) / eq_vol if eq_vol > 0 else 0.0),
        },
        "cov_matrix": cov.tolist(),
        "correlation_matrix": returns_df.corr().values.tolist(),
        "trading_days": trading_days,
        "data_points": int(len(returns_df)),
        "description": _describe_method(method),
    }


def _describe_method(method: str) -> str:
    """Plain-English explanation of the chosen method."""
    return {
        "inverse_vol": (
            "Inverse-volatility weighting: wᵢ ∝ 1/σᵢ. The cheapest of the three "
            "methods — each asset's weight is its inverse volatility, normalised to "
            "sum to 1. Ignores cross-correlations, so two perfectly correlated "
            "high-vol assets would each get half the weight."
        ),
        "erc_diag": (
            "Equal-Risk Contribution (diagonal Σ): each asset contributes the "
            "same fraction to total portfolio risk, ignoring cross-correlations. "
            "Converges very close to inverse-vol but is an iterative optimisation "
            "rather than a closed form. Use when you have a small number of assets."
        ),
        "erc_full": (
            "Equal-Risk Contribution (full Σ): the standard risk-parity "
            "formulation. Each asset contributes the same fraction (1/N) of total "
            "portfolio risk, computed via the full covariance matrix — so it "
            "automatically accounts for cross-correlations. A high-vol asset whose "
            "returns mostly mirror another will get a smaller weight than a "
            "high-vol asset with truly independent returns. Default method."
        ),
    }[method]


# ---------------------------------------------------------------------------
# Helpers — duplicated to avoid circular import with optimization.py
# ---------------------------------------------------------------------------

def _prepare_returns_for_rp(price_data: dict[str, pd.Series]) -> pd.DataFrame:
    """
    Same alignment logic as portfolio.optimization.prepare_returns_matrix
    but kept private here to avoid a circular import.
    """
    if not price_data or len(price_data) < 2:
        raise ValueError("Need at least 2 assets for risk parity")

    normalized: dict[str, pd.Series] = {}
    for sym, prices in price_data.items():
        s = prices.copy()
        idx = s.index
        if hasattr(idx, "tz") and idx.tz is not None:
            idx = idx.tz_localize(None)
        s.index = pd.to_datetime([d.date() for d in idx])
        s = s[~s.index.duplicated(keep="last")]
        normalized[sym] = s

    aligned = pd.DataFrame(normalized).dropna()
    if len(aligned) < 30:
        raise ValueError(
            f"Only {len(aligned)} overlapping data points; need at least 30."
        )

    returns = aligned.pct_change(fill_method=None).dropna()
    returns = returns.replace([np.inf, -np.inf], np.nan).dropna()
    if returns.empty:
        raise ValueError("No usable returns after cleaning")
    return returns


def _infer_trading_days_for_rp(symbols: list[str]) -> int:
    """365 if any crypto present, else 252."""
    crypto_markers = ("BTC", "ETH", "-USD")
    has_crypto = any(any(m in s.upper() for m in crypto_markers) for s in symbols)
    return 365 if has_crypto else 252
