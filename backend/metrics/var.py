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
    returns = prices.pct_change().dropna()
    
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
    returns = prices.pct_change().dropna()
    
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
    portfolio_value: float = 1.0
) -> dict:
    """
    Calculate VaR at multiple confidence levels.
    
    Returns:
        Dictionary with VaR at 90%, 95%, 99%
    """
    returns = prices.pct_change().dropna()
    
    if len(returns) < 30:
        raise ValueError("Need at least 30 data points")
    
    var_90 = np.percentile(returns, 10)
    var_95 = np.percentile(returns, 5)
    var_99 = np.percentile(returns, 1)
    
    return {
        "var_90": {
            "value": var_90,
            "pct": var_90 * 100,
            "abs": portfolio_value * var_90,
            "confidence": 0.90
        },
        "var_95": {
            "value": var_95,
            "pct": var_95 * 100,
            "abs": portfolio_value * var_95,
            "confidence": 0.95
        },
        "var_99": {
            "value": var_99,
            "pct": var_99 * 100,
            "abs": portfolio_value * var_99,
            "confidence": 0.99
        }
    }


def get_var_interpretation(var_pct: float, confidence: float) -> dict:
    """
    Interpret VaR result.
    """
    if abs(var_pct) < 2:
        category = "Low Risk"
        description = f"{confidence*100:.0f}% VaR is low — potential daily loss contained"
    elif abs(var_pct) < 5:
        category = "Moderate Risk"
        description = f"{confidence*100:.0f}% VaR indicates moderate daily risk"
    elif abs(var_pct) < 10:
        category = "High Risk"
        description = f"{confidence*100:.0f}% VaR is elevated — significant daily loss possible"
    else:
        category = "Very High Risk"
        description = f"{confidence*100:.0f}% VaR is very high — extreme volatility"
    
    return {
        "var_pct": var_pct,
        "confidence": confidence,
        "category": category,
        "description": description
    }
