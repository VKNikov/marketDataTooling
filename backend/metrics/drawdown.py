"""
Maximum Drawdown and related drawdown metrics.
"""
import pandas as pd
import numpy as np
from typing import Optional


def calculate_max_drawdown(prices: pd.Series) -> dict:
    """
    Calculate Maximum Drawdown and related metrics.
    
    Args:
        prices: Series of closing prices
    
    Returns:
        Dictionary with drawdown metrics
    """
    # Calculate running maximum (peak)
    running_max = prices.expanding().max()
    
    # Calculate drawdown at each point
    drawdown = (prices - running_max) / running_max
    
    # Maximum drawdown (most negative point)
    max_dd = drawdown.min()
    max_dd_pct = max_dd * 100
    
    # Find the peak and trough dates
    trough_idx = drawdown.idxmin()
    peak_idx = prices[:trough_idx].idxmax() if trough_idx is not None else None
    
    # Calculate duration of drawdown (from peak to recovery)
    recovery_idx = None
    if trough_idx is not None:
        # Find when price recovered to peak level
        post_trough = prices[trough_idx:]
        recovery_candidates = post_trough[post_trough >= prices[peak_idx]] if peak_idx is not None else pd.Series()
        if len(recovery_candidates) > 0:
            recovery_idx = recovery_candidates.index[0]
    
    # Duration in days
    if peak_idx is not None and trough_idx is not None:
        duration = (trough_idx - peak_idx).days if hasattr(trough_idx - peak_idx, 'days') else None
    else:
        duration = None
    
    # Currently in drawdown?
    current_dd = drawdown.iloc[-1]
    current_dd_pct = current_dd * 100
    in_drawdown = bool(current_dd < 0)
    
    return {
        "max_drawdown": float(max_dd),
        "max_drawdown_pct": float(max_dd_pct),
        "peak_date": peak_idx.strftime('%Y-%m-%d') if peak_idx and hasattr(peak_idx, 'strftime') else str(peak_idx),
        "trough_date": trough_idx.strftime('%Y-%m-%d') if trough_idx and hasattr(trough_idx, 'strftime') else str(trough_idx),
        "recovery_date": recovery_idx.strftime('%Y-%m-%d') if recovery_idx and hasattr(recovery_idx, 'strftime') else None,
        "drawdown_duration_days": int(duration) if duration is not None else None,
        "current_drawdown": float(current_dd),
        "current_drawdown_pct": float(current_dd_pct),
        "in_drawdown": in_drawdown
    }


def calculate_drawdown_series(prices: pd.Series) -> pd.Series:
    """
    Calculate drawdown series (for charting).
    
    Returns:
        Series of drawdown values (0 to -1)
    """
    running_max = prices.expanding().max()
    drawdown = (prices - running_max) / running_max
    return drawdown


def calculate_calmar_ratio(
    prices: pd.Series,
    trading_days: int = 252
) -> float:
    """
    Calculate Calmar Ratio.
    
    Calmar Ratio = Annualized Return / Maximum Drawdown
    
    Args:
        prices: Series of closing prices
        trading_days: Trading days per year
    
    Returns:
        Calmar Ratio (higher is better)
    """
    import math
    
    # Calculate total return
    if prices.iloc[0] == 0:
        return 0.0
    total_return = (prices.iloc[-1] / prices.iloc[0]) - 1
    
    # Calculate time period in years
    days = (prices.index[-1] - prices.index[0]).days
    years = days / 365.25 if hasattr(prices.index[-1] - prices.index[0], 'days') else 1
    
    # Annualized return
    annualized_return = (1 + total_return) ** (1 / years) - 1 if years > 0 else 0
    
    # Maximum drawdown
    dd_info = calculate_max_drawdown(prices)
    max_dd = abs(dd_info["max_drawdown"])
    
    if max_dd == 0:
        # No drawdown — return 0 if also no return, otherwise high value
        return 0.0
    
    result = annualized_return / max_dd
    
    # Replace inf/nan with 0 for JSON safety
    if math.isnan(result) or math.isinf(result):
        return 0.0
    
    return result


def get_drawdown_interpretation(max_dd: float) -> dict:
    """
    Interpret maximum drawdown.
    """
    dd_pct = abs(max_dd) * 100
    
    if dd_pct < 10:
        category = "Minimal"
        risk = "Very Low"
        description = "Healthy volatility range"
    elif dd_pct < 20:
        category = "Low"
        risk = "Low"
        description = "Normal correction territory"
    elif dd_pct < 40:
        category = "Moderate"
        risk = "Moderate"
        description = "Bear market territory"
    elif dd_pct < 60:
        category = "High"
        risk = "High"
        description = "Severe drawdown"
    else:
        category = "Severe"
        risk = "Very High"
        description = "Potential catastrophic loss"
    
    return {
        "max_drawdown": float(max_dd),
        "max_drawdown_pct": float(dd_pct),
        "category": str(category),
        "risk_level": str(risk),
        "description": str(description)
    }
