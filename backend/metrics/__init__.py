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
from .btc_cycle import (
    get_current_price,
    get_mayer_multiple,
    get_200w_ma,
    get_pi_cycle_signals,
    get_distance_from_extremes,
    get_volatility_windows,
    get_cycle_position,
    interpret_cycle_risk,
    compute_full_btc_cycle_snapshot,
    HALVINGS,
    NEXT_HALVING_HEIGHT,
)
from .btc_backtest import (
    backtest_one_cycle,
    backtest_all_cycles,
    CYCLES,
)
from .btc_macro import (
    compute_macro_context,
    summarise_macro,
    compute_macro_correlations,
    build_macro_timeseries,
    DEFAULT_MACROS,
)
from .stock_valuation import compute_buffett_indicator, classify_regime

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
    # BTC cycle (proprietary fair-value / cycle-risk framework)
    "get_current_price",
    "get_mayer_multiple",
    "get_200w_ma",
    "get_pi_cycle_signals",
    "get_distance_from_extremes",
    "get_volatility_windows",
    "get_cycle_position",
    "interpret_cycle_risk",
    "compute_full_btc_cycle_snapshot",
    "HALVINGS",
    "NEXT_HALVING_HEIGHT",
    # BTC cycle historical backtest (validates indicators on 2013/2017/2021 cycles)
    "backtest_one_cycle",
    "backtest_all_cycles",
    "CYCLES",
    # BTC macro overlay (CPI / Fed Funds / DXY aligned with BTC)
    "compute_macro_context",
    "summarise_macro",
    "compute_macro_correlations",
    "build_macro_timeseries",
    "DEFAULT_MACROS",
    # Stock market valuation (Phase 11)
    "compute_buffett_indicator",
    "classify_regime",
]
