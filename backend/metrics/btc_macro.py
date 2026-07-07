"""
BTC Macro Overlay — situate Bitcoin's price cycle within the macro backdrop.

Computes:
  * Aligned monthly time-series for BTC price + 3 key macro indicators:
      - CPI (level + 12-month YoY % change)
      - FEDFUNDS (Federal Funds Rate, %)
      - DXY_FRED (Trade-Weighted USD Index, level)
  * Correlations: BTC vs each macro over 90d / 365d / full-period windows
    (computed on monthly returns, so the windows count months not days)
  * A simple macro-regime classifier: feeds stance (cutting/hiking/holding),
    inflation (low/normal/elevated), and dollar (weak/normal/strong) into
    a one-line verdict + an interpretation paragraph for the UI.

This is the open-data analogue of the "macro overlay" charts used by sites
like IntoTheCryptoverse — it answers "given the macro backdrop, is BTC
fighting tailwinds or headwinds right now?"

Data sources (all free, no API keys):
  * BTC-USD daily closes: yfinance
  * CPI / FEDFUNDS / DXY_FRED: FRED public CSV endpoint
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Default macro set
# ---------------------------------------------------------------------------

DEFAULT_MACROS = ["CPI", "FEDFUNDS", "DXY_FRED"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _tz_strip(s: pd.Series) -> pd.Series:
    """Drop tz from the index so we can do naive comparisons downstream."""
    if s.empty:
        return s
    if hasattr(s.index, "tz") and s.index.tz is not None:
        s = s.copy()
        s.index = s.index.tz_localize(None)
    return s


def _monthly(df: pd.Series) -> pd.Series:
    """Resample to month-end (last observation of each month)."""
    return df.resample("ME").last().dropna()


def _returns(s: pd.Series) -> pd.Series:
    """Monthly % change."""
    return s.pct_change(fill_method=None).dropna()


def _align_monthly(a: pd.Series, b: pd.Series) -> tuple[pd.Series, pd.Series]:
    """
    Resample both to month-end (last observation of each calendar month),
    then align on the intersection of their indices. FRED data is month-start
    while BTC is daily — normalising to month-end gives a common axis.
    """
    a_m = _monthly(a)
    b_m = _monthly(b)
    common = a_m.index.intersection(b_m.index)
    if len(common) < 4:
        return a_m, b_m
    return a_m.loc[common], b_m.loc[common]


def _safe_corr(x: pd.Series, y: pd.Series) -> Optional[float]:
    """Correlation that returns None if either series has zero variance."""
    if len(x) < 4 or len(y) < 4:
        return None
    # std==0 means constant series → correlation undefined
    if float(x.std(ddof=0)) == 0.0 or float(y.std(ddof=0)) == 0.0:
        return None
    val = float(x.corr(y))
    if val != val:  # NaN check
        return None
    return val


def _rolling_corr(a: pd.Series, b: pd.Series, window: int) -> Optional[float]:
    """Pearson correlation of monthly returns over the last `window` months."""
    a_m, b_m = _align_monthly(a, b)
    if len(a_m) < window + 1 or len(b_m) < window + 1:
        return None
    ra = _returns(a_m).iloc[-window:]
    rb = _returns(b_m).iloc[-window:]
    if len(ra) < 4 or len(rb) < 4:
        return None
    common = ra.index.intersection(rb.index)
    if len(common) < 4:
        return None
    return _safe_corr(ra.loc[common], rb.loc[common])


def _full_corr(a: pd.Series, b: pd.Series) -> Optional[float]:
    a_m, b_m = _align_monthly(a, b)
    ra, rb = _returns(a_m), _returns(b_m)
    common = ra.index.intersection(rb.index)
    if len(common) < 4:
        return None
    return _safe_corr(ra.loc[common], rb.loc[common])


# ---------------------------------------------------------------------------
# Status classification helpers (used in `summarise_macro`)
# ---------------------------------------------------------------------------

def _classify_inflation(cpi_yoy_pct: Optional[float]) -> dict:
    """
    Bucket CPI YoY into regimes.
      <1.5%  : low (deflationary pressure or hitting target from below)
      1.5-3%: normal (around Fed target)
      3-5%  : elevated (above target but not extreme)
      >5%   : high (1970s / 2022-style inflationary shock)
    """
    if cpi_yoy_pct is None:
        return {"status": "unknown", "label": "n/a"}
    if cpi_yoy_pct < 1.5:
        return {"status": "low",      "label": "Low (<1.5%)"}
    if cpi_yoy_pct < 3.0:
        return {"status": "normal",   "label": "Normal (1.5–3%)"}
    if cpi_yoy_pct < 5.0:
        return {"status": "elevated", "label": "Elevated (3–5%)"}
    return {"status": "high",          "label": "High (>5%)"}


def _classify_fed_stance(fed_change_pp_12m: Optional[float]) -> dict:
    """
    Bucket 12-month change in Fed Funds Rate.
      <-50bp  : cutting (easing cycle)
      -50..+50bp : holding
      +50..+150bp : hiking (mild)
      >+150bp : hiking (aggressive)
    """
    if fed_change_pp_12m is None:
        return {"status": "unknown", "label": "n/a"}
    pp = fed_change_pp_12m
    if pp < -0.50:
        return {"status": "cutting",        "label": "Cutting (easing)"}
    if pp < 0.50:
        return {"status": "holding",        "label": "Holding (on hold)"}
    if pp < 1.50:
        return {"status": "hiking",         "label": "Hiking"}
    return {"status": "hiking_aggressive",    "label": "Hiking aggressively"}


def _classify_dollar(dxy_change_pct_12m: Optional[float],
                      dxy_level: Optional[float] = None) -> dict:
    """
    Bucket 12-month change in DXY (trade-weighted USD).
      <-3% : weakening
      -3..+3% : stable
      +3..+8% : strengthening
      >+8% : strong dollar regime
    """
    if dxy_change_pct_12m is None:
        return {"status": "unknown", "label": "n/a"}
    p = dxy_change_pct_12m
    if p < -3.0:
        return {"status": "weakening",   "label": "Weakening (<-3%)"}
    if p < 3.0:
        return {"status": "stable",      "label": "Stable (±3%)"}
    if p < 8.0:
        return {"status": "strengthening", "label": "Strengthening (+3–8%)"}
    return {"status": "strong",            "label": "Strong dollar (>+8%)"}


def _regime_to_btc_tailwind(fed: str, inflation: str, dollar: str) -> dict:
    """
    Combine the 3 stances into a single BTC tailwind/headwind call.

    Heuristic (transparent — see tests if you want to tune it):
      Tailwind score: cutting=+2, holding=0, hiking=-1
                      inflation: low/normal=0, elevated=-1, high=-2
                      dollar:    weakening=+1, stable=0, strengthening=-1, strong=-2
    Score > +1: positive; < -1: negative; else: mixed/neutral.
    """
    score = 0
    score += {"cutting": 2, "holding": 0, "hiking": -1,
              "hiking_aggressive": -2, "unknown": 0}.get(fed, 0)
    score += {"low": 0, "normal": 0, "elevated": -1, "high": -2,
              "unknown": 0}.get(inflation, 0)
    score += {"weakening": 1, "stable": 0, "strengthening": -1, "strong": -2,
              "unknown": 0}.get(dollar, 0)

    if score >= 2:
        verdict, tail = "strong_tailwind", "strong_positive"
        desc = "Multiple macro factors are supportive — historically the most bullish backdrop for BTC."
    elif score >= 1:
        verdict, tail = "tailwind", "moderate_positive"
        desc = "Macro mix is net-positive for BTC."
    elif score >= -1:
        verdict, tail = "neutral", "neutral"
        desc = "Macro factors roughly offset each other — no clear tailwind or headwind."
    elif score >= -3:
        verdict, tail = "headwind", "moderate_negative"
        desc = "Macro mix is net-negative for BTC."
    else:
        verdict, tail = "strong_headwind", "strong_negative"
        desc = "Multiple macro factors are restrictive — historically a challenging backdrop for BTC."

    return {"score": score, "verdict": verdict, "btc_tailwind": tail, "description": desc}


# ---------------------------------------------------------------------------
# Main entry points
# ---------------------------------------------------------------------------

def summarise_macro(
    cpi_level: Optional[pd.Series],
    fedfunds_level: Optional[pd.Series],
    dxy_level: Optional[pd.Series],
) -> dict:
    """
    Latest value + 1Y/5Y change for each macro, plus status classification
    and the combined regime verdict.
    """
    out: dict = {"macros": {}, "regime": {}}

    # CPI — also compute 12-month YoY
    if cpi_level is not None and not cpi_level.empty:
        cpi = cpi_level.dropna()
        latest_date = cpi.index[-1]
        latest_val = float(cpi.iloc[-1])

        # YoY % (12 months back)
        yoy_val = None
        if len(cpi) >= 13:
            prior = float(cpi.iloc[-13])
            if prior:
                yoy_val = (latest_val / prior - 1.0) * 100.0

        # 1Y / 5Y change in level
        def _pct_ago(years: float) -> Optional[float]:
            target = latest_date - pd.DateOffset(years=int(years))
            prior = cpi[cpi.index <= target]
            if prior.empty:
                return None
            v0 = float(prior.iloc[-1])
            return (latest_val / v0 - 1.0) * 100.0 if v0 else None

        one_year_pct = _pct_ago(1)
        five_year_pct = _pct_ago(5)

        inflation_cls = _classify_inflation(yoy_val)
        out["macros"]["cpi"] = {
            "key": "CPI",
            "name": "Consumer Price Index",
            "unit": "index",
            "latest_date": latest_date.strftime("%Y-%m-%d"),
            "latest_value": round(latest_val, 2),
            "latest_value_display": f"{latest_val:.2f}",
            "yoy_pct": round(yoy_val, 2) if yoy_val is not None else None,
            "change_1y_pct": round(one_year_pct, 2) if one_year_pct is not None else None,
            "change_5y_pct": round(five_year_pct, 2) if five_year_pct is not None else None,
            **inflation_cls,
        }
    else:
        out["macros"]["cpi"] = None

    # FEDFUNDS — already in % units; report 12m change in percentage points
    if fedfunds_level is not None and not fedfunds_level.empty:
        ff = fedfunds_level.dropna()
        latest_date = ff.index[-1]
        latest_val = float(ff.iloc[-1])

        def _val_ago(months: int) -> Optional[float]:
            target = latest_date - pd.DateOffset(months=months)
            prior = ff[ff.index <= target]
            if prior.empty:
                return None
            return float(prior.iloc[-1])

        v_12m = _val_ago(12)
        change_pp_12m = (latest_val - v_12m) if v_12m is not None else None
        v_60m = _val_ago(60)
        change_pp_5y = (latest_val - v_60m) if v_60m is not None else None

        fed_cls = _classify_fed_stance(change_pp_12m)
        out["macros"]["fedfunds"] = {
            "key": "FEDFUNDS",
            "name": "Federal Funds Rate",
            "unit": "percent",
            "latest_date": latest_date.strftime("%Y-%m-%d"),
            "latest_value": round(latest_val, 2),
            "latest_value_display": f"{latest_val:.2f}%",
            "change_1y_pp": round(change_pp_12m, 2) if change_pp_12m is not None else None,
            "change_5y_pp": round(change_pp_5y, 2) if change_pp_5y is not None else None,
            **fed_cls,
        }
    else:
        out["macros"]["fedfunds"] = None

    # DXY_FRED — index level
    if dxy_level is not None and not dxy_level.empty:
        dxy = dxy_level.dropna()
        latest_date = dxy.index[-1]
        latest_val = float(dxy.iloc[-1])

        def _pct_ago(years: float) -> Optional[float]:
            target = latest_date - pd.DateOffset(years=int(years))
            prior = dxy[dxy.index <= target]
            if prior.empty:
                return None
            v0 = float(prior.iloc[-1])
            return (latest_val / v0 - 1.0) * 100.0 if v0 else None

        one_year_pct = _pct_ago(1)
        five_year_pct = _pct_ago(5)
        dxy_cls = _classify_dollar(one_year_pct)
        out["macros"]["dxy"] = {
            "key": "DXY_FRED",
            "name": "Trade-Weighted USD Index",
            "unit": "index",
            "latest_date": latest_date.strftime("%Y-%m-%d"),
            "latest_value": round(latest_val, 2),
            "latest_value_display": f"{latest_val:.2f}",
            "change_1y_pct": round(one_year_pct, 2) if one_year_pct is not None else None,
            "change_5y_pct": round(five_year_pct, 2) if five_year_pct is not None else None,
            **dxy_cls,
        }
    else:
        out["macros"]["dxy"] = None

    # Combined regime verdict
    fed_status = out["macros"].get("fedfunds", {}).get("status", "unknown")
    infl_status = out["macros"].get("cpi", {}).get("status", "unknown")
    dollar_status = out["macros"].get("dxy", {}).get("status", "unknown")
    regime = _regime_to_btc_tailwind(fed_status, infl_status, dollar_status)

    # Build a one-line headline that names the dominant factor
    fed_label = out["macros"].get("fedfunds", {}).get("label", "n/a")
    infl_label = out["macros"].get("cpi", {}).get("label", "n/a")
    dollar_label = out["macros"].get("dxy", {}).get("label", "n/a")
    headline = f"Fed {fed_label.lower()} · CPI {infl_label.lower()} · USD {dollar_label.lower()}"
    out["regime"] = {
        "headline": headline,
        "fed_stance": fed_status,
        "inflation_regime": infl_status,
        "dollar_regime": dollar_status,
        "btc_tailwind": regime["btc_tailwind"],
        "verdict": regime["verdict"],
        "score": regime["score"],
        "interpretation": regime["description"],
    }
    return out


def compute_macro_correlations(
    btc_monthly: pd.Series,
    cpi_monthly: pd.Series,
    fed_monthly: pd.Series,
    dxy_monthly: pd.Series,
) -> dict:
    """
    BTC vs each macro, 3 windows on monthly returns.

    Windows are in *months* because the macro series are monthly:
      90d  -> 3 months  (very short, noisy)
      365d -> 12 months (1-year trend)
      full -> all months available
    """
    out: dict = {}
    for label, macro in (("cpi", cpi_monthly),
                          ("fedfunds", fed_monthly),
                          ("dxy", dxy_monthly)):
        c3 = _rolling_corr(btc_monthly, macro, 3)
        c12 = _rolling_corr(btc_monthly, macro, 12)
        cF = _full_corr(btc_monthly, macro)
        out[f"btc_vs_{label}"] = {
            "3m":  round(c3, 3)  if c3  is not None else None,
            "12m": round(c12, 3) if c12 is not None else None,
            "full": round(cF, 3) if cF is not None else None,
        }
    return out


def build_macro_timeseries(
    btc_daily: pd.Series,
    cpi_monthly: pd.Series,
    fed_monthly: pd.Series,
    dxy_monthly: pd.Series,
) -> dict:
    """
    Build the aligned payload the chart needs:
      - btc_price:   month-end BTC close (aligned to monthly)
      - cpi:         CPI level + 12m YoY %
      - fedfunds:    Fed Funds level
      - dxy:         DXY level

    All series are restricted to the BTC date window so the payload doesn't
    pull decades of pre-BTC macro history into the chart.
    """
    btc_daily = _tz_strip(btc_daily)
    btc = _monthly(btc_daily)
    if btc.empty:
        return {"btc_price": [], "cpi_level": [], "cpi_yoy_pct": [],
                "fedfunds": [], "dxy": [], "common_index": []}

    start, end = btc.index[0], btc.index[-1]

    def _window(s: pd.Series) -> pd.Series:
        if s is None or s.empty:
            return pd.Series(dtype=float)
        s = _monthly(_tz_strip(s))
        return s[(s.index >= start) & (s.index <= end)]

    cpi = _window(cpi_monthly)
    fed = _window(fed_monthly)
    dxy = _window(dxy_monthly)

    # Build a common monthly index from the union of the 4 monthly series
    all_idx = btc.index.union(cpi.index).union(fed.index).union(dxy.index)
    all_idx = all_idx.sort_values()

    # CPI YoY % needs 12 prior months
    cpi_yoy = cpi.pct_change(periods=12, fill_method=None) * 100.0

    def _series_to_dict(s: pd.Series) -> list[dict]:
        return [
            {"date": d.strftime("%Y-%m-%d"),
             "value": round(float(v), 4) if v is not None and not pd.isna(v) else None}
            for d, v in s.items()
        ]

    return {
        "btc_price": _series_to_dict(btc),
        "cpi_level": _series_to_dict(cpi),
        "cpi_yoy_pct": _series_to_dict(cpi_yoy),
        "fedfunds":    _series_to_dict(fed),
        "dxy":         _series_to_dict(dxy),
        "common_index": [d.strftime("%Y-%m-%d") for d in all_idx],
    }


def compute_macro_context(
    btc_daily: pd.Series,
    cpi_monthly: Optional[pd.Series] = None,
    fed_monthly: Optional[pd.Series] = None,
    dxy_monthly: Optional[pd.Series] = None,
) -> dict:
    """
    One-stop macro-overlay snapshot for the BTC Cycles tab.

    Returns a dict ready to be served as JSON by the API layer.
    """
    btc_daily = _tz_strip(btc_daily)
    if btc_daily.empty:
        return {"error": "No BTC price data available"}

    btc_monthly = _monthly(btc_daily)

    summary = summarise_macro(cpi_monthly, fed_monthly, dxy_monthly)

    if all(s is None or s.empty for s in (cpi_monthly, fed_monthly, dxy_monthly)):
        # No macro data — return what we have
        return {
            "symbol": "BTC-USD",
            "as_of": datetime.utcnow().strftime("%Y-%m-%d"),
            "data_points": int(len(btc_daily)),
            "btc_price_latest_usd": round(float(btc_daily.iloc[-1]), 2),
            "macros": summary["macros"],
            "regime": summary["regime"],
            "correlations": {},
            "timeseries": {"btc_price": []},
            "warning": "No macro data available — only BTC price returned",
        }

    correlations = compute_macro_correlations(
        btc_monthly,
        cpi_monthly if cpi_monthly is not None else pd.Series(dtype=float),
        fed_monthly if fed_monthly is not None else pd.Series(dtype=float),
        dxy_monthly if dxy_monthly is not None else pd.Series(dtype=float),
    )

    timeseries = build_macro_timeseries(
        btc_daily, cpi_monthly, fed_monthly, dxy_monthly
    )

    return {
        "symbol": "BTC-USD",
        "as_of": datetime.utcnow().strftime("%Y-%m-%d"),
        "data_points": int(len(btc_daily)),
        "btc_price_latest_usd": round(float(btc_daily.iloc[-1]), 2),
        "macros": summary["macros"],
        "regime": summary["regime"],
        "correlations": correlations,
        "timeseries": timeseries,
    }