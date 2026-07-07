"""
Correlation matrix and related portfolio metrics.
"""
import pandas as pd
import numpy as np
from typing import Optional


def calculate_returns(prices: pd.Series) -> pd.Series:
    """Calculate daily returns from a price series."""
    return prices.pct_change(fill_method=None).dropna()


def calculate_correlation_matrix(
    price_data: dict[str, pd.Series],
) -> pd.DataFrame:
    """
    Calculate correlation matrix between multiple assets.
    
    Args:
        price_data: Dict mapping symbol -> Series of closing prices
                    (each with the same date index)
    
    Returns:
        DataFrame with correlation values (-1 to 1)
    """
    # Build a DataFrame with all assets
    df = pd.DataFrame(price_data)
    
    # Calculate returns
    returns = df.pct_change(fill_method=None).dropna()
    
    # Correlation matrix
    corr_matrix = returns.corr()
    
    return corr_matrix


def calculate_rolling_correlation(
    prices_a: pd.Series,
    prices_b: pd.Series,
    window: int = 30,
) -> pd.Series:
    """
    Calculate rolling correlation between two assets.
    
    Args:
        prices_a: First asset price series
        prices_b: Second asset price series
        window: Rolling window in days
    
    Returns:
        Series of rolling correlation values
    """
    returns_a = prices_a.pct_change(fill_method=None)
    returns_b = prices_b.pct_change(fill_method=None)
    
    rolling_corr = returns_a.rolling(window=window).corr(returns_b)
    return rolling_corr


def interpret_correlation(value: float) -> dict:
    """
    Interpret a correlation value.
    
    Correlation ranges from -1 to 1:
    - 1.0: perfect positive (move together)
    - 0.0: no correlation
    - -1.0: perfect negative (inverse)
    """
    if value is None or (isinstance(value, float) and (np.isnan(value) or np.isinf(value))):
        return {
            "value": None,
            "category": "Unknown",
            "strength": "Unknown",
            "description": "Insufficient data"
        }
    
    abs_val = abs(value)
    
    if value >= 0.9:
        category = "Very Strong Positive"
        strength = "Very High"
        description = "Assets move almost in lockstep"
    elif value >= 0.7:
        category = "Strong Positive"
        strength = "High"
        description = "Assets tend to move together"
    elif value >= 0.4:
        category = "Moderate Positive"
        strength = "Moderate"
        description = "Some tendency to move together"
    elif value >= 0.1:
        category = "Weak Positive"
        strength = "Low"
        description = "Slight positive relationship"
    elif value > -0.1:
        category = "No Correlation"
        strength = "None"
        description = "Independent movements"
    elif value > -0.4:
        category = "Weak Negative"
        strength = "Low"
        description = "Slight inverse relationship"
    elif value > -0.7:
        category = "Moderate Negative"
        strength = "Moderate"
        description = "Tend to move in opposite directions"
    elif value > -0.9:
        category = "Strong Negative"
        strength = "High"
        description = "Strong inverse relationship"
    else:
        category = "Very Strong Negative"
        strength = "Very High"
        description = "Move in opposite directions"
    
    return {
        "value": float(value),
        "category": category,
        "strength": strength,
        "description": description
    }


def get_correlation_insights(corr_matrix: pd.DataFrame) -> dict:
    """
    Analyze a correlation matrix to provide insights.
    
    Returns:
        Dictionary with insights about diversification
    """
    symbols = corr_matrix.columns.tolist()
    
    # Find pairs with high/low correlation (excluding diagonal)
    pairs = []
    for i, sym_a in enumerate(symbols):
        for j, sym_b in enumerate(symbols):
            if i < j:  # only unique pairs
                value = corr_matrix.iloc[i, j]
                pairs.append({
                    "asset_a": sym_a,
                    "asset_b": sym_b,
                    "correlation": float(value)
                })
    
    # Sort by correlation
    pairs_sorted = sorted(pairs, key=lambda x: x["correlation"], reverse=True)
    
    # Highest correlations (potential concentration risk)
    high_pairs = [p for p in pairs_sorted if p["correlation"] > 0.7]
    
    # Lowest correlations (good for diversification)
    low_pairs = [p for p in pairs_sorted if p["correlation"] < 0.3]
    
    # Average correlation
    all_values = [p["correlation"] for p in pairs]
    avg_corr = sum(all_values) / len(all_values) if all_values else 0
    
    return {
        "average_correlation": float(avg_corr),
        "high_correlation_pairs": high_pairs[:5],  # top 5
        "low_correlation_pairs": low_pairs[:5],    # top 5
        "total_pairs": len(pairs)
    }