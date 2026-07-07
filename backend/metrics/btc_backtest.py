"""
BTC historical cycle backtest — validate cycle indicators on past bull/bear cycles.

For each well-known Bitcoin cycle (2013, 2017, 2021), we replay our cycle
indicators (Mayer Multiple, 200-week MA distance, Pi Cycle proximity) at
specific milestones and report what they would have signalled:

  - 90 / 30 / 0 / +30 / +90 days relative to the cycle's ATH (top)
  - 90 / 30 / 0 / +30 / +90 days relative to the cycle's bottom (post-ATH trough)

ATH / ATL are found within each cycle's date window using rolling-extrema
detection. We use a small +/− N day window around the canonical ATH date
to find the exact peak in the price series (yfinance data has slight
mismatches vs exchange close times).
"""
import logging
from datetime import datetime, timezone
from typing import Optional

import numpy as np
import pandas as pd

from .btc_cycle import (
    get_mayer_multiple,
    get_200w_ma,
    get_pi_cycle_signals,
    get_cycle_phase_from_history,
)

logger = logging.getLogger(__name__)


# Canonical cycle windows (post-halving start → cycle end ~next halving)
#   cycle_id, start_date, halving_block, peak_window_start, peak_window_end
#   trough_window_start, trough_window_end (after peak)
CYCLES = [
    {
        "id": "cycle_2013",
        "label": "2013 bull",
        "start": "2013-01-01",
        "end":   "2015-12-31",
        "peak_window":  ("2013-11-01", "2013-12-31"),
        "trough_window":("2014-12-01", "2015-12-31"),
        "expected_peak_usd":  1200,    # rough, for sanity check
        "expected_trough_usd": 200,
    },
    {
        "id": "cycle_2017",
        "label": "2017 bull",
        "start": "2017-01-01",
        "end":   "2019-12-31",
        "peak_window":  ("2017-12-01", "2018-01-31"),
        "trough_window":("2018-11-01", "2019-12-31"),
        "expected_peak_usd":  20000,
        "expected_trough_usd": 3200,
    },
    {
        "id": "cycle_2021",
        "label": "2021 bull",
        "start": "2021-01-01",
        "end":   "2023-12-31",
        "peak_window":  ("2021-10-01", "2021-12-31"),
        "trough_window":("2022-11-01", "2023-12-31"),
        "expected_peak_usd":  69000,
        "expected_trough_usd": 15500,
    },
]


def _slice(prices: pd.Series, start: str, end: str) -> pd.Series:
    """Return a sub-series within [start, end] inclusive."""
    prices = prices.copy()
    if hasattr(prices.index, "tz") and prices.index.tz is not None:
        prices.index = prices.index.tz_localize(None)
    s = pd.to_datetime(start)
    e = pd.to_datetime(end)
    # If series index is tz-aware, make the comparison bounds tz-aware too
    if hasattr(prices.index, "tz") and prices.index.tz is not None:
        s = s.tz_localize(prices.index.tz)
        e = e.tz_localize(prices.index.tz)
    return prices[(prices.index >= s) & (prices.index <= e)]


def _find_local_extremum(prices: pd.Series, start: str, end: str,
                         kind: str = "max") -> dict:
    """Find the max (or min) within [start, end] and return {date, value}."""
    window = _slice(prices, start, end)
    if window.empty:
        return {"date": None, "value": None}
    if kind == "max":
        idx = window.idxmax()
        val = float(window.max())
    else:
        idx = window.idxmin()
        val = float(window.min())
    return {"date": idx.strftime("%Y-%m-%d"), "value": val}


def _indicators_at(prices: pd.Series, on_date: str) -> dict:
    """Compute our 3 cycle indicators on the slice [..on_date]."""
    prices = prices.copy()
    if hasattr(prices.index, "tz") and prices.index.tz is not None:
        prices.index = prices.index.tz_localize(None)
    s = pd.to_datetime(on_date)
    history = prices[prices.index <= s]
    if len(history) < 400:    # need at least ~400 days for 350d MA
        return {
            "date": on_date,
            "skipped": True,
            "reason": f"only {len(history)} days of price history before this date",
        }
    return {
        "date":         on_date,
        "price_usd":    float(history.iloc[-1]),
        "mayer":        get_mayer_multiple(history),
        "ma_200w":      get_200w_ma(history),
        "pi_cycle":     get_pi_cycle_signals(history),
        "phase":        get_cycle_phase_from_history(history, days_since_halving=0)["phase"],
    }


def backtest_one_cycle(prices: pd.Series, cycle: dict,
                       offset_days: list[int] = (-90, -30, 0, 30, 90)) -> dict:
    """
    Backtest a single BTC cycle. Returns the cycle summary + snapshots at
    +/− N days from peak and trough.
    """
    # Cheap check: does our price series cover the cycle at all?
    if not prices.empty:
        first_dt = pd.to_datetime(prices.index[0])
        if hasattr(first_dt, "tz_localize") and first_dt.tz is not None:
            first_dt = first_dt.tz_localize(None)
        cycle_end_dt = pd.to_datetime(cycle["end"])
        if first_dt > cycle_end_dt:
            return {
                "cycle": cycle,
                "skipped": True,
                "reason": (
                    f"price data starts {first_dt.strftime('%Y-%m-%d')}, "
                    f"cycle ends {cycle_end_dt.strftime('%Y-%m-%d')} — out of range"
                ),
            }

    peak  = _find_local_extremum(prices, cycle["peak_window"][0],   cycle["peak_window"][1],   "max")
    trough = _find_local_extremum(prices, cycle["trough_window"][0], cycle["trough_window"][1], "min")

    if peak.get("date") is None or trough.get("date") is None:
        return {
            "cycle": cycle,
            "skipped": True,
            "reason": "could not locate peak or trough in price series",
        }

    peak_dt   = pd.to_datetime(peak["date"])   if peak["date"]   else None
    trough_dt = pd.to_datetime(trough["date"]) if trough["date"] else None

    snapshots: dict[str, list[dict]] = {"peak_snapshots": [], "trough_snapshots": []}

    # Peak-relative snapshots
    if peak_dt is not None:
        for d in offset_days:
            target = (peak_dt + pd.Timedelta(days=d)).strftime("%Y-%m-%d")
            label  = f"peak_{d:+d}d" if d != 0 else "AT_PEAK"
            snap = _indicators_at(prices, target)
            snap["label"] = label
            snapshots["peak_snapshots"].append(snap)

    # Trough-relative snapshots
    if trough_dt is not None:
        for d in offset_days:
            target = (trough_dt + pd.Timedelta(days=d)).strftime("%Y-%m-%d")
            label  = f"trough_{d:+d}d" if d != 0 else "AT_TROUGH"
            snap = _indicators_at(prices, target)
            snap["label"] = label
            snapshots["trough_snapshots"].append(snap)

    # Verdict: did our signals fire correctly at the peak?
    at_peak = next((s for s in snapshots["peak_snapshots"] if s["label"] == "AT_PEAK"), None)
    at_trough = next((s for s in snapshots["trough_snapshots"] if s["label"] == "AT_TROUGH"), None)

    def _verdict_at(snap: Optional[dict], target: str) -> dict:
        """
        Build a small truth-table for what our signals said at this moment.
        target: 'top' | 'bottom'
        """
        if not snap or snap.get("skipped"):
            return {"at": target, "skipped": True, "reason": snap.get("reason") if snap else "no data"}

        mayer_v   = snap["mayer"]["value"]
        pi_v      = snap["pi_cycle"]["top_proximity_pct"]
        ma200_v   = snap["ma_200w"]["distance_pct"]
        phase     = snap["phase"]
        price     = snap["price_usd"]

        # Heuristics: how many of our "red light" / "green light" signals fired?
        if target == "top":
            # Top: Mayer > 1.5, Pi proximity small, distance from 200W MA > +20%
            signals = {
                "mayer_hot":         mayer_v is not None and mayer_v > 1.5,
                "pi_cycle_approach": pi_v is not None and pi_v < 20,
                "above_typical_200w":ma200_v is not None and ma200_v > 20,
                "phase_euphoria":    phase in ("late_bull_euphoria", "distribution_top"),
            }
            correct_signals = sum(signals.values())
            verdict = (
                "STRONG TOP SIGNAL" if correct_signals >= 3 else
                "MODERATE TOP SIGNAL" if correct_signals == 2 else
                "WEAK / MISSED TOP"
            )
        else:   # bottom
            signals = {
                "mayer_cheap":       mayer_v is not None and mayer_v < 0.85,
                "pi_cycle_far":      pi_v is not None and pi_v > 50,
                "below_200w_ma":     ma200_v is not None and ma200_v < 0,
                "phase_accumulation":phase in ("accumulation", "bear_market"),
            }
            correct_signals = sum(signals.values())
            verdict = (
                "STRONG BOTTOM SIGNAL" if correct_signals >= 3 else
                "MODERATE BOTTOM SIGNAL" if correct_signals == 2 else
                "WEAK / MISSED BOTTOM"
            )

        return {
            "at":          target,
            "price_usd":   price,
            "signals_fired": signals,
            "correct_signals": correct_signals,
            "verdict":     verdict,
            "indicator_summary": {
                "mayer_multiple":     f"{mayer_v:.2f}×" if mayer_v is not None else "—",
                "pi_proximity_pct":   f"{pi_v:.1f}%" if pi_v is not None else "—",
                "200w_ma_distance":   f"{ma200_v:+.1f}%" if ma200_v is not None else "—",
                "phase":              phase,
            },
        }

    return {
        "cycle":         cycle,
        "peak":          peak,
        "trough":        trough,
        "peak_verdict":  _verdict_at(at_peak, "top"),
        "trough_verdict":_verdict_at(at_trough, "bottom"),
        "snapshots":     snapshots,
    }


def backtest_all_cycles(prices: pd.Series) -> dict:
    """Backtest all known BTC cycles and produce a summary table."""
    if prices.empty:
        return {"error": "no price data", "cycles": []}

    results = []
    for cycle in CYCLES:
        try:
            results.append(backtest_one_cycle(prices, cycle))
        except Exception as e:
            logger.error(f"backtest cycle {cycle['id']} failed: {e}")
            results.append({"cycle": cycle, "error": str(e)})

    # Aggregate win rate
    peak_correct  = sum(1 for r in results if r.get("peak_verdict", {}).get("correct_signals", 0) >= 2)
    trough_correct = sum(1 for r in results if r.get("trough_verdict", {}).get("correct_signals", 0) >= 2)
    total = len(results)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data_window": {
            "start": prices.index[0].strftime("%Y-%m-%d") if not prices.empty else None,
            "end":   prices.index[-1].strftime("%Y-%m-%d") if not prices.empty else None,
            "data_points": int(len(prices)),
        },
        "summary": {
            "cycles_backtested":        total,
            "top_signals_fired_mod_or_strong":    peak_correct,
            "bottom_signals_fired_mod_or_strong": trough_correct,
            "top_hit_rate":     f"{peak_correct}/{total}",
            "bottom_hit_rate":  f"{trough_correct}/{total}",
        },
        "cycles": results,
    }