"""
Sharpe Ratio and Sortino Ratio — risk-adjusted return metrics.
"""
import pandas as pd
import numpy as np
from typing import Optional


def calculate_sharpe_ratio(
    prices: pd.Series,
    risk_free_rate: float = 0.0,
    trading_days: int = 252,
    annualize: bool = True
) -> float:
    """
    Calculate Sharpe Ratio.
    
    Sharpe Ratio = (Return - Risk-Free Rate) / Volatility
    
    Args:
        prices: Series of closing prices
        risk_free_rate: Annual risk-free rate (e.g., 0.05 = 5%)
        trading_days: Trading days per year
        annualize: Whether to annualize the ratio
    
    Returns:
        Sharpe Ratio
    """
    returns = prices.pct_change(fill_method=None).dropna()
    
    if len(returns) == 0:
        raise ValueError("Not enough data to calculate returns")
    
    # Average daily return
    avg_return = returns.mean()
    
    # Daily volatility
    daily_vol = returns.std()
    
    if daily_vol == 0:
        return 0.0
    
    # Daily risk-free rate
    daily_rf = risk_free_rate / trading_days
    
    # Daily Sharpe
    daily_sharpe = (avg_return - daily_rf) / daily_vol
    
    if annualize:
        return daily_sharpe * np.sqrt(trading_days)
    
    return daily_sharpe


def calculate_sortino_ratio(
    prices: pd.Series,
    risk_free_rate: float = 0.0,
    trading_days: int = 252,
    target_return: float = 0.0,
    annualize: bool = True
) -> float:
    """
    Calculate Sortino Ratio.
    
    Sortino Ratio = (Return - Risk-Free Rate) / Downside Deviation
    
    Uses downside deviation (only negative returns) instead of total volatility.
    
    Args:
        prices: Series of closing prices
        risk_free_rate: Annual risk-free rate
        trading_days: Trading days per year
        target_return: Minimum acceptable return (MAR)
        annualize: Whether to annualize
    
    Returns:
        Sortino Ratio
    """
    returns = prices.pct_change(fill_method=None).dropna()
    
    if len(returns) == 0:
        raise ValueError("Not enough data to calculate returns")
    
    avg_return = returns.mean()
    daily_rf = risk_free_rate / trading_days
    
    # Calculate downside returns (only negative ones)
    downside_returns = returns[returns < target_return]
    
    if len(downside_returns) == 0:
        # No negative returns at all — Sortino is mathematically +infinity.
        # Return a large finite value so the JSON wire format stays safe and
        # the UI can render it as "exceptional".
        return 99.0
    
    # Downside deviation
    downside_dev = downside_returns.std()
    
    if downside_dev == 0:
        return float('inf')
    
    daily_sortino = (avg_return - daily_rf) / downside_dev
    
    if annualize:
        return daily_sortino * np.sqrt(trading_days)
    
    return daily_sortino


def get_sharpe_interpretation(sharpe: float) -> dict:
    """
    Interpret Sharpe Ratio.
    
    Benchmark:
    - < 0: Bad (worse than risk-free)
    - 0-1: Low (not great risk-adjusted return)
    - 1-2: Good
    - 2-3: Very Good
    - > 3: Excellent (but might be too good to be true)
    """
    if sharpe < 0:
        category = "Negative"
        rating = "Poor"
        description = "Returns below risk-free rate"
    elif sharpe < 1:
        category = "Low"
        rating = "Below Average"
        description = "Not enough compensation for risk taken — below the 'decent' benchmark"
    elif sharpe < 2:
        category = "Good"
        rating = "Average to Good"
        description = "Decent risk-adjusted returns"
    elif sharpe < 3:
        category = "Very Good"
        rating = "Good"
        description = "Strong risk-adjusted returns"
    else:
        category = "Excellent"
        rating = "Outstanding"
        description = "Exceptional risk-adjusted returns — verify data quality"
    
    return {
        "sharpe_ratio": float(sharpe) if isinstance(sharpe, (int, float)) else sharpe,
        "category": str(category),       # backward-compat (consumed by main.py)
        "label": str(category),          # canonical contract (tests + tooltips)
        "rating": str(rating),
        "description": str(description)
    }
