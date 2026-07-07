"""
Portfolio Backtester.

Simulates a multi-asset portfolio over historical price data with:
- Initial target weights
- Optional periodic rebalancing (monthly / quarterly) with configurable
  transaction costs
- Optional benchmark (e.g. BTC-USD, SPY, equal-weight, or custom)
- Standard risk metrics: total return, CAGR, Sharpe, Sortino, max drawdown,
  volatility, alpha vs benchmark

Walk-forward logic:
- At each date, apply the previous day's daily returns to the holdings
- On a rebalance date, restore target weights (subtract transaction costs)
- Between rebalances, weights drift naturally with returns

No future data is used: each step only sees data up to that point.
"""
from __future__ import annotations

import pandas as pd
import numpy as np
from typing import Optional, Literal

from .volatility import calculate_volatility
from .sharpe import calculate_sharpe_ratio, calculate_sortino_ratio
from .drawdown import calculate_max_drawdown

RebalanceFreq = Literal["none", "monthly", "quarterly"]


def _select_rebalance_dates(
    index: pd.DatetimeIndex,
    frequency: str,
) -> set[pd.Timestamp]:
    """
    Pick the first trading day of each rebalance period (monthly or quarterly).
    Returns a set for O(1) lookup during the walk-forward loop.
    """
    if frequency == "none":
        return set()
    rule = "MS" if frequency == "monthly" else "QS"  # Month/Quarter Start
    bucket_first = index.to_series().resample(rule).first()
    bucket_first = bucket_first.dropna()
    # Snap to actual trading days in our index
    bucket_dates = pd.DatetimeIndex(bucket_first.index)
    snapped = bucket_dates.intersection(index)
    return set(snapped)


def _stats_block(values: pd.Series, trading_days: int = 252, risk_free_rate: float = 0.02) -> dict:
    """Compute standard summary stats from a portfolio value series."""
    if values is None or len(values) < 2:
        return {
            "final_value": float(values.iloc[-1]) if values is not None and len(values) else 0.0,
            "total_return_pct": 0.0,
            "cagr_pct": 0.0,
            "sharpe_ratio": 0.0,
            "sortino_ratio": 0.0,
            "max_drawdown_pct": 0.0,
            "volatility_pct": 0.0,
        }

    final_value = float(values.iloc[-1])
    initial_value = float(values.iloc[0])
    if initial_value <= 0:
        total_return_pct = 0.0
        cagr_pct = 0.0
    else:
        total_return_pct = (final_value / initial_value - 1.0) * 100.0
        days = (values.index[-1] - values.index[0]).days
        years = days / 365.25
        cagr_pct = (
            ((final_value / initial_value) ** (1 / years) - 1.0) * 100.0
            if years > 0 and final_value > 0 else 0.0
        )

    # Returns for risk metrics — use simple returns on the value series itself
    rets = values.pct_change(fill_method=None).dropna()
    if len(rets) < 2:
        sharpe = sortino = vol = 0.0
        dd_info = {"max_drawdown_pct": 0.0}
    else:
        sharpe = calculate_sharpe_ratio(values, risk_free_rate=risk_free_rate, trading_days=trading_days, annualize=True)
        sortino = calculate_sortino_ratio(values, risk_free_rate=risk_free_rate, trading_days=trading_days, annualize=True)
        vol = calculate_volatility(values, trading_days=trading_days, annualize=True) * 100.0
        dd_info = calculate_max_drawdown(values)

    return {
        "final_value": float(final_value),
        "total_return_pct": float(total_return_pct),
        "cagr_pct": float(cagr_pct),
        "sharpe_ratio": float(sharpe) if pd.notna(sharpe) else 0.0,
        "sortino_ratio": float(sortino) if pd.notna(sortino) else 0.0,
        "max_drawdown_pct": float(dd_info["max_drawdown_pct"]),  # already in % from calculate_max_drawdown
        "volatility_pct": float(vol) if pd.notna(vol) else 0.0,
    }


def backtest_portfolio(
    prices: pd.DataFrame,           # columns=symbols, index=dates, values=Close
    target_weights: dict[str, float],
    initial_capital: float = 10_000.0,
    rebalance_frequency: str = "monthly",
    transaction_cost_pct: float = 0.0,
    benchmark_prices: Optional[pd.Series] = None,
    benchmark_name: str = "Benchmark",
    risk_free_rate: float = 0.02,
    trading_days: int = 252,
) -> dict:
    """
    Run a portfolio backtest.

    Args:
        prices: DataFrame of Close prices, one column per symbol.
        target_weights: dict mapping symbol -> weight (must sum to ~1).
        initial_capital: starting portfolio value in USD.
        rebalance_frequency: 'none' | 'monthly' | 'quarterly'.
        transaction_cost_pct: per-trade cost as a fraction (0.001 = 10 bps).
        benchmark_prices: optional Series aligned to prices.index.
        benchmark_name: label used in the response.
        risk_free_rate: annualised, used for Sharpe/Sortino.
        trading_days: trading days per year (252 for stocks, 365 for crypto).

    Returns:
        Dict with summary stats + timeseries + optional benchmark comparison.
    """
    if prices is None or prices.empty or len(prices.columns) < 2:
        raise ValueError("Need at least 2 assets in prices for portfolio backtest")

    if not target_weights:
        raise ValueError("target_weights is empty")

    symbols = list(prices.columns)
    if set(target_weights.keys()) != set(symbols):
        missing = set(symbols) - set(target_weights.keys())
        extra = set(target_weights.keys()) - set(symbols)
        raise ValueError(
            f"target_weights keys must match prices.columns. "
            f"Missing: {missing or '∅'}, extra: {extra or '∅'}"
        )

    # Normalise weights to sum to 1 (silently fixes tiny rounding errors)
    w_sum = sum(target_weights.values())
    if w_sum <= 0:
        raise ValueError("target_weights must sum to a positive number")
    target_weights = {s: target_weights[s] / w_sum for s in symbols}

    # Sort & make sure tz-naive
    prices = prices.sort_index()
    if hasattr(prices.index, "tz") and prices.index.tz is not None:
        prices.index = prices.index.tz_localize(None)

    # Initial dollar allocation per asset
    holdings_value = {s: float(initial_capital * target_weights[s]) for s in symbols}

    rebalance_dates = _select_rebalance_dates(prices.index, rebalance_frequency)

    timeseries: list[dict] = []
    n_rebalances = 0

    # Track weights at each step (for the weights-drift chart)
    def _current_weights(total: float) -> dict[str, float]:
        if total <= 0:
            return {s: 0.0 for s in symbols}
        return {s: holdings_value[s] / total for s in symbols}

    for date in prices.index:
        row = prices.loc[date]
        if isinstance(row, pd.Series):
            row = row.to_dict()

        # First day: just record the initial state
        if not timeseries:
            total = sum(holdings_value.values())
            timeseries.append({
                "date": date.strftime("%Y-%m-%d"),
                "portfolio_value": float(total),
                "weights": _current_weights(total),
            })
            continue

        # Apply yesterday's price changes to today (use returns from previous row)
        prev_date = timeseries[-1]["date"]
        # We need to grow holdings_value using today's price / yesterday's price
        prev_total_for_growth = sum(holdings_value.values())
        if prev_total_for_growth > 0:
            for s in symbols:
                p_today = float(row[s])
                p_prev = float(prices.loc[prev_date, s]) if prev_date in prices.index else p_today
                if p_prev > 0:
                    holdings_value[s] *= (p_today / p_prev)

        # Rebalance?
        if date in rebalance_dates:
            total = sum(holdings_value.values())
            if total > 0:
                # Apply transaction costs (charged on the traded notional)
                traded_notional = 0.0
                for s in symbols:
                    target_value = total * target_weights[s]
                    traded_notional += abs(holdings_value[s] - target_value)
                cost = traded_notional * transaction_cost_pct
                total_after_cost = max(total - cost, 0.0)
                if total_after_cost > 0:
                    holdings_value = {
                        s: total_after_cost * target_weights[s] for s in symbols
                    }
                n_rebalances += 1

        total = sum(holdings_value.values())
        timeseries.append({
            "date": date.strftime("%Y-%m-%d"),
            "portfolio_value": float(total),
            "weights": _current_weights(total),
        })

    # Portfolio stats from the value series
    portfolio_values = pd.Series(
        [t["portfolio_value"] for t in timeseries],
        index=pd.to_datetime([t["date"] for t in timeseries]),
    )
    stats = _stats_block(portfolio_values, trading_days=trading_days, risk_free_rate=risk_free_rate)

    # Benchmark: build a parallel buy-and-hold at the same initial capital
    benchmark_block = None
    comparison_block = None
    benchmark_timeseries: list[dict] = []
    if benchmark_prices is not None and not benchmark_prices.empty:
        bm = benchmark_prices.sort_index()
        if hasattr(bm.index, "tz") and bm.index.tz is not None:
            bm.index = bm.index.tz_localize(None)
        # Align to prices.index
        bm_aligned = bm.reindex(prices.index).ffill().dropna()
        if len(bm_aligned) >= 2:
            bm_values = bm_aligned / float(bm_aligned.iloc[0]) * float(initial_capital)
            benchmark_timeseries = [
                {"date": d.strftime("%Y-%m-%d"), "value": float(v)}
                for d, v in bm_values.items()
            ]
            bm_stats = _stats_block(bm_values, trading_days=trading_days, risk_free_rate=risk_free_rate)
            benchmark_block = {
                "name": benchmark_name,
                "initial_value": float(initial_capital),
                "final_value": bm_stats["final_value"],
                "total_return_pct": bm_stats["total_return_pct"],
                "cagr_pct": bm_stats["cagr_pct"],
                "sharpe_ratio": bm_stats["sharpe_ratio"],
                "sortino_ratio": bm_stats["sortino_ratio"],
                "max_drawdown_pct": bm_stats["max_drawdown_pct"],
                "volatility_pct": bm_stats["volatility_pct"],
            }
            # Comparison
            comparison_block = {
                "alpha_return_pct": stats["total_return_pct"] - bm_stats["total_return_pct"],
                "alpha_cagr_pct": stats["cagr_pct"] - bm_stats["cagr_pct"],
                "alpha_sharpe": stats["sharpe_ratio"] - bm_stats["sharpe_ratio"],
                "drawdown_difference_pct": stats["max_drawdown_pct"] - bm_stats["max_drawdown_pct"],
                "beat_benchmark": stats["total_return_pct"] > bm_stats["total_return_pct"],
                "lower_drawdown": stats["max_drawdown_pct"] > bm_stats["max_drawdown_pct"],  # less negative = better
            }

    return {
        "symbols": symbols,
        "target_weights": target_weights,
        "initial_capital": float(initial_capital),
        "rebalance_frequency": rebalance_frequency,
        "transaction_cost_pct": float(transaction_cost_pct),
        "start_date": timeseries[0]["date"],
        "end_date": timeseries[-1]["date"],
        "data_points": int(len(timeseries)),
        "n_rebalances": int(n_rebalances),
        "trading_days": int(trading_days),
        "risk_free_rate": float(risk_free_rate),
        **stats,
        "benchmark": benchmark_block,
        "comparison": comparison_block,
        "timeseries": timeseries,
        "benchmark_timeseries": benchmark_timeseries,
    }


def interpret_backtest_result(result: dict) -> dict:
    """Human-readable labels for a backtest result."""
    ret = result["total_return_pct"]
    cagr = result["cagr_pct"]
    sharpe = result["sharpe_ratio"]
    dd = result["max_drawdown_pct"]

    if ret > 100:
        ret_label = "Strong gain"
    elif ret > 20:
        ret_label = "Solid gain"
    elif ret > 0:
        ret_label = "Modest gain"
    elif ret > -20:
        ret_label = "Modest loss"
    elif ret > -50:
        ret_label = "Significant loss"
    else:
        ret_label = "Severe loss"

    if sharpe >= 2:
        sharpe_label = "Excellent risk-adjusted"
    elif sharpe >= 1:
        sharpe_label = "Good risk-adjusted"
    elif sharpe >= 0:
        sharpe_label = "Mediocre risk-adjusted"
    else:
        sharpe_label = "Poor risk-adjusted"

    rebal_label = {
        "none": "Buy & hold (no rebalancing)",
        "monthly": "Monthly rebalancing",
        "quarterly": "Quarterly rebalancing",
    }.get(result["rebalance_frequency"], result["rebalance_frequency"])

    return {
        "return_label": ret_label,
        "sharpe_label": sharpe_label,
        "rebalance_label": rebal_label,
        "drawdown_label": f"{dd:.1f}%",
        "cagr_label": f"{cagr:+.2f}% / year",
    }