"""
Maximum Drawdown and related drawdown metrics.
"""
import pandas as pd
import numpy as np
from typing import Optional


def _fmt_date(idx):
    """Format an index value as YYYY-MM-DD string, or None if missing."""
    if idx is None:
        return None
    if hasattr(idx, 'strftime'):
        return idx.strftime('%Y-%m-%d')
    return str(idx)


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
    max_dd = float(drawdown.min())
    max_dd_pct = max_dd * 100
    
    # Currently in drawdown? (current point vs its own running peak)
    current_dd = float(drawdown.iloc[-1])
    current_dd_pct = current_dd * 100
    in_drawdown = bool(current_dd < 0)
    
    # Default values — used when no real drawdown exists (monotonic increase,
    # flat series, etc.) or when trough/peak fall on the first index.
    peak_idx = None
    trough_idx = None
    recovery_idx = None
    duration = None
    
    if max_dd < 0:
        # Real drawdown — locate the trough, then walk back to find the peak.
        trough_idx = drawdown.idxmin()
        trough_pos = prices.index.get_loc(trough_idx)
        if trough_pos > 0:
            peak_idx = prices.iloc[:trough_pos].idxmax()
        
        # Recovery: first post-trough price at or above the peak
        if peak_idx is not None:
            peak_price = float(prices.loc[peak_idx])
            post_trough = prices.iloc[trough_pos:]
            recovered = post_trough[post_trough >= peak_price]
            if len(recovered) > 0:
                recovery_idx = recovered.index[0]
            
            # Duration in days (peak → trough)
            diff = trough_idx - peak_idx
            duration = diff.days if hasattr(diff, 'days') else None
    
    return {
        "max_drawdown": max_dd,
        "max_drawdown_pct": max_dd_pct,
        "peak_date": _fmt_date(peak_idx),
        "trough_date": _fmt_date(trough_idx),
        "recovery_date": _fmt_date(recovery_idx),
        "drawdown_duration_days": int(duration) if duration is not None else None,
        "current_drawdown": current_dd,
        "current_drawdown_pct": current_dd_pct,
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
    
    # Calculate time period in years. Two cases:
    #   (a) DatetimeIndex (or similar) — use the actual span in days.
    #   (b) Integer/RangeIndex — fall back to N bars / trading_days.
    index_delta = prices.index[-1] - prices.index[0]
    if hasattr(index_delta, 'days'):
        days = index_delta.days
        years = days / 365.25 if days > 0 else 0
    else:
        # Integer index — interpret N rows as N trading bars
        years = len(prices) / trading_days
    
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
    Interpret maximum drawdown into a categorical severity bucket.

    Returns only category-style metadata (no raw drawdown values) — the caller
    is responsible for adding the raw ``max_drawdown`` / ``max_drawdown_pct``
    fields. Spreading this dict (``**interp``) into a payload that already
    contains raw drawdown keys would otherwise override them with the
    absolute-valued (sign-flipped) versions used for severity bucketing.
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
        "category": str(category),       # canonical contract (tests + tooltips)
        "label": str(category),          # alias matching sharpe/volatility shape
        "risk_level": str(risk),
        "description": str(description),
    }
