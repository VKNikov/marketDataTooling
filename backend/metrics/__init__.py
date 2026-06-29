"""
Risk Metrics Package
"""
from .volatility import calculate_volatility, calculate_rolling_volatility, get_volatility_interpretation
from .sharpe import calculate_sharpe_ratio, calculate_sortino_ratio, get_sharpe_interpretation
from .drawdown import calculate_max_drawdown, calculate_drawdown_series, calculate_calmar_ratio, get_drawdown_interpretation
from .var import calculate_var, calculate_cvar, calculate_var_bands, get_var_interpretation
from .correlation import (
    calculate_returns,
    calculate_correlation_matrix,
    calculate_rolling_correlation,
    interpret_correlation,
    get_correlation_insights,
)
from .dca import (
    simulate_dca,
    interpret_dca_result,
)
from .backtest import (
    backtest_portfolio,
    interpret_backtest_result,
)

__all__ = [
    # Volatility
    "calculate_volatility",
    "calculate_rolling_volatility", 
    "get_volatility_interpretation",
    # Sharpe
    "calculate_sharpe_ratio",
    "calculate_sortino_ratio",
    "get_sharpe_interpretation",
    # Drawdown
    "calculate_max_drawdown",
    "calculate_drawdown_series",
    "calculate_calmar_ratio",
    "get_drawdown_interpretation",
    # VaR
    "calculate_var",
    "calculate_cvar",
    "calculate_var_bands",
    "get_var_interpretation",
    # Correlation
    "calculate_returns",
    "calculate_correlation_matrix",
    "calculate_rolling_correlation",
    "interpret_correlation",
    "get_correlation_insights",
    # DCA
    "simulate_dca",
    "interpret_dca_result",
    # Backtest
    "backtest_portfolio",
    "interpret_backtest_result",
]