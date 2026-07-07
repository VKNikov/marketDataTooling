"""
Portfolio Optimization — Markowitz Mean-Variance Theory.

Implements classical Modern Portfolio Theory:
- Mean-Variance Optimization (long-only, fully invested)
- Maximum Sharpe ratio (tangent portfolio)
- Minimum volatility portfolio
- Target return / target risk optimization
- Efficient frontier generation
- Risk contribution analysis

Math:
    expected_return  = w^T μ          (annualized)
    portfolio_var    = w^T Σ w        (annualized)
    portfolio_vol    = sqrt(w^T Σ w)  (annualized)
    sharpe_ratio     = (w^T μ - rf) / sqrt(w^T Σ w)

Constraints:
    - sum(w) = 1   (fully invested)
    - 0 <= w_i <= 1 (long-only, no leverage, no shorting)
"""
from __future__ import annotations

import logging
from typing import Literal, Optional

import numpy as np
import pandas as pd
from scipy.optimize import minimize

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def infer_trading_days(symbols: list[str]) -> int:
    """
    Infer trading days per year from asset mix.

    Crypto trades 24/7 → 365. Stocks/ETFs → 252.
    Mix → use 365 if any crypto present.
    """
    crypto_markers = ("BTC", "ETH", "-USD")
    has_crypto = any(
        any(marker in s.upper() for marker in crypto_markers)
        for s in symbols
    )
    return 365 if has_crypto else 252


def prepare_returns_matrix(
    price_data: dict[str, pd.Series],
) -> pd.DataFrame:
    """
    Build a clean, aligned returns matrix from a dict of price series.

    Steps:
      1. Strip timezone info from each series index.
      2. Convert index to date-only (strip intraday time).
      3. Drop duplicate dates (keep last).
      4. Build DataFrame and inner-join on common dates (dropna).
      5. Compute daily returns (dropna again).

    Args:
        price_data: dict of symbol -> pd.Series of close prices.

    Returns:
        pd.DataFrame of daily returns, columns = symbols, rows = trading days.
    """
    if not price_data:
        raise ValueError("No price data provided")
    if len(price_data) < 2:
        raise ValueError("Need at least 2 assets for portfolio analysis")

    # Normalize each series
    normalized: dict[str, pd.Series] = {}
    for sym, prices in price_data.items():
        s = prices.copy()
        idx = s.index

        # Strip tz
        if hasattr(idx, "tz") and idx.tz is not None:
            idx = idx.tz_localize(None)

        # Date-only index
        s.index = pd.to_datetime([d.date() for d in idx])
        s = s[~s.index.duplicated(keep="last")]
        normalized[sym] = s

    # Inner-join on common dates
    aligned = pd.DataFrame(normalized).dropna()

    if len(aligned) < 30:
        raise ValueError(
            f"Only {len(aligned)} overlapping data points after alignment; "
            "need at least 30. Try a longer period or more correlated assets."
        )

    # Daily returns
    returns = aligned.pct_change(fill_method=None).dropna()

    # Replace inf with NaN, then drop any rows that became NaN
    returns = returns.replace([np.inf, -np.inf], np.nan).dropna()

    if returns.empty:
        raise ValueError("No usable returns after cleaning")

    return returns


def calculate_portfolio_stats(
    weights: np.ndarray,
    mean_returns: np.ndarray,
    cov_matrix: np.ndarray,
    risk_free_rate: float = 0.02,
) -> dict:
    """
    Compute annualized return, volatility and Sharpe for given weights.
    """
    weights = np.asarray(weights, dtype=float)

    port_return = float(np.dot(weights, mean_returns))
    port_variance = float(np.dot(weights, np.dot(cov_matrix, weights)))
    port_variance = max(port_variance, 0.0)  # numerical safety
    port_vol = float(np.sqrt(port_variance))

    sharpe = (port_return - risk_free_rate) / port_vol if port_vol > 0 else 0.0

    return {
        "expected_return": port_return,
        "volatility": port_vol,
        "sharpe_ratio": float(sharpe),
    }


def portfolio_performance(
    weights: np.ndarray,
    returns_df: pd.DataFrame,
    risk_free_rate: float = 0.02,
    trading_days: int = 252,
) -> tuple[float, float, float]:
    """
    Convenience helper: returns (expected_return, volatility, sharpe_ratio).
    """
    mean_returns = returns_df.mean().values * trading_days
    cov_matrix = returns_df.cov().values * trading_days
    stats = calculate_portfolio_stats(weights, mean_returns, cov_matrix, risk_free_rate)
    return stats["expected_return"], stats["volatility"], stats["sharpe_ratio"]


# ---------------------------------------------------------------------------
# Constraint builders
# ---------------------------------------------------------------------------

def _build_constraints_and_bounds(
    n_assets: int,
    target_return: Optional[float] = None,
    target_volatility: Optional[float] = None,
    returns_df: Optional[pd.DataFrame] = None,
    trading_days: int = 252,
) -> tuple[list, tuple]:
    """
    Build the SLSQP constraint list and bounds for a long-only,
    fully-invested portfolio optimization.

    Constraints:
      - sum(w) == 1
      - (optional) target_return: w^T μ == target_return (equality)
      - (optional) target_volatility: sqrt(w^T Σ w) <= target_volatility (inequality)
    """
    constraints = [
        {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
    ]

    if target_return is not None and returns_df is not None:
        mean_returns = returns_df.mean().values * trading_days

        def _ret_eq(w, mr=mean_returns):
            return float(np.dot(w, mr)) - target_return

        constraints.append({"type": "eq", "fun": _ret_eq})

    if target_volatility is not None and returns_df is not None:
        cov_matrix = returns_df.cov().values * trading_days

        def _vol_ineq(w, cv=cov_matrix):
            var = float(np.dot(w, np.dot(cv, w)))
            var = max(var, 0.0)
            return target_volatility - float(np.sqrt(var))

        constraints.append({"type": "ineq", "fun": _vol_ineq})

    bounds = tuple((0.0, 1.0) for _ in range(n_assets))
    return constraints, bounds


def _initial_weights(n_assets: int) -> np.ndarray:
    """Equal-weight starting point."""
    return np.array([1.0 / n_assets] * n_assets)


# ---------------------------------------------------------------------------
# Objective helpers (closed over returns_df + trading_days)
# ---------------------------------------------------------------------------

def _neg_sharpe(weights, returns_df, risk_free_rate, trading_days):
    _, _, sharpe = portfolio_performance(weights, returns_df, risk_free_rate, trading_days)
    return -sharpe


def _vol_obj(weights, returns_df, trading_days):
    _, vol, _ = portfolio_performance(weights, returns_df, 0.0, trading_days)
    return vol


def _neg_return(weights, returns_df, trading_days):
    ret, _, _ = portfolio_performance(weights, returns_df, 0.0, trading_days)
    return -ret


# ---------------------------------------------------------------------------
# Public optimizers
# ---------------------------------------------------------------------------

def optimize_max_sharpe(
    returns_df: pd.DataFrame,
    risk_free_rate: float = 0.02,
    trading_days: int = 252,
) -> dict:
    """
    Tangent portfolio: maximizes Sharpe ratio.

    This is the "optimal risky portfolio" — every investor with the same
    inputs should hold this combination (then mix with risk-free asset
    along the Capital Market Line).
    """
    n = returns_df.shape[1]
    constraints, bounds = _build_constraints_and_bounds(n)

    result = minimize(
        _neg_sharpe,
        _initial_weights(n),
        args=(returns_df, risk_free_rate, trading_days),
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 1000, "ftol": 1e-10},
    )

    if not result.success:
        raise RuntimeError(f"Max-Sharpe optimization failed: {result.message}")

    weights = result.x
    expected_return, volatility, sharpe = portfolio_performance(
        weights, returns_df, risk_free_rate, trading_days
    )

    return {
        "weights": {sym: float(w) for sym, w in zip(returns_df.columns, weights)},
        "expected_return": expected_return,
        "volatility": volatility,
        "sharpe_ratio": sharpe,
        "method": "max_sharpe",
    }


def optimize_min_volatility(
    returns_df: pd.DataFrame,
    risk_free_rate: float = 0.02,
    trading_days: int = 252,
) -> dict:
    """
    Global minimum-variance portfolio (left endpoint of efficient frontier).
    """
    n = returns_df.shape[1]
    constraints, bounds = _build_constraints_and_bounds(n)

    result = minimize(
        _vol_obj,
        _initial_weights(n),
        args=(returns_df, trading_days),
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 1000, "ftol": 1e-10},
    )

    if not result.success:
        raise RuntimeError(f"Min-vol optimization failed: {result.message}")

    weights = result.x
    expected_return, volatility, sharpe = portfolio_performance(
        weights, returns_df, risk_free_rate, trading_days
    )

    return {
        "weights": {sym: float(w) for sym, w in zip(returns_df.columns, weights)},
        "expected_return": expected_return,
        "volatility": volatility,
        "sharpe_ratio": sharpe,
        "method": "min_volatility",
    }


def optimize_target_return(
    returns_df: pd.DataFrame,
    target_return: float,
    risk_free_rate: float = 0.02,
    trading_days: int = 252,
) -> dict:
    """
    Min-volatility portfolio achieving `target_return`.

    May be infeasible if target is above the maximum achievable return
    (concentrating all weight in the highest-return asset).
    """
    n = returns_df.shape[1]
    constraints, bounds = _build_constraints_and_bounds(
        n, target_return=target_return, returns_df=returns_df, trading_days=trading_days
    )

    result = minimize(
        _vol_obj,
        _initial_weights(n),
        args=(returns_df, trading_days),
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 1000, "ftol": 1e-10},
    )

    if not result.success:
        raise RuntimeError(
            f"Target return {target_return:.4f} not achievable: {result.message}"
        )

    weights = result.x
    expected_return, volatility, sharpe = portfolio_performance(
        weights, returns_df, risk_free_rate, trading_days
    )

    return {
        "weights": {sym: float(w) for sym, w in zip(returns_df.columns, weights)},
        "expected_return": expected_return,
        "volatility": volatility,
        "sharpe_ratio": sharpe,
        "method": "target_return",
    }


def optimize_target_risk(
    returns_df: pd.DataFrame,
    target_volatility: float,
    risk_free_rate: float = 0.02,
    trading_days: int = 252,
) -> dict:
    """
    Max-return portfolio with volatility <= `target_volatility`.
    """
    n = returns_df.shape[1]
    constraints, bounds = _build_constraints_and_bounds(
        n, target_volatility=target_volatility, returns_df=returns_df, trading_days=trading_days
    )

    result = minimize(
        _neg_return,
        _initial_weights(n),
        args=(returns_df, trading_days),
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 1000, "ftol": 1e-10},
    )

    if not result.success:
        raise RuntimeError(
            f"Target volatility {target_volatility:.4f} not achievable: {result.message}"
        )

    weights = result.x
    expected_return, volatility, sharpe = portfolio_performance(
        weights, returns_df, risk_free_rate, trading_days
    )

    return {
        "weights": {sym: float(w) for sym, w in zip(returns_df.columns, weights)},
        "expected_return": expected_return,
        "volatility": volatility,
        "sharpe_ratio": sharpe,
        "method": "target_risk",
    }


# ---------------------------------------------------------------------------
# Efficient frontier
# ---------------------------------------------------------------------------

def efficient_frontier(
    returns_df: pd.DataFrame,
    n_points: int = 50,
    risk_free_rate: float = 0.02,
    trading_days: int = 252,
) -> list[dict]:
    """
    Generate the efficient frontier as `n_points` portfolios.

    Sweeps target returns between the global min-vol portfolio's return
    and the maximum achievable return (all-in highest-mean asset).
    Skips any infeasible target.
    """
    # Min-vol portfolio (left endpoint)
    try:
        min_vol_port = optimize_min_volatility(returns_df, risk_free_rate, trading_days)
        min_ret = min_vol_port["expected_return"]
    except RuntimeError as e:
        logger.error("Failed to compute min-vol portfolio: %s", e)
        return []

    # Right endpoint: all weight in highest-mean asset
    mean_returns = returns_df.mean() * trading_days
    max_ret = float(mean_returns.max())

    if min_ret >= max_ret:
        # Single point frontier
        return [{
            "expected_return": min_ret,
            "volatility": min_vol_port["volatility"],
            "sharpe_ratio": min_vol_port["sharpe_ratio"],
            "weights": min_vol_port["weights"],
        }]

    # Linear sweep of target returns
    targets = np.linspace(min_ret, max_ret, n_points)
    frontier: list[dict] = []

    for tgt in targets:
        try:
            port = optimize_target_return(returns_df, float(tgt), risk_free_rate, trading_days)
            frontier.append({
                "expected_return": port["expected_return"],
                "volatility": port["volatility"],
                "sharpe_ratio": port["sharpe_ratio"],
                "weights": port["weights"],
            })
        except RuntimeError:
            # Infeasible target — skip
            continue

    return frontier


# ---------------------------------------------------------------------------
# Risk contributions & diversification score
# ---------------------------------------------------------------------------

def calculate_risk_contributions(
    weights: np.ndarray,
    returns_df: pd.DataFrame,
    trading_days: int = 252,
) -> dict:
    """
    Per-asset contribution to total portfolio risk (variance decomposition).

    For each asset i:
        marginal_risk_i   = (Σ w)_i / σ_p
        risk_contrib_i    = w_i * marginal_risk_i
        risk_contrib_%_i  = risk_contrib_i / σ_p * 100

    Sum of risk_contrib_% = 100 (when σ_p > 0).
    """
    weights = np.asarray(weights, dtype=float)
    cov_matrix = returns_df.cov().values * trading_days

    port_variance = float(np.dot(weights, np.dot(cov_matrix, weights)))
    port_vol = float(np.sqrt(max(port_variance, 0.0)))

    if port_vol == 0:
        return {
            sym: {
                "weight": float(weights[i]),
                "marginal_contribution": 0.0,
                "risk_contribution": 0.0,
                "risk_contribution_pct": 0.0,
            }
            for i, sym in enumerate(returns_df.columns)
        }

    marginal = np.dot(cov_matrix, weights) / port_vol
    contrib = weights * marginal
    contrib_pct = (contrib / port_vol) * 100.0

    return {
        sym: {
            "weight": float(weights[i]),
            "marginal_contribution": float(marginal[i]),
            "risk_contribution": float(contrib[i]),
            "risk_contribution_pct": float(contrib_pct[i]),
        }
        for i, sym in enumerate(returns_df.columns)
    }


def get_diversification_score(weights: np.ndarray) -> dict:
    """
    Simple diversification score based on weight concentration.

    Uses Herfindahl-Hirschman Index (HHI):
        HHI = sum(w_i^2)
        score = 1 - HHI        (range 0 = single asset, 1 - 1/n = perfectly equal)

    Interpretation:
        > 0.80  Well diversified
        > 0.60  Moderately diversified
        > 0.40  Concentrated
        <= 0.40 Highly concentrated
    """
    weights = np.asarray(weights, dtype=float)
    hhi = float(np.sum(weights ** 2))
    n = len(weights)
    max_diversification = 1.0 - 1.0 / n if n > 1 else 1.0
    score = (1.0 - hhi) / max_diversification if max_diversification > 0 else 0.0

    if score >= 0.80:
        category = "Well diversified"
        description = "Weights are spread across assets, reducing single-asset risk"
    elif score >= 0.60:
        category = "Moderately diversified"
        description = "Some concentration risk; consider broader allocation"
    elif score >= 0.40:
        category = "Concentrated"
        description = "Heavy weighting in a few assets; significant concentration risk"
    else:
        category = "Highly concentrated"
        description = "Single asset dominates the portfolio"

    return {
        "score": float(score),
        "hhi": hhi,
        "category": category,
        "description": description,
    }