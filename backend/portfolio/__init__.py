"""
Portfolio Optimization Package — Markowitz Mean-Variance Theory.

Provides:
- Mean-variance optimization (max Sharpe, min vol, target return, target risk)
- Efficient frontier generation
- Risk contribution analysis
- Per-asset expected returns and covariance
"""
from .optimization import (
    infer_trading_days,
    prepare_returns_matrix,
    calculate_portfolio_stats,
    portfolio_performance,
    optimize_max_sharpe,
    optimize_min_volatility,
    optimize_target_return,
    optimize_target_risk,
    efficient_frontier,
    calculate_risk_contributions,
    get_diversification_score,
)

__all__ = [
    "infer_trading_days",
    "prepare_returns_matrix",
    "calculate_portfolio_stats",
    "portfolio_performance",
    "optimize_max_sharpe",
    "optimize_min_volatility",
    "optimize_target_return",
    "optimize_target_risk",
    "efficient_frontier",
    "calculate_risk_contributions",
    "get_diversification_score",
]