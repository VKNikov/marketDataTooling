"""
Volatility metric — annualized standard deviation of returns.
"""
import pandas as pd
import numpy as np
from typing import Optional


def calculate_volatility(
    prices: pd.Series,
    annualize: bool = True,
    trading_days: int = 252
) -> float:
    """
    Calculate annualized volatility from price series.
    
    Args:
        prices: Series of closing prices
        annualize: Whether to annualize the volatility
        trading_days: Number of trading days per year (252 for stocks, 365 for crypto)
    
    Returns:
        Annualized volatility (standard deviation)
    """
    # Calculate daily returns
    returns = prices.pct_change(fill_method=None).dropna()
    
    if len(returns) == 0:
        raise ValueError("Not enough data to calculate returns")
    
    # Standard deviation of returns
    daily_vol = returns.std()
    
    if annualize:
        # Annualize: multiply by sqrt(trading days)
        return daily_vol * np.sqrt(trading_days)
    
    return daily_vol


def calculate_rolling_volatility(
    prices: pd.Series,
    window: int = 30,
    annualize: bool = True,
    trading_days: int = 252
) -> pd.Series:
    """
    Calculate rolling volatility.
    
    Args:
        prices: Series of closing prices
        window: Rolling window size in days
        annualize: Whether to annualize
        trading_days: Trading days per year
    
    Returns:
        Series of rolling volatility values
    """
    returns = prices.pct_change(fill_method=None)
    rolling_vol = returns.rolling(window=window).std()
    
    if annualize:
        rolling_vol = rolling_vol * np.sqrt(trading_days)
    
    return rolling_vol


def get_volatility_interpretation(volatility: float) -> dict:
    """
    Interpret volatility level.
    
    Args:
        volatility: Annualized volatility (e.g., 0.5 = 50%)
    
    Returns:
        Dictionary with interpretation
    """
    vol_pct = volatility * 100
    
    if vol_pct < 20:
        category = "Low"
        risk = "Conservative"
        description = "Similar to bonds or stable assets"
    elif vol_pct < 40:
        category = "Moderate"
        risk = "Balanced"
        description = "Typical for large-cap stocks"
    elif vol_pct < 70:
        category = "High"
        risk = "Aggressive"
        description = "Typical for crypto or growth stocks"
    else:
        category = "Extreme"
        risk = "Speculative"
        description = "Unprecedented volatility levels — high risk"
    
    return {
        "volatility": float(volatility),
        "volatility_pct": float(vol_pct),
        "category": str(category),       # consumed by frontend (App.tsx)
        "label": str(category),          # canonical API contract (tests + tooltips)
        "risk_level": str(risk),
        "description": str(description)
    }
