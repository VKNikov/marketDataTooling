"""
Value at Risk (VaR) and Conditional VaR (CVaR) metrics.
"""
import pandas as pd
import numpy as np
from typing import Optional, Literal


def calculate_var(
    prices: pd.Series,
    confidence: float = 0.95,
    method: Literal["historical", "parametric", "monte_carlo"] = "historical",
    portfolio_value: float = 1.0
) -> dict:
    """
    Calculate Value at Risk (VaR).
    
    VaR represents the maximum loss at a given confidence level.
    For example, 95% VaR of -0.05 means there's a 95% chance
    the loss won't exceed 5%.
    
    Args:
        prices: Series of closing prices
        confidence: Confidence level (0.95 = 95%, 0.99 = 99%)
        method: Calculation method
            - historical: Uses actual historical returns distribution
            - parametric: Assumes normal distribution (Gaussian)
            - monte_carlo: Simulated based on historical parameters
        portfolio_value: Portfolio value (for absolute VaR)
    
    Returns:
        Dictionary with VaR metrics
    """
    returns = prices.pct_change(fill_method=None).dropna()
    
    if len(returns) < 30:
        raise ValueError("Need at least 30 data points for VaR calculation")
    
    if method == "historical":
        # Historical method — use actual percentiles
        var_value = np.percentile(returns, (1 - confidence) * 100)
        
    elif method == "parametric":
        # Parametric method — assume normal distribution
        mean = returns.mean()
        std = returns.std()
        z_score = {
            0.95: 1.645,
            0.99: 2.326,
            0.90: 1.282
        }.get(confidence, 1.645)
        var_value = mean - z_score * std
        
    elif method == "monte_carlo":
        # Monte Carlo — simulate many scenarios
        mean = returns.mean()
        std = returns.std()
        simulated_returns = np.random.normal(mean, std, 10000)
        var_value = np.percentile(simulated_returns, (1 - confidence) * 100)
    
    else:
        raise ValueError(f"Unknown method: {method}")
    
    # Convert to percentage and absolute value
    var_pct = var_value * 100
    var_abs = portfolio_value * var_value
    
    return {
        "var": var_value,
        "var_pct": var_pct,
        "var_abs": var_abs,
        "confidence": confidence,
        "method": method,
        "interpretation": f"{confidence*100:.0f}% VaR: {abs(var_pct):.2f}% (${abs(var_abs):.2f} on ${portfolio_value:.2f})"
    }


def calculate_cvar(
    prices: pd.Series,
    confidence: float = 0.95,
    method: Literal["historical", "parametric"] = "historical",
    portfolio_value: float = 1.0
) -> dict:
    """
    Calculate Conditional VaR (CVaR), also known as Expected Shortfall.
    
    CVaR is the expected loss GIVEN that we are in the worst case scenarios
    beyond the VaR threshold. More conservative than VaR.
    
    Args:
        prices: Series of closing prices
        confidence: Confidence level
        method: Calculation method
        portfolio_value: Portfolio value
    
    Returns:
        Dictionary with CVaR metrics
    """
    returns = prices.pct_change(fill_method=None).dropna()
    
    if len(returns) < 30:
        raise ValueError("Need at least 30 data points for CVaR calculation")
    
    # Get VaR threshold
    var_threshold = np.percentile(returns, (1 - confidence) * 100)
    
    # CVaR = average of all returns beyond VaR threshold
    tail_returns = returns[returns <= var_threshold]
    
    if len(tail_returns) == 0:
        cvar_value = var_threshold
    else:
        cvar_value = tail_returns.mean()
    
    cvar_pct = cvar_value * 100
    cvar_abs = portfolio_value * cvar_value
    
    return {
        "cvar": cvar_value,
        "cvar_pct": cvar_pct,
        "cvar_abs": cvar_abs,
        "confidence": confidence,
        "method": method,
        "interpretation": f"CVaR ({confidence*100:.0f}%): {abs(cvar_pct):.2f}% (expected loss in worst {(1-confidence)*100:.1f}%)"
    }


def calculate_var_bands(
    prices: pd.Series,
    confidence: float = 0.95,
    portfolio_value: float = 1.0
) -> pd.DataFrame:
    """
    Calculate VaR-band envelope over the price series at a single confidence level.

    Returns a DataFrame indexed like ``prices`` with three columns:
      * ``lower_<pct>`` — VaR-implied worst-case price (``price * (1 + var)``)
      * ``upper_<pct>`` — symmetric upside (``price * (1 - var)``)
      * ``var_<pct>``   — the VaR value (constant across the index)

    This is the standard 'bands' visualisation: a constant-offset envelope
    around the price series based on the historical VaR at the chosen confidence.
    Call once per confidence level (e.g. 0.95 and 0.99) for overlay charts.
    """
    returns = prices.pct_change(fill_method=None).dropna()

    if len(returns) < 30:
        raise ValueError("Need at least 30 data points for VaR bands")

    var_value = float(np.percentile(returns, (1 - confidence) * 100))
    pct = int(round(confidence * 100))

    lower = prices * (1 + var_value)                 # worst-case line
    upper = prices * (1 - var_value)                 # symmetric upside
    var_series = pd.Series(var_value, index=prices.index)

    bands = pd.DataFrame(
        {
            f"lower_{pct}": lower,
            f"upper_{pct}": upper,
            f"var_{pct}": var_series,
        },
        index=prices.index,
    )
    return bands


def get_var_interpretation(var_pct: float, confidence: float = 0.95) -> dict:
    """
    Interpret a VaR value into a human-readable risk bucket.

    ``var_pct`` is expected as a *decimal* (e.g. ``-0.05`` = 5% loss), which is
    the canonical form returned by :func:`calculate_var`. Buckets:

      * abs < 1%   → minimal
      * abs < 5%   → moderate
      * abs < 10%  → significant
      * abs ≥ 10%  → extreme
    """
    abs_var = abs(var_pct)
    pct_label = f"{confidence * 100:.0f}%"

    if abs_var < 0.01:
        category = "Minimal"
        risk_level = "Low"
        description = f"{pct_label} VaR is minimal — daily loss under 1% even in tail scenarios"
    elif abs_var < 0.05:
        category = "Moderate"
        risk_level = "Medium"
        description = f"{pct_label} VaR is moderate — daily loss between 1% and 5% in tail scenarios"
    elif abs_var < 0.10:
        category = "Significant"
        risk_level = "High"
        description = f"{pct_label} VaR is significant — daily loss between 5% and 10% in tail scenarios"
    else:
        category = "Extreme"
        risk_level = "Very High"
        description = f"{pct_label} VaR is extreme — daily loss of 10% or more in tail scenarios"

    return {
        "var_pct": float(var_pct),
        "confidence": float(confidence),
        "category": category,        # backward-compat (matches sharpe/volatility shape)
        "label": category,           # canonical contract (tests + tooltips)
        "risk_level": risk_level,
        "description": description,
    }
