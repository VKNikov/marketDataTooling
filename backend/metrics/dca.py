"""
Dollar-Cost Averaging (DCA) Simulator.

Simulates periodic fixed-amount purchases of an asset and reports:
- Total invested, total units accumulated, average cost
- Final value, total return %, CAGR %
- Maximum portfolio drawdown during the DCA period
- Comparison: lump-sum at start vs DCA
- Full time series for charting (cumulative invested vs portfolio value)
"""
from __future__ import annotations

import pandas as pd
import numpy as np
from typing import Literal, Optional

Frequency = Literal["daily", "weekly", "biweekly", "monthly", "quarterly"]


# Map frequency → pandas resample rule (anchored on period start)
_FREQ_RULES: dict[str, str] = {
    "daily":     "D",
    "weekly":    "W",
    "biweekly":  "2W",
    "monthly":   "MS",   # Month Start
    "quarterly": "QS",   # Quarter Start
}


def _select_purchase_dates(
    prices: pd.Series,
    frequency: str,
    start_date: Optional[pd.Timestamp] = None,
    end_date: Optional[pd.Timestamp] = None,
) -> list[pd.Timestamp]:
    """
    Pick purchase dates for the given frequency, snapped to actual trading days.

    For non-daily frequencies we use resample(...).first() which gives the first
    available trading day inside each period bucket.
    """
    rule = _FREQ_RULES.get(frequency)
    if rule is None:
        raise ValueError(
            f"Unknown frequency '{frequency}'. "
            f"Available: {list(_FREQ_RULES.keys())}"
        )

    if frequency == "daily":
        candidates = prices.index
    else:
        # Resample to period buckets, take first trading day of each bucket,
        # then keep only dates that exist in the price series.
        bucket_first = prices.resample(rule).first().index
        price_dates = pd.DatetimeIndex(prices.index)
        candidates = bucket_first.intersection(price_dates)

    # Apply start/end filter (if provided)
    if start_date is not None:
        candidates = candidates[candidates >= pd.Timestamp(start_date)]
    if end_date is not None:
        candidates = candidates[candidates <= pd.Timestamp(end_date)]

    return list(candidates)


def simulate_dca(
    prices: pd.Series,
    amount_per_period: float,
    frequency: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    symbol: str = "",
) -> dict:
    """
    Simulate a DCA strategy on a price series.

    Args:
        prices: Series of closing prices with a DatetimeIndex.
        amount_per_period: Fixed amount invested at each purchase (e.g. 100.0).
        frequency: One of 'daily', 'weekly', 'biweekly', 'monthly', 'quarterly'.
        start_date: Optional ISO date (YYYY-MM-DD). Defaults to first available.
        end_date:   Optional ISO date (YYYY-MM-DD). Defaults to last available.
        symbol: Optional symbol tag for response metadata.

    Returns:
        dict with summary stats + timeseries for charting.

    Raises:
        ValueError on bad inputs or insufficient data.
    """
    if amount_per_period is None or amount_per_period <= 0:
        raise ValueError("amount_per_period must be > 0")

    if prices is None or len(prices) < 2:
        raise ValueError("Need at least 2 price points to simulate DCA")

    # Make sure prices are sorted and tz-naive for clean date comparisons
    p = prices.sort_index()
    if hasattr(p.index, "tz") and p.index.tz is not None:
        p.index = p.index.tz_localize(None)

    sd = pd.Timestamp(start_date) if start_date else p.index[0]
    ed = pd.Timestamp(end_date) if end_date else p.index[-1]
    if ed < sd:
        raise ValueError(f"end_date ({ed.date()}) is before start_date ({sd.date()})")

    # Trim to date range
    p = p[(p.index >= sd) & (p.index <= ed)]
    if len(p) < 2:
        raise ValueError(
            f"Not enough data points between {sd.date()} and {ed.date()} "
            f"(only {len(p)} found)"
        )

    # Pick purchase dates snapped to actual trading days
    purchase_dates = _select_purchase_dates(p, frequency, sd, ed)
    if not purchase_dates:
        raise ValueError(
            f"No purchase dates in range with frequency='{frequency}' "
            f"({sd.date()} → {ed.date()})"
        )

    purchase_set = set(purchase_dates)
    cumulative_invested = 0.0
    cumulative_units = 0.0
    n_purchases = 0
    timeseries: list[dict] = []

    for date, price in p.items():
        price_f = float(price)
        if date in purchase_set:
            units = amount_per_period / price_f
            cumulative_units += units
            cumulative_invested += amount_per_period
            n_purchases += 1

        current_value = cumulative_units * price_f
        avg_cost = (cumulative_invested / cumulative_units) if cumulative_units > 0 else 0.0

        timeseries.append({
            "date": date.strftime("%Y-%m-%d"),
            "price": price_f,
            "units": float(cumulative_units),
            "invested": float(cumulative_invested),
            "value": float(current_value),
            "avg_cost": float(avg_cost),
        })

    final_price = float(p.iloc[-1])
    final_value = cumulative_units * final_price
    total_return_pct = (
        (final_value - cumulative_invested) / cumulative_invested * 100.0
        if cumulative_invested > 0
        else 0.0
    )

    # CAGR (annualised return, assumes reinvestment)
    days = (p.index[-1] - p.index[0]).days
    years = days / 365.25
    if years > 0 and cumulative_invested > 0 and final_value > 0:
        cagr_pct = ((final_value / cumulative_invested) ** (1 / years) - 1) * 100.0
    else:
        cagr_pct = 0.0

    # Max portfolio drawdown (peak-to-trough on portfolio value)
    values_series = pd.Series([t["value"] for t in timeseries], dtype="float64")
    if len(values_series) > 0 and values_series.max() > 0:
        running_max = values_series.cummax()
        drawdown = (values_series - running_max) / running_max.replace(0, np.nan)
        max_dd_pct = float(drawdown.min() * 100.0) if not drawdown.isna().all() else 0.0
        peak_idx = int(drawdown.idxmin())
        peak_date = timeseries[peak_idx]["date"]
    else:
        max_dd_pct = 0.0
        peak_date = None

    # Lump-sum comparison: invest the same total at the start
    lump_units = cumulative_invested / float(p.iloc[0])
    lump_final_value = lump_units * final_price
    lump_return_pct = (
        (lump_final_value - cumulative_invested) / cumulative_invested * 100.0
        if cumulative_invested > 0
        else 0.0
    )
    lump_outperformed_pct = total_return_pct - lump_return_pct

    # First / last purchase dates (in case the user picked a wide range)
    first_purchase_date = purchase_dates[0].strftime("%Y-%m-%d")
    last_purchase_date = purchase_dates[-1].strftime("%Y-%m-%d")

    return {
        "symbol": symbol,
        "frequency": frequency,
        "amount_per_period": float(amount_per_period),
        "start_date": sd.strftime("%Y-%m-%d"),
        "end_date": ed.strftime("%Y-%m-%d"),
        "first_purchase_date": first_purchase_date,
        "last_purchase_date": last_purchase_date,
        "data_points": int(len(p)),
        "n_purchases": int(n_purchases),
        "total_invested": float(cumulative_invested),
        "total_units": float(cumulative_units),
        "average_cost": float(cumulative_invested / cumulative_units) if cumulative_units > 0 else 0.0,
        "final_price": final_price,
        "final_value": float(final_value),
        "total_return_pct": float(total_return_pct),
        "cagr_pct": float(cagr_pct),
        "max_drawdown_pct": float(max_dd_pct),
        "max_drawdown_date": peak_date,
        "lump_sum": {
            "total_invested": float(cumulative_invested),
            "entry_price": float(p.iloc[0]),
            "final_value": float(lump_final_value),
            "total_return_pct": float(lump_return_pct),
            "dca_outperformed_pct": float(lump_outperformed_pct),
        },
        "timeseries": timeseries,
    }


def interpret_dca_result(result: dict) -> dict:
    """
    Human-readable interpretation of a DCA result.

    Returns simple rating labels without trying to be too clever.
    """
    ret = result["total_return_pct"]
    cagr = result["cagr_pct"]
    dd = result["max_drawdown_pct"]
    dca_vs_lump = result["lump_sum"]["dca_outperformed_pct"]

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

    if abs(dca_vs_lump) < 5:
        dca_vs_lump_label = "Roughly equivalent to lump-sum"
    elif dca_vs_lump > 0:
        dca_vs_lump_label = f"DCA beat lump-sum by {dca_vs_lump:.1f} pp"
    else:
        dca_vs_lump_label = f"Lump-sum beat DCA by {abs(dca_vs_lump):.1f} pp"

    description = (
        f"{ret_label}: total return {ret:+.2f}%, CAGR {cagr:+.2f}%/year, "
        f"max portfolio drawdown {dd:.1f}%. {dca_vs_lump_label}."
    )

    return {
        # Specific labels (consumed by frontend DCASimulator stat cards)
        "return_label": ret_label,
        "cagr_label": f"{cagr:+.2f}% / year" if cagr != 0 else "n/a",
        "max_drawdown_label": f"{dd:.1f}%",
        "dca_vs_lump_label": dca_vs_lump_label,
        # Canonical contract (tests + tooltips)
        "label": ret_label,
        "description": description,
    }