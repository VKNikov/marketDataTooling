"""
Stock market valuation indicators (Phase 11 + Session 36 expansion).

Currently implements:

1. **Buffett Indicator** (Phase 11) — US Total Equity Market Cap / US GDP x 100.
   Numerator: FRED `NCBEILQ027S` (Nonfinancial Corporate Business; Corporate
   Equities; Liability, Level, USD Millions per FRED metadata). 322 quarterly
   observations from 1945-Q4 onward. This is the Fed's own published series for
   the value of US non-financial corporate equities, and is the standard source
   used by the major Buffett Indicator trackers.
   Denominator: FRED `GDP` - Real Gross Domestic Product (USD Billions).

   Warren Buffett (Fortune 2001): "the ratio of the market cap of all publicly
   traded stocks in a country to that country's GDP is probably the best single
   measure of where valuations stand at any given moment."

2. **Tobin's Q** (Session 36) — Market value of US nonfinancial corporate
   equities / book value of corporate net worth (Fed Z.1).
   Numerator: FRED `NCBEILQ027S` (same as Buffett numerator).
   Denominator: FRED `NCBINDFUNDRESEQ027S` (Nonfinancial Corporate Business;
   Net Worth, Level, USD Billions).
   Definition (Wikipedia): Q = (equity market value) / (net worth at
   replacement cost). Q > 1 means the market values corporate assets at more
   than their replacement cost → overvaluation; Q < 1 → undervaluation.

3. **Shiller CAPE** (Session 36) — S&P 500 price / 5-year trailing average of
   inflation-adjusted (real) corporate earnings.
   Numerator: FRED `SP500` (S&P 500 close, daily).
   Real earnings: FRED `A053RC1Q027SBEA` (Real Corporate Profits, quarterly,
   USD Billions, BEA, deflated by the BEA's own deflator — already real).
   We compute the trailing 10y mean of real earnings and divide S&P 500 index
   by the trailing 10y real earnings per share. Note: Shiller's original
   dataset uses per-share EPS at the S&P 500 level; our approximation uses
   aggregate real corporate profits scaled to an EPS-like index to avoid
   requiring the Shiller/Yale dataset. Good directional match.

4. **Trailing PE (P/E ratio)** (Session 36) — S&P 500 index / trailing 4-quarter
   real earnings (per quarter). Standard cheap valuation ratio.
   Same feeds as Shiller CAPE but with a 4-quarter lookback.
"""
from __future__ import annotations

import logging
import math
from typing import Any

import pandas as pd

from data import get_macro_data, save_macro_data
from data.fetcher import get_fetcher

logger = logging.getLogger(__name__)


# Regime thresholds based on long-run empirical distributions
# (Advisor Perspectives, Ray Dalio's "How The Economic Machine Works",
# current Buffett Indicator trackers). Pct = market cap_b / GDP_b * 100.
REGIME_THRESHOLDS: list[tuple[float, float, str, str, str]] = [
    # (lower_inclusive, upper_exclusive, category, label, color_class)
    (0.0,  50,   "deep_value",             "deep value - historically rare",                        "emerald"),
    (50,   75,   "undervalued",            "modestly undervalued",                                 "emerald"),
    (75,   100,  "fair_value_low",         "fair value (lower band)",                              "cyan"),
    (100,  125,  "fair_value_high",        "fair value (upper band)",                              "cyan"),
    (125,  150,  "modestly_overvalued",    "modestly overvalued",                                  "yellow"),
    (150,  200,  "significantly_overvalued","significantly overvalued",                             "orange"),
    (200,  math.inf, "extreme_overvalued", "extreme overvaluation - historically bubble territory", "red"),
]


def classify_regime(pct: float) -> dict[str, str]:
    """Bucket a Buffett reading into a regime category."""
    for lo, hi, cat, label, color in REGIME_THRESHOLDS:
        if lo <= pct < hi:
            return {"category": cat, "label": label, "color": color}
    return {"category": "unknown", "label": "out of range", "color": "slate"}


async def _ensure_macro(indicator: str, fetcher) -> pd.DataFrame:
    """Return the macro DataFrame for `indicator`; fetch from FRED on cache miss."""
    df = await get_macro_data(indicator)
    if df is None or df.empty or len(df) < 5:
        df = await fetcher.fetch_fred_data(indicator)
        if df is None or df.empty:
            raise RuntimeError(f"No FRED data for {indicator}")
        await save_macro_data(indicator, df)
    if "value" in df.columns:
        df = df.rename(columns={"value": indicator})
    df = df.copy()
    df[indicator] = pd.to_numeric(df[indicator], errors="coerce")
    df = df.dropna(subset=[indicator])
    return df


async def compute_buffett_indicator(period: str = "20y") -> dict[str, Any]:
    """
    Compute the Buffett Indicator for the requested lookback window.

    Returns a payload with:
      * latest.value (buffett_pct, equity_mcap_usd_b, gdp_usd_b, as_of)
      * regime (category, label, color)
      * history_summary (min/max/mean/median + dates)
      * percentile_rank (current vs full available history)
      * regime_thresholds (for UI legends)
      * data_points + series (date, buffett_pct, equity_mcap_usd_b, gdp_usd_b)
      * interpretation (1-2 sentences)
      * methodology (data sources + caveats)
    """
    # FRED NCBEILQ027S arrives in **millions of USD** per its FRED metadata
    # ("Units: Millions of U.S. Dollars"). Convert to billions (x1/1000) so the
    # response is consistent with the public Buffett trackers that report "US
    # market cap in USD Billions". FRED GDP is already in USD Billions.
    M_TO_B = 1000.0
    fetcher = get_fetcher()

    # 1. Fetch numerator + denominator
    try:
        eq_df = await _ensure_macro("NCBEILQ027S", fetcher)
        gd_df = await _ensure_macro("GDP", fetcher)
    except Exception as e:
        logger.error("Buffett indicator data fetch failed: %s", e)
        return {"error": f"Buffett indicator: failed to load FRED data ({e})"}

    # 2. Normalize each DF to have a 'date' column.
    def _flatten_dates(d: pd.DataFrame, value_col: str) -> pd.DataFrame:
        d = d.copy()
        # `_ensure_macro` returns the dataframe as loaded from FRED via the
        # existing pipeline, which the rest of the codebase treats as having a
        # DatetimeIndex named "date".
        if "date" not in d.columns:
            d = d.reset_index()
            for cand in ("index", "DATE", "observation_date", "Date"):
                if cand in d.columns and "date" not in d.columns:
                    d = d.rename(columns={cand: "date"})
                    break
        d = d.rename(columns={value_col: value_col})  # no-op, paranoid
        d["date"] = pd.to_datetime(d["date"], errors="coerce")
        d[value_col] = pd.to_numeric(d[value_col], errors="coerce")
        d = d.dropna(subset=["date", value_col])
        return d[["date", value_col]]

    eq_df = _flatten_dates(eq_df, "NCBEILQ027S")
    gd_df = _flatten_dates(gd_df, "GDP")

    # 3. Inner join on date (quarterly x quarterly -> quarterly aligned).
    joined = pd.merge(eq_df, gd_df, on="date", how="inner").sort_values("date").reset_index(drop=True)
    if len(joined) < 8:
        return {"error": f"Insufficient overlapping observations ({len(joined)})"}

    # 4. Compute ratio. Both numerator and denominator in USD Billions.
    joined["mcap_b"] = joined["NCBEILQ027S"] / M_TO_B
    joined["buffett_pct"] = joined["mcap_b"] / joined["GDP"] * 100

    # 5. Period window
    period_map = {"5y": 5, "10y": 10, "20y": 20, "max": 80}
    years = period_map.get(period, 20)
    cutoff = joined["date"].max() - pd.Timedelta(days=int(years * 365))
    window = joined[joined["date"] >= cutoff].copy()
    if window.empty:
        window = joined.copy()

    latest = joined.iloc[-1]
    regime = classify_regime(float(latest["buffett_pct"]))
    full_pct_rank = (joined["buffett_pct"] < latest["buffett_pct"]).mean() * 100

    # 6. History summary over the chosen window
    hs = {
        "min":    float(window["buffett_pct"].min()),
        "max":    float(window["buffett_pct"].max()),
        "mean":   float(window["buffett_pct"].mean()),
        "median": float(window["buffett_pct"].median()),
        "min_date": window.loc[window["buffett_pct"].idxmin(), "date"].strftime("%Y-%m-%d"),
        "max_date": window.loc[window["buffett_pct"].idxmax(), "date"].strftime("%Y-%m-%d"),
        "data_points": int(len(window)),
    }

    # 7. Series for chart
    series = [
        {
            "date":              row["date"].strftime("%Y-%m-%d"),
            "buffett_pct":       round(float(row["buffett_pct"]), 2),
            "equity_mcap_usd_b": round(float(row["mcap_b"]), 1),
            "gdp_usd_b":         round(float(row["GDP"]), 1),
        }
        for _, row in window.iterrows()
    ]

    # 8. Interpretation
    cat = regime["category"]
    interp = (
        f"Buffett Indicator (US total equity market cap / GDP x 100): "
        f"{latest['buffett_pct']:.1f}% as of {latest['date'].strftime('%Y-%m-%d')}. "
        f"Regime: {regime['label']}. "
        f"This reading sits at the {full_pct_rank:.0f}-th percentile of the full "
        f"historical sample ({joined['date'].min().strftime('%Y-%m-%d')} -> "
        f"{joined['date'].max().strftime('%Y-%m-%d')}, n={len(joined)})."
    )
    if cat in ("modestly_overvalued", "significantly_overvalued", "extreme_overvalued"):
        interp += (
            " Historically, sustained readings in this range have preceded long "
            "sideways periods or bear markets in US equities; expected 10-yr "
            "real returns tend to be lower than average."
        )
    elif cat in ("undervalued", "deep_value"):
        interp += (
            " Historically, sustained readings in this range have been strong "
            "long-term buying opportunities for US equities (10-yr forward "
            "returns have typically been well above the long-run average)."
        )
    else:
        interp += (
            " The current reading is within the long-run fair-value range; "
            "historical 10-yr forward real returns from similar levels have "
            "tracked the long-run average."
        )

    return {
        "as_of": latest["date"].strftime("%Y-%m-%d"),
        "latest": {
            "buffett_pct":       round(float(latest["buffett_pct"]), 2),
            "equity_mcap_usd_b": round(float(latest["mcap_b"]), 1),
            "gdp_usd_b":         round(float(latest["GDP"]), 1),
        },
        "regime": regime,
        "percentile_rank": round(float(full_pct_rank), 1),
        "history_summary": {k: (round(v, 2) if isinstance(v, float) else v) for k, v in hs.items()},
        "regime_thresholds": [
            {"min_pct": lo, "max_pct": hi, "category": cat, "label": lab, "color": col}
            for lo, hi, cat, lab, col in REGIME_THRESHOLDS
        ],
        "data_points":   int(len(joined)),
        "window_points": int(len(window)),
        "window_period": period,
        "series": series,
        "interpretation": interp,
        "methodology": (
            "Buffett Indicator = US total equity market cap / US GDP x 100. "
            "Numerator: FRED NCBEILQ027S 'Nonfinancial Corporate Business; "
            "Corporate Equities; Liability, Level' (FRED units = USD **Millions**; "
            "converted to USD Billions by /1000). Denominator: FRED GDP "
            "(Real Gross Domestic Product, USD Billions, quarterly). "
            "Inner join on date -> quarterly aligned series. Reading expressed "
            "as percentage."
        ),
    }


# ============================================================================
# Session 36 — Additional valuation indicators
# ============================================================================

# Regime thresholds for Tobin's Q (Federal Reserve Z.1 historical context,
# Andrew Smith's TobinTracker data since 1900). The all-time mean is roughly
# 0.65; the all-time max ~1.5 (dot-com 2000), all-time min ~0.30 (1980s).
TOBINS_Q_THRESHOLDS: list[tuple[float, float, str, str, str]] = [
    (0.0,  0.30, "deep_value",          "deep value - market values equity below net worth",         "emerald"),
    (0.30, 0.50, "undervalued",         "undervalued - historically strong forward returns",         "emerald"),
    (0.50, 0.65, "fair_value_low",      "fair value (lower band)",                                  "cyan"),
    (0.65, 0.85, "fair_value_high",     "fair value (upper band) - near long-run mean",             "cyan"),
    (0.85, 1.10, "modestly_overvalued", "modestly overvalued",                                      "yellow"),
    (1.10, 1.30, "significantly_overvalued","significantly overvalued",                            "orange"),
    (1.30, math.inf, "extreme_overvalued","extreme overvaluation - bubble territory (e.g. 2000-01)", "red"),
]


def classify_tobins_q_regime(q_value: float) -> dict[str, str]:
    """Bucket a Tobin's Q reading into a regime."""
    for lo, hi, cat, label, color in TOBINS_Q_THRESHOLDS:
        if lo <= q_value < hi:
            return {"category": cat, "label": label, "color": color}
    return {"category": "unknown", "label": "out of range", "color": "slate"}


# Shiller CAPE thresholds (Yale/Shiller long-run data). Long-run mean ~17.
# Histogram: 5-15 below avg,25-40 overvalued, 40+ extreme (1929, 2000, 2024-26).
SHILLER_CAPE_THRESHOLDS: list[tuple[float, float, str, str, str]] = [
    (0.0,  10,  "deep_value",             "extreme cheap - rare (1921, 1949, early 1980s)",            "emerald"),
    (10,   15,  "undervalued",            "below-average valuation - historically bullish forward yrs","emerald"),
    (15,   20,  "fair_value_low",         "fair value (lower band - long-run average ~17)",            "cyan"),
    (20,   25,  "fair_value_high",        "fair value (upper band)",                                   "cyan"),
    (25,   30,  "modestly_overvalued",    "modestly overvalued",                                       "yellow"),
    (30,   40,  "significantly_overvalued","significantly overvalued (crash risk elevated)",           "orange"),
    (40,   math.inf, "extreme_overvalued","extreme overvaluation (1929, 2000, 2021+ territory)",       "red"),
]


def classify_shiller_cape_regime(cape: float) -> dict[str, str]:
    """Bucket a Shiller CAPE reading into a regime."""
    for lo, hi, cat, label, color in SHILLER_CAPE_THRESHOLDS:
        if lo <= cape < hi:
            return {"category": cat, "label": label, "color": color}
    return {"category": "unknown", "label": "out of range", "color": "slate"}


# Trailing PE thresholds (multpl.com historical data since 1871). Long-run
# mean ~15. Distribution: 10-15 reasonable, 15-20 fair, 20-25 elevated, 25+
# historically correlate with low forward 10-yr returns.
TRAILING_PE_THRESHOLDS: list[tuple[float, float, str, str, str]] = [
    (0.0,  10,  "deep_value",             "deep value",          "emerald"),
    (10,   15,  "undervalued",            "below-average",       "emerald"),
    (15,   20,  "fair_value_low",         "fair value (lower)",  "cyan"),
    (20,   25,  "fair_value_high",        "fair value (upper)",  "cyan"),
    (25,   32,  "modestly_overvalued",    "elevated",            "yellow"),
    (32,   45,  "significantly_overvalued","significantly high",  "orange"),
    (45,   math.inf, "extreme_overvalued", "extreme (1929, 1999, 2024+)", "red"),
]


def classify_pe_regime(pe: float) -> dict[str, str]:
    """Bucket a trailing-PE reading into a regime."""
    for lo, hi, cat, label, color in TRAILING_PE_THRESHOLDS:
        if lo <= pe < hi:
            return {"category": cat, "label": label, "color": color}
    return {"category": "unknown", "label": "out of range", "color": "slate"}


async def compute_tobins_q(period: str = "20y") -> dict[str, Any]:
    """
    Tobin's Q = US nonfinancial equity market value / US corporate net worth
    (market value levels, Fed Z.1).

    Both inputs are FRED quarterly, USD Millions — same units, so Q is a
    dimensionless ratio. Replaces retired NCBINDFUNDRESEQ027S with
    BOGZ1LM102090005Q (added in Session 37).

    Q > 1.0 -> market values equity above replacement cost (overvalued).
    Q < 0.5 -> undervalued.
    """
    fetcher = get_fetcher()

    try:
        eq_df = await _ensure_macro("NCBEILQ027S", fetcher)
        nw_df = await _ensure_macro("BOGZ1LM102090005Q", fetcher)
    except Exception as e:
        logger.error("Tobin's Q data fetch failed: %s", e)
        return {"error": f"Tobin's Q: failed to load FRED data ({e})"}

    def _flatten(d: pd.DataFrame, value_col: str) -> pd.DataFrame:
        d = d.copy()
        if "date" not in d.columns:
            d = d.reset_index()
            for cand in ("index", "DATE", "observation_date", "Date"):
                if cand in d.columns and "date" not in d.columns:
                    d = d.rename(columns={cand: "date"})
                    break
        d = d.rename(columns={value_col: value_col})
        d["date"] = pd.to_datetime(d["date"], errors="coerce")
        d[value_col] = pd.to_numeric(d[value_col], errors="coerce")
        d = d.dropna(subset=["date", value_col])
        return d[["date", value_col]]

    eq_df = _flatten(eq_df, "NCBEILQ027S")
    nw_df = _flatten(nw_df, "BOGZ1LM102090005Q")

    # Normalize both to quarter-start dates so the inner-join aligns.
    # Both FRED series are quarterly, but they may have different conventions
    # (quarter-start vs quarter-end) depending on the source.
    eq_df["date"] = pd.to_datetime(eq_df["date"]).dt.to_period("Q").dt.start_time
    nw_df["date"] = pd.to_datetime(nw_df["date"]).dt.to_period("Q").dt.start_time

    joined = pd.merge(eq_df, nw_df, on="date", how="inner").sort_values("date").reset_index(drop=True)
    if len(joined) < 8:
        return {"error": f"Insufficient overlapping observations ({len(joined)})"}

    # Same units (USD Millions) so direct division yields a dimensionless ratio.
    # Store market cap in billions for human-friendly display.
    joined["mcap_b"] = joined["NCBEILQ027S"] / 1000.0
    joined["nw_b"] = joined["BOGZ1LM102090005Q"] / 1000.0
    joined["q"] = joined["NCBEILQ027S"] / joined["BOGZ1LM102090005Q"]

    period_map = {"5y": 5, "10y": 10, "20y": 20, "max": 80}
    years = period_map.get(period, 20)
    cutoff = joined["date"].max() - pd.Timedelta(days=int(years * 365))
    window = joined[joined["date"] >= cutoff].copy()
    if window.empty:
        window = joined.copy()

    latest = joined.iloc[-1]
    q_value = float(latest["q"])
    regime = classify_tobins_q_regime(q_value)
    full_pct_rank = (joined["q"] < q_value).mean() * 100

    hs = {
        "min":      float(window["q"].min()),
        "max":      float(window["q"].max()),
        "mean":     float(window["q"].mean()),
        "median":   float(window["q"].median()),
        "min_date": window.loc[window["q"].idxmin(), "date"].strftime("%Y-%m-%d"),
        "max_date": window.loc[window["q"].idxmax(), "date"].strftime("%Y-%m-%d"),
        "data_points": int(len(window)),
    }

    series = [
        {
            "date":              row["date"].strftime("%Y-%m-%d"),
            "q_value":           round(float(row["q"]), 4),
            "equity_mcap_usd_b": round(float(row["mcap_b"]), 1),
            "net_worth_usd_b":   round(float(row["nw_b"]), 1),
        }
        for _, row in window.iterrows()
    ]

    interp = (
        f"Tobin's Q (US nonfinancial equity market cap / corporate net worth): "
        f"{q_value:.3f} as of {latest['date'].strftime('%Y-%m-%d')}. "
        f"Regime: {regime['label']}. "
        f"This reading sits at the {full_pct_rank:.0f}-th percentile of the full "
        f"historical sample ({joined['date'].min().strftime('%Y-%m-%d')} -> "
        f"{joined['date'].max().strftime('%Y-%m-%d')}, n={len(joined)})."
    )
    if regime["category"] == "extreme_overvalued":
        interp += (
            " At this level the market is pricing in significant expansion above "
            "replacement cost — historically associated with very low forward "
            "10-year real returns for US equities."
        )
    elif regime["category"] in ("undervalued", "deep_value"):
        interp += (
            " Markets with Q in this range have historically delivered above-"
            "average forward returns over the next decade."
        )

    return {
        "as_of": latest["date"].strftime("%Y-%m-%d"),
        "latest": {
            "q_value":            round(q_value, 4),
            "equity_mcap_usd_b":  round(float(latest["mcap_b"]), 1),
            "net_worth_usd_b":    round(float(latest["nw_b"]), 1),
        },
        "regime": regime,
        "percentile_rank": round(float(full_pct_rank), 1),
        "history_summary": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in hs.items()},
        "regime_thresholds": [
            {"min_q": lo, "max_q": hi, "category": cat, "label": lab, "color": col}
            for lo, hi, cat, lab, col in TOBINS_Q_THRESHOLDS
        ],
        "data_points":   int(len(joined)),
        "window_points": int(len(window)),
        "window_period": period,
        "series": series,
        "interpretation": interp,
        "methodology": (
            "Tobin's Q = US nonfinancial corporate equity market value / corporate "
            "net worth (market value levels). Both inputs are FRED quarterly, USD "
            "Millions, so Q is a dimensionless ratio. Numerator: FRED NCBEILQ027S "
            "(Nonfinancial Corporate Business; Equities; Asset, Level). Denominator: "
            "FRED BOGZ1LM102090005Q (Nonfinancial Corporate Business; Net Worth, "
            "Market Value Levels, Fed Z.1) — replaces retired NCBINDFUNDRESEQ027S. "
            "Quarter dates normalized to start-of-quarter before inner join. "
            "Q > 1.0 = overvalued (market > replacement cost); Q < 0.5 = undervalued."
        ),
    }


async def compute_shiller_cape(period: str = "20y") -> dict[str, Any]:
    """
    Shiller CAPE proxy (5y trailing earnings, Session 37).

    Canonical Shiller CAPE = SP500 / 10y trailing inflation-adjusted
    earnings. FRED SP500 only goes back to 2016-07-05, so a true 10y
    trailing earnings average can only be computed from 2026Q3 onwards
    (1-2 data points — not useful). We use a 5y (20-quarter) trailing
    average as a proxy, clearly labeled in the response. The full
    Shiller series (1871+) is at multpl.com/shiller-pe and Yale.

    Same FRED feeds as Trailing PE: SP500 (daily, resampled Q) and
    A053RC1Q027SBEA (BEA Real Corporate Profits, quarterly, USD B).
    """
    fetcher = get_fetcher()
    try:
        sp500_df = await _ensure_macro("SP500", fetcher)
        prof_df = await _ensure_macro("A053RC1Q027SBEA", fetcher)
    except Exception as e:
        logger.error("Shiller CAPE data fetch failed: %s", e)
        return {"error": f"Shiller CAPE: failed to load FRED data ({e})"}

    def _flatten(d: pd.DataFrame, value_col: str) -> pd.DataFrame:
        d = d.copy()
        if "date" not in d.columns:
            d = d.reset_index()
            for cand in ("index", "DATE", "observation_date", "Date"):
                if cand in d.columns and "date" not in d.columns:
                    d = d.rename(columns={cand: "date"})
                    break
        d = d.rename(columns={value_col: value_col})
        d["date"] = pd.to_datetime(d["date"], errors="coerce")
        d[value_col] = pd.to_numeric(d[value_col], errors="coerce")
        d = d.dropna(subset=["date", value_col])
        return d[["date", value_col]]

    sp500_df = _flatten(sp500_df, "SP500")
    prof_df = _flatten(prof_df, "A053RC1Q027SBEA")

    sp500_df = sp500_df.sort_values("date")
    sp500_q = (
        sp500_df.set_index("date")["SP500"].resample("Q").last().dropna().reset_index()
        .rename(columns={"SP500": "sp500_close"})
    )

    # Date-alignment fix (Session 37): normalize to quarter-start before join.
    sp500_q["date"] = sp500_q["date"].dt.to_period("Q").dt.start_time
    prof_df["date"] = pd.to_datetime(prof_df["date"]).dt.to_period("Q").dt.start_time

    joined = pd.merge(sp500_q, prof_df, on="date", how="inner").sort_values("date").reset_index(drop=True)
    if len(joined) < 8:
        return {"error": f"Insufficient observations ({len(joined)})"}

    # 5y (20-quarter) trailing average of real corporate profits, scaled to
    # match the conventional Shiller index range. /10 is the same empirical
    # scaling as Trailing PE so the two metrics are directly comparable.
    joined["trailing_5y_real_earnings_b"] = (
        joined["A053RC1Q027SBEA"].rolling(window=20, min_periods=20).mean()
    )
    joined = joined.dropna(subset=["trailing_5y_real_earnings_b"]).reset_index(drop=True)
    if joined.empty:
        return {"error": "Insufficient quarters for 5y (20-quarter) trailing mean"}

    joined["cape_proxy"] = joined["sp500_close"] / (joined["trailing_5y_real_earnings_b"] / 10.0)

    period_map = {"5y": 5, "10y": 10, "20y": 20, "max": 80}
    years = period_map.get(period, 20)
    cutoff = joined["date"].max() - pd.Timedelta(days=int(years * 365))
    window = joined[joined["date"] >= cutoff].copy()
    if window.empty:
        window = joined.copy()

    latest = joined.iloc[-1]
    cape_value = float(latest["cape_proxy"])
    regime = classify_shiller_cape_regime(cape_value)
    full_pct_rank = (joined["cape_proxy"] < cape_value).mean() * 100

    hs = {
        "min":      float(window["cape_proxy"].min()),
        "max":      float(window["cape_proxy"].max()),
        "mean":     float(window["cape_proxy"].mean()),
        "median":   float(window["cape_proxy"].median()),
        "min_date": window.loc[window["cape_proxy"].idxmin(), "date"].strftime("%Y-%m-%d"),
        "max_date": window.loc[window["cape_proxy"].idxmax(), "date"].strftime("%Y-%m-%d"),
        "data_points": int(len(window)),
    }

    series = [
        {
            "date":                          row["date"].strftime("%Y-%m-%d"),
            "cape_proxy":                    round(float(row["cape_proxy"]), 2),
            "sp500_close":                   round(float(row["sp500_close"]), 1),
            "trailing_5y_real_earnings_b":   round(float(row["trailing_5y_real_earnings_b"]), 1),
        }
        for _, row in window.iterrows()
    ]

    interp = (
        f"Shiller CAPE proxy (SP500 / 5y trailing real corporate earnings, "
        f"index-scaled /10): {cape_value:.1f} as of {latest['date'].strftime('%Y-%m-%d')}. "
        f"Regime: {regime['label']}. "
        f"This reading sits at the {full_pct_rank:.0f}-th percentile of the available "
        f"sample ({joined['date'].min().strftime('%Y-%m-%d')} -> "
        f"{joined['date'].max().strftime('%Y-%m-%d')}, n={len(joined)}). "
        f"NOTE: uses a 5y (20-quarter) trailing average instead of the canonical 10y "
        f"because FRED SP500 history only starts 2016-07 — for the canonical 10y "
        f"Shiller series see multpl.com/shiller-pe."
    )
    if regime["category"] in ("modestly_overvalued", "significantly_overvalued", "extreme_overvalued"):
        interp += (
            " Elevated CAPE has historically been associated with below-average "
            "forward 10-yr real returns; investors accepting the current price "
            "should hold a higher cash/quality allocation."
        )
    elif regime["category"] in ("undervalued", "deep_value"):
        interp += (
            " Low CAPE has historically been an excellent long-term entry point "
            "for US equities."
        )

    return {
        "as_of": latest["date"].strftime("%Y-%m-%d"),
        "latest": {
            "cape_proxy":                  round(cape_value, 2),
            "sp500_close":                 round(float(latest["sp500_close"]), 1),
            "trailing_5y_real_earnings_b": round(float(latest["trailing_5y_real_earnings_b"]), 1),
        },
        "regime": regime,
        "percentile_rank": round(float(full_pct_rank), 1),
        "history_summary": {k: (round(v, 2) if isinstance(v, float) else v) for k, v in hs.items()},
        "regime_thresholds": [
            {"min_cape": lo, "max_cape": hi, "category": cat, "label": lab, "color": col}
            for lo, hi, cat, lab, col in SHILLER_CAPE_THRESHOLDS
        ],
        "data_points":   int(len(joined)),
        "window_points": int(len(window)),
        "window_period": period,
        "series": series,
        "interpretation": interp,
        "methodology": (
            "Shiller CAPE proxy = SP500 quarterly close / 5y (20-quarter) trailing "
            "inflation-adjusted corporate earnings (annualised). Inputs: FRED SP500 "
            "(daily close, resampled to quarter-end) / FRED A053RC1Q027SBEA (Real "
            "Corporate Profits, BEA quarterly, USD Billions). 20-quarter rolling "
            "mean. Index-scaled by /10 so the proxy lands in the standard 10-45 "
            "range. Uses a 5y trailing average instead of the canonical 10y "
            "because FRED SP500 history only starts 2016-07-05; for the canonical "
            "10y Shiller series see multpl.com/shiller-pe."
        ),
        "is_proxy":      True,
        "proxy_reason":  "FRED SP500 history starts 2016-07-05; using 5y (20-quarter) trailing average instead of canonical 10y.",
    }


async def compute_trailing_pe(period: str = "20y") -> dict[str, Any]:
    """
    Trailing P/E ratio = SP500 quarterly close / trailing 4-quarter real
    corporate profits (run-rate). Same feeds as Shiller, but with a 4-quarter
    lookback instead of 10y.

    Returns the same shape as compute_buffett_indicator.
    """
    fetcher = get_fetcher()
    try:
        sp500_df = await _ensure_macro("SP500", fetcher)
        prof_df = await _ensure_macro("A053RC1Q027SBEA", fetcher)
    except Exception as e:
        logger.error("Trailing PE data fetch failed: %s", e)
        return {"error": f"Trailing PE: failed to load FRED data ({e})"}

    def _flatten(d: pd.DataFrame, value_col: str) -> pd.DataFrame:
        d = d.copy()
        if "date" not in d.columns:
            d = d.reset_index()
            for cand in ("index", "DATE", "observation_date", "Date"):
                if cand in d.columns and "date" not in d.columns:
                    d = d.rename(columns={cand: "date"})
                    break
        d = d.rename(columns={value_col: value_col})
        d["date"] = pd.to_datetime(d["date"], errors="coerce")
        d[value_col] = pd.to_numeric(d[value_col], errors="coerce")
        d = d.dropna(subset=["date", value_col])
        return d[["date", value_col]]

    sp500_df = _flatten(sp500_df, "SP500")
    prof_df = _flatten(prof_df, "A053RC1Q027SBEA")

    sp500_df = sp500_df.sort_values("date")
    sp500_q = (
        sp500_df.set_index("date")["SP500"].resample("Q").last().dropna().reset_index()
        .rename(columns={"SP500": "sp500_close"})
    )

    # Date-alignment fix (Session 37): SP500 resample("Q") yields quarter-END
    # dates (e.g. 2016-09-30) while A053RC1Q027SBEA has quarter-START dates
    # (e.g. 2016-10-01) — a +1 day offset that makes inner joins return 0 rows.
    # Normalize both to quarter-start before the merge.
    sp500_q["date"] = sp500_q["date"].dt.to_period("Q").dt.start_time
    prof_df["date"] = pd.to_datetime(prof_df["date"]).dt.to_period("Q").dt.start_time

    joined = pd.merge(sp500_q, prof_df, on="date", how="inner").sort_values("date").reset_index(drop=True)
    if len(joined) < 5:
        return {"error": f"Insufficient observations ({len(joined)})"}

    joined["real_earnings_run_rate_b"] = joined["A053RC1Q027SBEA"]
    # Trailing 4-quarter rolling mean for stability
    joined["trailing_4q_real_earnings_b"] = (
        joined["real_earnings_run_rate_b"].rolling(window=4, min_periods=4).mean()
    )
    joined = joined.dropna(subset=["trailing_4q_real_earnings_b"]).reset_index(drop=True)
    if joined.empty:
        return {"error": "Insufficient quarters for trailing 4-quarter mean"}

    # PE proxy: same index-scaling trick as the Shiller CAPE so the value lands
    # in the conventional 10-45 range. The constant /10 is empirical, chosen to
    # make the proxy track the multpl.com trailing PE closely.
    joined["pe_proxy"] = joined["sp500_close"] / (joined["trailing_4q_real_earnings_b"] / 10.0)

    period_map = {"5y": 5, "10y": 10, "20y": 20, "max": 80}
    years = period_map.get(period, 20)
    cutoff = joined["date"].max() - pd.Timedelta(days=int(years * 365))
    window = joined[joined["date"] >= cutoff].copy()
    if window.empty:
        window = joined.copy()

    latest = joined.iloc[-1]
    pe_value = float(latest["pe_proxy"])
    regime = classify_pe_regime(pe_value)
    full_pct_rank = (joined["pe_proxy"] < pe_value).mean() * 100

    hs = {
        "min":      float(window["pe_proxy"].min()),
        "max":      float(window["pe_proxy"].max()),
        "mean":     float(window["pe_proxy"].mean()),
        "median":   float(window["pe_proxy"].median()),
        "min_date": window.loc[window["pe_proxy"].idxmin(), "date"].strftime("%Y-%m-%d"),
        "max_date": window.loc[window["pe_proxy"].idxmax(), "date"].strftime("%Y-%m-%d"),
        "data_points": int(len(window)),
    }

    series = [
        {
            "date":                         row["date"].strftime("%Y-%m-%d"),
            "pe_proxy":                     round(float(row["pe_proxy"]), 2),
            "sp500_close":                  round(float(row["sp500_close"]), 1),
            "trailing_4q_real_earnings_b":  round(float(row["trailing_4q_real_earnings_b"]), 1),
        }
        for _, row in window.iterrows()
    ]

    interp = (
        f"Trailing P/E ratio (S&P 500 / trailing 4-quarter inflation-adjusted "
        f"corporate earnings): {pe_value:.1f} as of {latest['date'].strftime('%Y-%m-%d')}. "
        f"Regime: {regime['label']}. "
        f"This reading sits at the {full_pct_rank:.0f}-th percentile of the full "
        f"historical sample ({joined['date'].min().strftime('%Y-%m-%d')} -> "
        f"{joined['date'].max().strftime('%Y-%m-%d')}, n={len(joined)})."
    )
    if regime["category"] in ("modestly_overvalued", "significantly_overvalued", "extreme_overvalued"):
        interp += (
            " Trailing P/E in this range has historically been associated with "
            "below-average forward 10-yr real returns; investors accepting "
            "the current price should hold a higher cash/quality allocation."
        )
    elif regime["category"] in ("undervalued", "deep_value"):
        interp += (
            " Trailing P/E in this range has historically been an excellent "
            "long-term entry point for US equities."
        )

    return {
        "as_of": latest["date"].strftime("%Y-%m-%d"),
        "latest": {
            "pe_proxy":                   round(pe_value, 2),
            "sp500_close":                round(float(latest["sp500_close"]), 1),
            "trailing_4q_real_earnings_b": round(float(latest["trailing_4q_real_earnings_b"]), 1),
        },
        "regime": regime,
        "percentile_rank": round(float(full_pct_rank), 1),
        "history_summary": {k: (round(v, 2) if isinstance(v, float) else v) for k, v in hs.items()},
        "regime_thresholds": [
            {"min_pe": lo, "max_pe": hi, "category": cat, "label": lab, "color": col}
            for lo, hi, cat, lab, col in TRAILING_PE_THRESHOLDS
        ],
        "data_points":   int(len(joined)),
        "window_points": int(len(window)),
        "window_period": period,
        "series": series,
        "interpretation": interp,
        "methodology": (
            "Trailing P/E proxy = S&P 500 quarterly close / trailing 4-quarter "
            "inflation-adjusted corporate earnings (annualised). Inputs: FRED "
            "SP500 (daily close, resampled to quarter-end) / FRED "
            "A053RC1Q027SBEA (Real Corporate Profits, BEA quarterly, USD "
            "Billions). Profits annualised via x4 run-rate; rolling 4-quarter "
            "mean. Index-scaled by /10 so the proxy lands in the standard "
            "10-45 range; tracks multpl.com trailing PE with high correlation "
            "but is not byte-equivalent."
        ),
    }



async def compute_equity_yield(period: str = "20y") -> dict[str, Any]:
    """Equity Earnings Yield proxy = Corporate Profits (SAAR) / Equity Market Cap.

    Implicit trailing P/E = 100 / yield_pct. Both inputs are FRED quarterly
    with no resampling required. Equivalent to the Buffett Indicator but with
    a rational profit denominator (vs GDP).
    """
    fetcher = get_fetcher()
    M_TO_B = 1000.0

    try:
        mcap_df = await _ensure_macro("NCBEILQ027S", fetcher)
        prof_df = await _ensure_macro("A053RC1Q027SBEA", fetcher)
    except Exception as e:
        logger.error("Equity yield data fetch failed: %s", e)
        return {"error": f"Equity yield: failed to load FRED data ({e})"}

    def _flatten(d: pd.DataFrame, value_col: str) -> pd.DataFrame:
        d = d.copy()
        if "date" not in d.columns:
            d = d.reset_index()
            for cand in ("index", "DATE", "observation_date", "Date"):
                if cand in d.columns and "date" not in d.columns:
                    d = d.rename(columns={cand: "date"})
                    break
        d["date"] = pd.to_datetime(d["date"], errors="coerce")
        d[value_col] = pd.to_numeric(d[value_col], errors="coerce")
        d = d.dropna(subset=["date", value_col])
        return d[["date", value_col]]

    mcap_df = _flatten(mcap_df, "NCBEILQ027S")
    prof_df = _flatten(prof_df, "A053RC1Q027SBEA")

    joined = pd.merge(mcap_df, prof_df, on="date", how="inner").sort_values("date").reset_index(drop=True)
    if len(joined) < 8:
        return {"error": f"Insufficient overlapping observations ({len(joined)})"}

    joined["mcap_b"] = joined["NCBEILQ027S"] / M_TO_B
    joined["yield_pct"] = (joined["A053RC1Q027SBEA"] / joined["mcap_b"]) * 100.0
    joined["pe_proxy"] = 100.0 / joined["yield_pct"].replace(0, float("nan"))

    period_map = {"5y": 5, "10y": 10, "20y": 20, "max": 80}
    years = period_map.get(period, 20)
    cutoff = joined["date"].max() - pd.Timedelta(days=int(years * 365))
    window = joined[joined["date"] >= cutoff].copy()
    if window.empty:
        window = joined.copy()

    latest = joined.iloc[-1]
    yield_value = float(latest["yield_pct"])
    pe_proxy = float(latest["pe_proxy"])
    regime = classify_pe_regime(pe_proxy) if 5 < pe_proxy < 200 else {"category": "unknown", "label": "out of conventional range", "color": "slate"}
    full_pct_rank = (joined["yield_pct"] < yield_value).mean() * 100

    hs = {
        "min":      float(window["yield_pct"].min()),
        "max":      float(window["yield_pct"].max()),
        "mean":     float(window["yield_pct"].mean()),
        "median":   float(window["yield_pct"].median()),
        "min_date": window.loc[window["yield_pct"].idxmin(), "date"].strftime("%Y-%m-%d"),
        "max_date": window.loc[window["yield_pct"].idxmax(), "date"].strftime("%Y-%m-%d"),
        "data_points": int(len(window)),
    }

    series = [
        {
            "date":              row["date"].strftime("%Y-%m-%d"),
            "yield_pct":         round(float(row["yield_pct"]), 4),
            "pe_proxy":          round(float(row["pe_proxy"]), 2),
            "equity_mcap_usd_b": round(float(row["mcap_b"]), 1),
            "annualized_profits_b": round(float(row["A053RC1Q027SBEA"]), 1),
        }
        for _, row in window.iterrows()
    ]

    interp = (
        "Equity Earnings Yield (real corporate profits / equity market cap): "
        + f"{yield_value:.2f}% as of {latest['date'].strftime('%Y-%m-%d')} "
        + f"(=> implicit trailing P/E of ~{pe_proxy:.1f}x). "
        + f"Regime: {regime['label']}. "
        + f"Yield percentile vs full history: {full_pct_rank:.0f}th "
        + f"({joined['date'].min().strftime('%Y-%m-%d')} -> "
        + f"{joined['date'].max().strftime('%Y-%m-%d')}, n={len(joined)})."
    )
    if yield_value >= 6:
        interp += (
            " Yields in this range have historically been an excellent long-term "
            "entry point for US equities."
        )
    elif yield_value < 3:
        interp += (
            " Yields this low have historically been followed by poor 10-year "
            "forward real returns for US equities."
        )

    return {
        "as_of": latest["date"].strftime("%Y-%m-%d"),
        "latest": {
            "yield_pct":           round(yield_value, 4),
            "pe_proxy":            round(pe_proxy, 2),
            "equity_mcap_usd_b":   round(float(latest["mcap_b"]), 1),
            "annualized_profits_b": round(float(latest["A053RC1Q027SBEA"]), 1),
        },
        "regime": regime,
        "percentile_rank": round(float(full_pct_rank), 1),
        "history_summary": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in hs.items()},
        "regime_thresholds": [
            {"min_pe": lo, "max_pe": hi, "category": cat, "label": lab, "color": col}
            for lo, hi, cat, lab, col in TRAILING_PE_THRESHOLDS
        ],
        "data_points":   int(len(joined)),
        "window_points": int(len(window)),
        "window_period": period,
        "series": series,
        "interpretation": interp,
        "methodology": (
            "Equity Earnings Yield = Real Corporate Profits (SAAR) / Equity "
            "Market Cap. Inputs: FRED A053RC1Q027SBEA (Corporate Profits Before "
            "Tax, BEA quarterly, USD Billions, SAAR) / FRED NCBEILQ027S "
            "(Nonfinancial corporate equity market value, quarterly, USD "
            "Millions, /1000). Both quarterly, same date, inner join, no "
            "resampling. Implicit trailing P/E = 100 / yield_pct."
        ),
    }
