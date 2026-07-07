"""
BTC cycle & fair-value metrics — pure math on BTC-USD price history.

Implements an open-data alternative to the Glassnode MVRV Z-Score:

  * **Mayer Multiple**        : price / 200-day MA. A classic cycle indicator.
                                > 2.4 → "top zone" (historically very risky)
                                < 0.8 → "bottom zone" (cheap)
  * **200-week MA**           : The "Bitcoin floor" support line, computed by
                                resampling daily closes to weekly then a 200-bar
                                rolling mean.
  * **Pi Cycle Top proximity**: Short MA (111d) vs 2× long MA (350d). The cross
                                has marked previous cycle tops within days.
  * **Distance from ATH/ATL** : Drawdown from all-time-high / gain from all-time-low.
  * **Realized volatility**   : Annualized vol over 30d, 90d, 365d.
  * **Halving cycle phase**   : Days since the last Bitcoin halving (block 840k,
                                20 Apr 2024). Approximation to "where are we in
                                the ~4-year cycle".

The data is just BTC-USD close prices (yfinance), so this works with no
extra API keys and no Glassnode subscription.
"""
import logging
from datetime import datetime, timezone
from typing import Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Halving schedule (block height + approximate UTC date)
# ---------------------------------------------------------------------------

HALVINGS = [
    {"height": 840_000, "date": "2024-04-20", "label": "4th halving (current cycle)"},
    {"height": 630_000, "date": "2020-05-11", "label": "3rd halving"},
    {"height": 420_000, "date": "2016-07-09", "label": "2nd halving"},
    {"height": 210_000, "date": "2012-11-28", "label": "1st halving"},
]

NEXT_HALVING_HEIGHT = 1_050_000         # block 1,050k ≈ Apr 2028
BLOCKS_PER_DAY = 144                    # 1 block every ~10 min on average


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_naive_dt_series(prices: pd.Series) -> pd.Series:
    """Strip timezone so we can do tz-naive comparisons later."""
    if prices.empty:
        return prices
    if hasattr(prices.index, "tz") and prices.index.tz is not None:
        prices = prices.copy()
        prices.index = prices.index.tz_localize(None)
    return prices


# ---------------------------------------------------------------------------
# Individual metrics
# ---------------------------------------------------------------------------

def get_current_price(prices: pd.Series) -> float:
    """Last close price from a Series."""
    prices = _to_naive_dt_series(prices)
    return float(prices.iloc[-1])


def get_mayer_multiple(prices: pd.Series) -> dict:
    """
    Mayer Multiple = price / 200-day simple MA.

    Returns dict with: value, ma_200d, price, status, interpretation.
    Status is one of: 'bottom_buy', 'cheap', 'fair', 'expensive', 'top_warning'.
    """
    prices = _to_naive_dt_series(prices)
    if len(prices) < 200:
        return {
            "value": None,
            "ma_200d": None,
            "price": get_current_price(prices),
            "status": "insufficient_data",
            "interpretation": "Need at least 200 days of BTC price history",
        }

    ma_200d = float(prices.rolling(window=200).mean().iloc[-1])
    price = get_current_price(prices)
    value = price / ma_200d if ma_200d else None

    if value is None:
        status = "unknown"
        interp = "Calculation failed (MA is 0?)"
    elif value < 0.8:
        status = "bottom_buy"
        interp = "Historically deep bottom — historically a strong buy zone"
    elif value < 1.5:
        status = "fair"
        interp = "Around the 200-day average — fair value zone"
    elif value < 2.4:
        status = "expensive"
        interp = "Above average — euphoric zone, exercise caution"
    else:
        status = "top_warning"
        interp = "Above 2.4 — historically this level has marked cycle tops"

    return {
        "value": round(value, 3) if value is not None else None,
        "ma_200d": round(ma_200d, 2),
        "price": round(price, 2),
        "status": status,
        "interpretation": interp,
    }


def get_200w_ma(prices: pd.Series) -> dict:
    """
    200-week moving average — Bitcoin's "floor" support.

    Implementation: resample to weekly closes (last close of each week),
    then 200-week rolling mean. Need ≥ 200 weeks of history.
    """
    prices = _to_naive_dt_series(prices)
    if prices.empty:
        return {"ma_200w": None, "price": None, "distance_pct": None,
                "status": "no_data", "interpretation": "No price data"}

    weekly = prices.resample("W").last().dropna()
    if len(weekly) < 200:
        return {
            "ma_200w": None,
            "price": get_current_price(prices),
            "distance_pct": None,
            "weeks_of_data": int(len(weekly)),
            "status": "insufficient_data",
            "interpretation": f"Need 200+ weeks of BTC data, got {len(weekly)}",
        }

    ma_200w = float(weekly.rolling(window=200).mean().iloc[-1])
    price = get_current_price(prices)
    distance_pct = ((price - ma_200w) / ma_200w * 100.0) if ma_200w else None

    if distance_pct is None:
        status = "unknown"
        interp = "Calculation failed"
    elif distance_pct < -50:
        status = "extreme_below"
        interp = "Price trading >50% below the 200-week MA — extreme fear, deeply discounted"
    elif distance_pct < 0:
        status = "below_floor"
        interp = "Below the 200-week MA — historically rare and oft-flagged as buying opportunity"
    elif distance_pct < 50:
        status = "normal"
        interp = "Within ±50% of the 200-week MA — normal trading range"
    elif distance_pct < 200:
        status = "above_typical"
        interp = "Above the typical cycle top zone"
    else:
        status = "extreme_above"
        interp = "More than 3× the 200-week MA — extreme stretch"

    return {
        "ma_200w": round(ma_200w, 2),
        "price": round(price, 2),
        "distance_pct": round(distance_pct, 2) if distance_pct is not None else None,
        "weeks_of_data": int(len(weekly)),
        "status": status,
        "interpretation": interp,
    }


def get_pi_cycle_signals(prices: pd.Series) -> dict:
    """
    Pi Cycle Top — 111-day DMA vs 2× 350-day DMA.

    When 111DMA crosses above 2×350DMA from below, it has historically
    marked cycle tops within days (2013, 2017, 2021). 'Top proximity' is
    (2×350DMA − 111DMA) / 111DMA, expressed as a percentage:

        > 5%   : comfortably below — no danger
        0–5%   : approaching the cross — watch closely
        ≈ 0    : cross just happened — historical top zone
        < 0    : already crossed — typically post-top drawdown window
    """
    prices = _to_naive_dt_series(prices)
    if len(prices) < 350:
        return {
            "ma_111d": None,
            "ma_350d": None,
            "ma_350d_x2": None,
            "top_proximity_pct": None,
            "status": "insufficient_data",
            "interpretation": "Need at least 350 days of BTC price history",
        }

    ma_111d = float(prices.rolling(window=111).mean().iloc[-1])
    ma_350d = float(prices.rolling(window=350).mean().iloc[-1])
    ma_350d_x2 = ma_350d * 2

    top_proximity_pct = ((ma_350d_x2 - ma_111d) / ma_111d * 100.0) if ma_111d else None

    if top_proximity_pct is None:
        status = "unknown"
        interp = "Calculation failed"
    elif top_proximity_pct > 50:
        status = "far"
        interp = "Comfortably below — long way to the 2× zone"
    elif top_proximity_pct > 5:
        status = "normal"
        interp = "Above the 111d MA but still far below 2×350d — bull phase, no top yet"
    elif top_proximity_pct > 0:
        status = "approach"
        interp = "Within 5% of the Pi Cycle cross — historically a major warning"
    elif top_proximity_pct > -10:
        status = "top_signal"
        interp = "Pi Cycle cross has happened — historically the 1–2 week top window"
    else:
        status = "post_top"
        interp = "Crossed and negative — historically a major drawdown zone"

    return {
        "ma_111d": round(ma_111d, 2),
        "ma_350d": round(ma_350d, 2),
        "ma_350d_x2": round(ma_350d_x2, 2),
        "top_proximity_pct": round(top_proximity_pct, 2) if top_proximity_pct is not None else None,
        "status": status,
        "interpretation": interp,
    }


def get_distance_from_extremes(prices: pd.Series) -> dict:
    """All-time-high and all-time-low over the available history."""
    prices = _to_naive_dt_series(prices)
    if prices.empty:
        return {"ath": None, "ath_date": None, "atl": None, "atl_date": None,
                "distance_from_ath_pct": None, "distance_from_atl_pct": None}

    ath = float(prices.max())
    ath_date = prices.idxmax()
    atl = float(prices.min())
    atl_date = prices.idxmin()

    price = get_current_price(prices)
    d_ath = ((price - ath) / ath * 100.0) if ath else None
    d_atl = ((price - atl) / atl * 100.0) if atl else None

    fmt = lambda d: d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d)

    return {
        "ath": round(ath, 2),
        "ath_date": fmt(ath_date),
        "atl": round(atl, 2),
        "atl_date": fmt(atl_date),
        "current_price": round(price, 2),
        "distance_from_ath_pct": round(d_ath, 2) if d_ath is not None else None,
        "distance_from_atl_pct": round(d_atl, 2) if d_atl is not None else None,
    }


def get_volatility_windows(prices: pd.Series, trading_days: int = 365) -> dict:
    """
    Annualized realized volatility over three rolling windows. Useful for
    seeing the cycle's volatility regime (bear markets = elevated vol,
    accumulation = lower vol).
    """
    prices = _to_naive_dt_series(prices)
    if len(prices) < 2:
        return {"vol_30d": None, "vol_90d": None, "vol_365d": None}

    daily_returns = prices.pct_change(fill_method=None).dropna()

    def _vol(window: int) -> Optional[float]:
        if len(daily_returns) < window:
            return None
        return float(daily_returns.iloc[-window:].std() * np.sqrt(trading_days))

    return {
        "vol_30d":  round(_vol(30)  * 100, 2) if _vol(30)  is not None else None,
        "vol_90d":  round(_vol(90)  * 100, 2) if _vol(90)  is not None else None,
        "vol_365d": round(_vol(365) * 100, 2) if _vol(365) is not None else None,
        "unit": "percent (annualized)",
    }


def get_cycle_phase_from_history(prices: pd.Series, days_since_halving: int) -> dict:
    """
    Multi-signal cycle phase detection.

    The classic "days since halving" heuristic alone is wrong in practice:
    the *actual* cycle phase depends on price action. A drawdown >20% from
    the local high (post-halving peak) is a much stronger signal of bear
    market than calendar days alone.

    Phases (multi-signal, NOT just calendar):
      early_bull          : 0–365d post-halving AND within 20% of local high
      mid_bull            : 365–730d AND within 20% of local high
      late_bull_euphoria  : 730–1095d AND still within 10% of local high
      distribution_top    : near local high but >730d post-halving
      bear_market         : >20% drawdown from local high
      accumulation        : drawdown >30% AND compressed 30d vol (<50% annualised)
      approaching_next    : >1400d post-halving AND still in drawdown

    Local high is the rolling 730-day max (the typical post-halving run).
    """
    prices = _to_naive_dt_series(prices)
    if prices.empty:
        return _fallback_phase(days_since_halving)

    # Rolling 730-day high as the local "cycle peak"
    local_high_window = min(730, len(prices))
    if local_high_window < 30:
        return _fallback_phase(days_since_halving)
    rolling_max = prices.rolling(window=local_high_window).max()
    local_high = float(rolling_max.iloc[-1])
    price = get_current_price(prices)
    drawdown_pct = ((price - local_high) / local_high * 100.0) if local_high else 0.0

    # Realised vol (30d, annualised %) — for "accumulation" detection
    daily_returns = prices.pct_change(fill_method=None).dropna()
    vol_30d_pct = (
        float(daily_returns.iloc[-30:].std() * np.sqrt(365) * 100.0)
        if len(daily_returns) >= 30
        else None
    )

    # Phase logic — price action first, calendar second
    if drawdown_pct < -30 and vol_30d_pct is not None and vol_30d_pct < 50:
        # Deep drawdown + compressed vol → classic bear-floor / accumulation
        phase = "accumulation"
        desc = (
            f"{abs(drawdown_pct):.0f}% below post-halving local high with "
            f"compressed 30d vol ({vol_30d_pct:.0f}%) — classic bear-floor / accumulation zone"
        )
    elif drawdown_pct < -20:
        # >20% drawdown from local high → bear market
        phase = "bear_market"
        desc = (
            f"{abs(drawdown_pct):.0f}% below the post-halving local high — "
            f"historically the bear-market drawdown window"
        )
    elif days_since_halving < 365 and drawdown_pct > -20:
        phase = "early_bull"
        desc = "0–365 days post-halving and within 20% of local high — early bull recovery"
    elif days_since_halving < 730 and drawdown_pct > -20:
        phase = "mid_bull"
        desc = "365–730 days post-halving and within 20% of local high — mid-bull expansion"
    elif days_since_halving < 1095 and drawdown_pct > -10:
        phase = "late_bull_euphoria"
        desc = (
            "730–1095 days post-halving, still within 10% of local high — "
            "historically the euphoria / peak window"
        )
    elif drawdown_pct > -10 and days_since_halving >= 730:
        phase = "distribution_top"
        desc = (
            "Near local high but >730d post-halving — historically the "
            "distribution / late-stage top zone"
        )
    elif days_since_halving >= 1400:
        phase = "approaching_next"
        desc = (
            f">1400 days post-halving with {abs(drawdown_pct):.0f}% drawdown — "
            f"late bear / approaching the next halving"
        )
    else:
        # Generic catch-all: rely on the day-based heuristic for the residual
        return _fallback_phase(days_since_halving)

    return {
        "phase": phase,
        "phase_description": desc,
        "drawdown_from_local_high_pct": round(drawdown_pct, 2),
        "local_high_window_days": local_high_window,
        "vol_30d_annualised_pct": round(vol_30d_pct, 2) if vol_30d_pct is not None else None,
        "phase_detection": "multi_signal",
    }


def _fallback_phase(days_since_halving: int) -> dict:
    """Pure calendar-days heuristic — used when price data is too short."""
    if days_since_halving < 365:
        phase = "early_bull"
        desc = "0–365 days post-halving — historically early bull recovery"
    elif days_since_halving < 730:
        phase = "mid_bull"
        desc = "365–730 days post-halving — historically mid bull expansion"
    elif days_since_halving < 1095:
        phase = "late_bull_euphoria"
        desc = "730–1095 days post-halving — historically the euphoria / peak window"
    elif days_since_halving < 1460:
        phase = "bear_market"
        desc = "1095–1460 days post-halving — historically the bear drawdown window"
    else:
        phase = "approaching_next"
        desc = "1460+ days post-halving — late bear / approaching next cycle"
    return {
        "phase": phase,
        "phase_description": desc,
        "drawdown_from_local_high_pct": None,
        "local_high_window_days": None,
        "vol_30d_annualised_pct": None,
        "phase_detection": "calendar_only",
    }


def get_cycle_position(current_block: Optional[int] = None,
                       today: Optional[datetime] = None,
                       prices: Optional[pd.Series] = None) -> dict:
    """
    Where are we in the ~4-year halving cycle?

    Cycle phases (multi-signal heuristic — see `get_cycle_phase_from_history`):
      0–365 days:    Early bull (post-halving recovery)
      365–730 days:  Mid bull (price discovery)
      730–1095 days: Late bull / euphoria window (peaks historically cluster here)
      1095–1460:     Bear market (drawdown consolidation)
      1460+ days:    Approaching next halving

    If `current_block` is None, we fall back to calendar days only (less
    precise). If `today` is None, we use `datetime.now(timezone.utc)`.

    If `prices` is provided, the phase detection is **multi-signal**:
    price action (drawdown from local high + 30d realised vol) overrides
    the calendar heuristic. The pure-calendar days-only path is only
    used as a fallback when price data is too short.
    """
    today = today or datetime.now(timezone.utc)
    last_halving_date = datetime.fromisoformat("2024-04-20").replace(tzinfo=timezone.utc)
    days_since = int((today - last_halving_date).total_seconds() / 86400)

    # Days to next halving — prefer block-based estimate if available
    if current_block is not None and current_block > 0:
        blocks_left = max(0, NEXT_HALVING_HEIGHT - current_block)
        days_to_next = int(blocks_left / BLOCKS_PER_DAY)
        eta_source = "block_based"
    else:
        # calendar estimate (~1460 days per cycle)
        days_to_next = max(0, 1460 - days_since)
        eta_source = "calendar_estimate"

    # Phase detection: prefer multi-signal if we have price history,
    # else fall back to the calendar heuristic.
    if prices is not None and not prices.empty:
        phase_info = get_cycle_phase_from_history(prices, days_since)
    else:
        phase_info = _fallback_phase(days_since)
        phase_info["phase_detection"] = "calendar_only_no_history"

    phase = phase_info["phase"]
    phase_desc = phase_info["phase_description"]

    return {
        "last_halving_block": HALVINGS[0]["height"],
        "last_halving_date": HALVINGS[0]["date"],
        "current_block": current_block,
        "next_halving_block": NEXT_HALVING_HEIGHT,
        "days_since_halving": days_since,
        "days_to_next_halving_estimate": days_to_next,
        "eta_source": eta_source,
        "phase": phase,
        "phase_description": phase_desc,
        "phase_detection": phase_info.get("phase_detection"),
        "drawdown_from_local_high_pct": phase_info.get("drawdown_from_local_high_pct"),
        "local_high_window_days": phase_info.get("local_high_window_days"),
        "vol_30d_annualised_pct": phase_info.get("vol_30d_annualised_pct"),
        "interpretation": (
            f"Currently in '{phase}' cycle phase — "
            f"{days_since} days since the last halving, ~{days_to_next} to next."
        ),
    }


def interpret_cycle_risk(
    mayer: dict,
    ma_200w: dict,
    pi: dict,
    distance: dict,
    cycle_pos: dict,
) -> dict:
    """
    Synthesise the four cycle metrics into one overall cycle-risk verdict:

        score      : 0 = deep bottom, 100 = absolute euphoria
        verdict    : human-friendly label
        headline   : one-sentence summary

    The score is intentionally a simple heuristic — combine the most
    informative signals with sensible bounds.
    """
    pieces = []

    # Mayer: bottom_buy=10, fair=30, expensive=65, top_warning=90
    s_mayer = {
        "bottom_buy":   10,
        "fair":         30,
        "expensive":    65,
        "top_warning":  90,
        "insufficient_data": None,
        "unknown": None,
    }.get(mayer.get("status"))

    # 200w MA distance: extreme_below=5, below=20, normal=50, above=75, extreme_above=95
    s_200w = {
        "extreme_below": 5,
        "below_floor":   20,
        "normal":        50,
        "above_typical": 75,
        "extreme_above": 95,
        "insufficient_data": None,
        "no_data":       None,
    }.get(ma_200w.get("status"))

    # Pi Cycle: far=20, normal=45, approach=80, top_signal=98, post_top=40
    s_pi = {
        "far":                  20,
        "normal":               45,
        "approach":             80,
        "top_signal":           98,
        "post_top":             40,
        "insufficient_data":    None,
        "unknown":              None,
    }.get(pi.get("status"))

    # Cycle phase adjustment (later cycle = higher risk in final year)
    phase_adj = {
        "early_bull":         -10,
        "mid_bull":           0,
        "late_bull_euphoria": +20,
        "distribution_top":   +25,
        "bear_market":        -5,
        "accumulation":       -15,
        "approaching_next":   -20,
    }.get(cycle_pos.get("phase"), 0)

    available = [s for s in (s_mayer, s_200w, s_pi) if s is not None]
    if not available:
        return {
            "score": None,
            "verdict": "unknown",
            "headline": "Insufficient data to score cycle risk",
        }

    raw = sum(available) / len(available) + phase_adj
    score = max(0, min(100, int(round(raw))))

    if score < 20:
        verdict = "deep_value"
    elif score < 40:
        verdict = "bear_bottom"
    elif score < 55:
        verdict = "fair_value"
    elif score < 75:
        verdict = "bull_territory"
    elif score < 90:
        verdict = "euphoria"
    else:
        verdict = "cycle_top"

    headlines = {
        "deep_value":   "Multiple cycle indicators are flashing 'cheap' — historically a strong accumulation zone",
        "bear_bottom":  "Cycle indicators suggest we are near or in a bear-market bottom — typically a slow-burn zone",
        "fair_value":   "Cycle indicators sit in neutral territory — neither cheap nor stretched",
        "bull_territory": "Cycle indicators are elevated — bull market is in force, but not extreme",
        "euphoria":     "Cycle indicators signal euphoria — historically the late stage of a bull market",
        "cycle_top":    "Cycle indicators are in extreme territory — historically the top of the cycle",
    }

    return {
        "score": score,
        "verdict": verdict,
        "headline": headlines[verdict],
        "components": {
            "mayer_score": s_mayer,
            "ma_200w_score": s_200w,
            "pi_cycle_score": s_pi,
            "phase_adjustment": phase_adj,
        },
    }


def compute_full_btc_cycle_snapshot(
    prices: pd.Series,
    current_block: Optional[int] = None,
) -> dict:
    """Convenience: run every cycle metric and return one big snapshot dict."""
    prices = _to_naive_dt_series(prices)
    mayer = get_mayer_multiple(prices)
    ma_200w = get_200w_ma(prices)
    pi = get_pi_cycle_signals(prices)
    distance = get_distance_from_extremes(prices)
    vols = get_volatility_windows(prices)
    cycle_pos = get_cycle_position(current_block=current_block, prices=prices)
    summary = interpret_cycle_risk(mayer, ma_200w, pi, distance, cycle_pos)

    return {
        "current_price_usd": get_current_price(prices),
        "data_points": int(len(prices)),
        "start_date": prices.index[0].strftime("%Y-%m-%d") if not prices.empty else None,
        "end_date":   prices.index[-1].strftime("%Y-%m-%d") if not prices.empty else None,
        "mayer_multiple":  mayer,
        "ma_200w":         ma_200w,
        "pi_cycle":        pi,
        "distance":        distance,
        "volatility":      vols,
        "cycle_position":  cycle_pos,
        "risk_summary":    summary,
    }
