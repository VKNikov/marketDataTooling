"""
Multi-asset cycle analysis (Phase 10).

Provides the algorithms behind the new "Cycles" tab:
  * compute_presidential_phases()    — color-chart any yfinance ticker
                                       by Presidential cycle year
                                       (1=post-election, ..., 4=election).
                                       For BTC the same logic also aligns
                                       with halving cycles.
  * find_similar_periods()           — DTW-based fractal finder.
                                       User picks a template window, we
                                       score all other N-day windows in
                                       history and rank them.
  * dominant_cycles()                — FFT-based dominant cycle detection
                                       on log-returns.
  * compute_macro_context_for_symbol() — symbol-driven macro overlay
                                       (CPI/Fed/DXY), reusing the helpers
                                       from `metrics.btc_macro`.

The macro-overlay function is the only one that touches external macro
data (FRED). The other three are pure math on price series.

All public functions are async because they call
`fetcher.fetch_price_history()` which is async.
"""
from __future__ import annotations

import asyncio
import logging
import math
from datetime import datetime, date
from typing import Optional

import numpy as np
import pandas as pd

from data.fetcher import get_fetcher
from data.us_presidential_dates import (
    PRESIDENTIAL_EVENTS,
    cycle_color_for_year,
    cycle_label_for_year,
    cycle_year_for_date,
)
from data.asset_universe import lookup as _lookup_asset, normalize as _normalize_ticker

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 1. Helpers
# ---------------------------------------------------------------------------

def _zscore(s: pd.Series) -> pd.Series:
    """Subtract mean, divide by std. Returns NaN-safe normalized copy."""
    s = s.astype(float)
    mu = s.mean()
    sd = s.std(ddof=0)
    if not sd or sd == 0 or math.isnan(sd):
        return s - mu
    return (s - mu) / sd


def dtw_distance(a: np.ndarray | list[float], b: np.ndarray | list[float]) -> float:
    """Standard Dynamic Time Warping with L1 cost, vectorised inner loop.

    Distance is returned normalised by max(len(a), len(b)) so values are
    comparable across different template lengths (smaller = more similar).
    Expects raw (NOT pre-normalised) input — caller should z-score both
    sequences first if they're on different scales.

    Complexity is O(N*M) per call. For a 250-bar template vs 1500 candidates
    on a typical CPU the search takes ~3-8 s; we cap candidate count
    upstream to stay under that.
    """
    a_arr = np.asarray(a, dtype=float)
    b_arr = np.asarray(b, dtype=float)
    n, m = len(a_arr), len(b_arr)
    if n == 0 or m == 0:
        return float("inf")
    D = np.full((n + 1, m + 1), np.inf, dtype=float)
    D[0, 0] = 0.0
    for i in range(1, n + 1):
        # vectorised across j: cost = |b - a[i-1]|
        costs = np.abs(b_arr - a_arr[i - 1])                # shape (m,)
        # D[i, j] = costs[j-1] + min(D[i-1, j], D[i, j-1], D[i-1, j-1])
        D[i, 1:m + 1] = costs + np.minimum(
            np.minimum(D[i - 1, 1:m + 1], D[i, 0:m]),
            D[i - 1, 0:m],
        )
    raw = float(D[n, m])
    return raw / max(n, m)


def correlation_distance(a: np.ndarray | list[float], b: np.ndarray | list[float]) -> float:
    """1 - pearson_r, in [0, 2]. Cheap proxy used to pre-rank candidates
    before applying DTW on the top-N. Returns 2.0 if either input has
    zero variance (no similarity)."""
    a_arr = np.asarray(a, dtype=float)
    b_arr = np.asarray(b, dtype=float)
    if a_arr.std(ddof=0) == 0 or b_arr.std(ddof=0) == 0:
        return 2.0
    r = float(np.corrcoef(a_arr, b_arr)[0, 1])
    if math.isnan(r):
        return 2.0
    return 1.0 - r


# ---------------------------------------------------------------------------
# 2. Presidential-cycle overlay
# ---------------------------------------------------------------------------

async def compute_presidential_phases(
    symbol: str,
    period: str = "10y",
    today: Optional[date] = None,
) -> dict:
    """
    For each trading day in the period, compute the Presidential cycle
    year (1-4) using the date mapping in `us_presidential_dates.py`.

    Returns:
      * `events`         — full election+inauguration list with cycle-year tags
                           (useful for vertical line markers in the UI).
      * `phase_summary`  — per-year avg return / vol / max DD since 1928
                           (or since available data).
      * `current_phase`  — the cycle year of `today` (or as_of date).
      * `closes`         — close price series zipped with phase color.
                           Sparse — one row per (year, cycle_year) combo
                           so the UI can build zone rectangles without
                           needing every bar.
      * `as_of`          — date of last data point.

    Note: for non-US-equity tickers (e.g. BTC, GC=F), the cycle still
    decorates the chart but the "average return by year" statistics
    only apply to US-listed indexes. We compute them anyway and let
    the UI decide whether to surface them.
    """
    today = today or date.today()
    fetcher = get_fetcher()
    df = await fetcher.fetch_price_history(symbol, period=period)
    if df is None or df.empty:
        return {"error": f"No price data for {symbol} ({period})"}

    if not isinstance(df.index, pd.DatetimeIndex):
        # Reindex by date if we have a column
        if "date" in df.columns:
            df = df.set_index(pd.to_datetime(df["date"]))
        else:
            df.index = pd.to_datetime(df.index)
    # Strip timezone if present
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)

    # Map each bar date to cycle year
    cycle_years = []
    for d in df.index:
        cy = cycle_year_for_date(d.strftime("%Y-%m-%d"))
        cycle_years.append(cy)
    df["cycle_year"] = cycle_years

    # Per-year aggregates from the available data
    by_year_stats: dict[int, dict] = {}
    for cy in (1, 2, 3, 4):
        sub = df[df["cycle_year"] == cy]
        if sub.empty:
            by_year_stats[cy] = {"label": cycle_label_for_year(cy),
                                  "color": cycle_color_for_year(cy),
                                  "n_bars": 0,
                                  "n_cycles": 0,
                                  "avg_return_pct": None,
                                  "avg_vol_pct":      None,
                                  "max_dd_pct":       None}
            continue
        # Per-cycle returns: take the close on the last bar of each cycle
        # year and pair with the first bar of the same cycle year
        starts = []
        ends   = []
        # group by calendar year within cycle year
        for cal_year, grp in sub.groupby(sub.index.year):
            starts.append(float(grp["Close"].iloc[0]))
            ends.append(float(grp["Close"].iloc[-1]))
        cycle_returns = [(e / s - 1.0) * 100.0 for s, e in zip(starts, ends)]
        daily_returns = sub["Close"].pct_change(fill_method=None).dropna()
        daily_vol_pct = float(daily_returns.std(ddof=0) * math.sqrt(252) * 100.0)
        # Max drawdown within each cycle year (local)
        max_dd_pct = 0.0
        for cal_year, grp in sub.groupby(sub.index.year):
            cum = grp["Close"] / grp["Close"].iloc[0]
            running_max = cum.cummax()
            dd = (cum / running_max - 1.0).min() * 100.0
            if dd < max_dd_pct:
                max_dd_pct = float(dd)
        by_year_stats[cy] = {
            "label": cycle_label_for_year(cy),
            "color": cycle_color_for_year(cy),
            "n_bars": int(len(sub)),
            "n_cycles": len(starts),
            "avg_return_pct": float(np.mean(cycle_returns)) if cycle_returns else None,
            "avg_vol_pct":    round(daily_vol_pct, 2),
            "max_dd_pct":     round(max_dd_pct, 2),
        }

    # Build sparse phase rectangles — one entry per (cycle_year, year) group
    # so the UI can render shaded zones without iterating every bar.
    phases: list[dict] = []
    for cal_year, grp in df.groupby(df.index.year):
        cy = int(grp["cycle_year"].iloc[0])
        if cy is None:
            continue
        phases.append({
            "date":     grp.index[0].strftime("%Y-%m-%d"),
            "end_date": grp.index[-1].strftime("%Y-%m-%d"),
            "cycle_year": cy,
            "color":      cycle_color_for_year(cy),
            "label":      cycle_label_for_year(cy),
            "year":       int(cal_year),
        })

    # Trim events to the visible price-history window
    first_date = df.index[0].strftime("%Y-%m-%d")
    last_date  = df.index[-1].strftime("%Y-%m-%d")
    visible_events = [
        {**e, "date": e["date"]}
        for e in PRESIDENTIAL_EVENTS
        if first_date <= e["date"] <= last_date
    ]

    # Current phase (today)
    current_phase = {
        "cycle_year": cycle_year_for_date(today.isoformat()),
        "label":      (cycle_label_for_year(cycle_year_for_date(today.isoformat()))
                        if cycle_year_for_date(today.isoformat()) else None),
    }

    asset = _lookup_asset(symbol) or {"ticker": symbol, "name": symbol,
                                       "asset_class": "custom"}

    return {
        "symbol":         symbol,
        "name":           asset.get("name"),
        "asset_class":    asset.get("asset_class"),
        "as_of":          last_date,
        "data_points":    int(len(df)),
        "start_date":     first_date,
        "end_date":       last_date,
        "current_phase":  current_phase,
        "phase_summary":  by_year_stats,
        "phases":         phases,            # sparse — for zone rectangles
        "events":         visible_events,    # for vertical lines
        "interpretation": _interpret_presidential(symbol, by_year_stats, current_phase),
        "source":         "yfinance price history + US Senate/House archives",
    }


def _interpret_presidential(
    symbol: str,
    by_year_stats: dict[int, dict],
    current_phase: dict,
) -> str:
    cy = current_phase.get("cycle_year")
    name = _lookup_asset(symbol)
    is_us_equity = name and name.get("asset_class") in ("equity_index",
                                                          "equity_etf")
    if is_us_equity and cy is not None:
        # Use available stats
        cur = by_year_stats.get(cy, {})
        avg_ret = cur.get("avg_return_pct")
        if avg_ret is None:
            return f"{symbol}: Year {cy} of the presidential cycle; insufficient history to quote an average return."
        sign = "+" if avg_ret >= 0 else ""
        return (f"{symbol}: Currently in Year {cy} ({cur.get('label')}). "
                f"Average return in {cur.get('label')} over the available "
                f"window: {sign}{avg_ret:.2f}% (across {cur.get('n_cycles')} cycles).")
    # Generic asset
    if cy is None:
        return f"{symbol}: not in a tracked presidential cycle (cycles tracked since 1928)."
    return (f"{symbol}: Currently in Year {cy} ({current_phase.get('label')}). "
            f"The shaded zones show the calendar position relative to the US presidential cycle — "
            f"use them to spot whether {symbol} is tracking its historical year-on-year pattern.")


# ---------------------------------------------------------------------------
# 3. DTW-based pattern finder
# ---------------------------------------------------------------------------

async def find_similar_periods(
    symbol: str,
    template_start: str,
    template_end: str,
    n: int = 10,
    period: str = "10y",
    distance_method: str = "dtw",
    max_candidates: int = 250,
) -> dict:
    """
    Find the top-N windows in `symbol`'s price history that best match a
    user-supplied template window `[template_start, template_end]`.

    Pipeline:
      1. Load price history for `symbol` over `period`.
      2. Extract the template (z-scored log returns or normalised closes).
      3. Slide a template-length window across history (stride 1) and
         compute Pearson distance on the same z-scored series.
      4. Take the top `max_candidates` candidates by correlation distance.
      5. Re-score those with full DTW (or kept correlation if specified).
      6. Return the top `n` matches plus context.

    Both inputs are compared on z-scored normalised closes (so two
    matches with different absolute price levels can still be ranked
    together), not raw prices or log returns. This is the standard
    choice for "looks like" pattern matching in academic DTW financial
    literature (Keogh, Pazzani; Sennerin; Csaba).
    """
    if distance_method not in ("dtw", "correlation"):
        raise ValueError(f"Unknown distance_method: {distance_method!r}")

    fetcher = get_fetcher()
    df = await fetcher.fetch_price_history(symbol, period=period)
    if df is None or df.empty:
        return {"error": f"No price data for {symbol} ({period})"}
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)

    # Make sure inputs parse
    ts = pd.Timestamp(template_start)
    te = pd.Timestamp(template_end)
    if te <= ts:
        return {"error": "template_end must be strictly after template_start"}

    # Extract template bars
    template_df = df[(df.index >= ts) & (df.index <= te)]
    if len(template_df) < 5:
        return {"error": f"Template window is too short: {len(template_df)} bars. Pick a wider date range."}
    template_close = template_df["Close"]

    # Align to business-day calendar for the same template length
    template_close = template_close.reindex(df.index).dropna()
    if len(template_close) < 5:
        return {"error": "Not enough template data after alignment."}
    L = len(template_close)
    template_z = _zscore(template_close).to_numpy()
    template_norm_returns = _zscore(np.log(template_close).diff().dropna()).to_numpy()

    # Slide a window of L bars across history, in strides of 1 day
    closes = df["Close"].to_numpy()
    n_bars = len(closes)
    if n_bars < 2 * L:
        return {"error": f"History too short ({n_bars} bars) for template length {L}."}

    # Step 1: cheap correlation pass on close-based z-scores
    candidates = []
    closes_series = pd.Series(closes)
    for k in range(0, n_bars - L):
        window = closes_series.iloc[k:k + L]
        wz = _zscore(window).to_numpy()
        d = correlation_distance(template_z, wz)
        candidates.append((d, k, k + L - 1))

    # Top max_candidates candidates (lowest distance)
    candidates.sort(key=lambda x: x[0])
    top_cand = candidates[:max_candidates]

    # Step 2: full DTW pass on top candidates, on z-scored normalised closes
    if distance_method == "dtw":
        rescored = []
        for _, k, k_end in top_cand:
            window = df.iloc[k:k_end + 1]["Close"]
            wz = _zscore(window).to_numpy()
            d = dtw_distance(template_z, wz)
            rescored.append((d, k, k_end))
        rescored.sort(key=lambda x: x[0])
        final = rescored[:n]
    else:
        final = [(d, k, k_end) for d, k, k_end in top_cand[:n]]

    # Build response payload
    matches = []
    for rank, (d, k, k_end) in enumerate(final, 1):
        start_idx = df.index[k]
        end_idx   = df.index[k_end]
        window_df = df.iloc[k:k_end + 1]
        start_px = float(window_df["Close"].iloc[0])
        end_px   = float(window_df["Close"].iloc[-1])
        ret_pct  = (end_px / start_px - 1.0) * 100.0
        # Forward N-day outcome (post-match; bounded by data length)
        fwd_lookahead = min(30, n_bars - k_end - 1)
        if fwd_lookahead >= 5:
            fwd_df = df.iloc[k_end:k_end + 1 + fwd_lookahead]
            fwd_ret = (float(fwd_df["Close"].iloc[-1]) / end_px - 1.0) * 100.0
        else:
            fwd_ret = None
        matches.append({
            "rank": rank,
            "distance":  round(float(d), 4),
            "start_date": start_idx.strftime("%Y-%m-%d"),
            "end_date":   end_idx.strftime("%Y-%m-%d"),
            "start_px":   round(start_px, 4),
            "end_px":     round(end_px, 4),
            "window_return_pct": round(ret_pct, 2),
            "forward_30d_return_pct": (round(fwd_ret, 2)
                                       if fwd_ret is not None else None),
        })

    return {
        "symbol":              symbol,
        "template": {
            "start":  ts.strftime("%Y-%m-%d"),
            "end":    te.strftime("%Y-%m-%d"),
            "n_bars": int(L),
            "start_px": round(float(template_close.iloc[0]), 4),
            "end_px":   round(float(template_close.iloc[-1]), 4),
            "window_return_pct": round(
                (float(template_close.iloc[-1]) / float(template_close.iloc[0]) - 1.0) * 100.0,
                2,
            ),
        },
        "period":             period,
        "search_window_bars": int(n_bars),
        "candidates_scanned": int(len(candidates)),
        "candidates_dtw":     int(len(top_cand)),
        "distance_method":    distance_method,
        "matches":            matches,
        "interpretation":     _interpret_pattern(matches, symbol),
    }


def _interpret_pattern(matches: list[dict], symbol: str) -> str:
    if not matches:
        return f"No similar periods found for {symbol}."
    forward = [m["forward_30d_return_pct"] for m in matches
               if m["forward_30d_return_pct"] is not None]
    if not forward:
        return (f"Top match for {symbol}: "
                f"{matches[0]['start_date']} – {matches[0]['end_date']} "
                f"(DTW distance {matches[0]['distance']:.3f}).")
    avg_fwd = sum(forward) / len(forward)
    sign = "+" if avg_fwd >= 0 else ""
    return (f"Top {len(matches)} matches have an average 30-day forward "
            f"return of {sign}{avg_fwd:.2f}% for {symbol}. "
            f"Best match: {matches[0]['start_date']} – {matches[0]['end_date']} "
            f"(distance {matches[0]['distance']:.3f}).")


# ---------------------------------------------------------------------------
# 4. Dominant cycles via FFT
# ---------------------------------------------------------------------------

def _gaussian_kernel_1d(sigma: float, truncate: float = 4.0) -> np.ndarray:
    """Return a 1D Gaussian kernel normalised to sum=1.

    Kernel width = 2 * ceil(sigma * truncate) + 1. With sigma=2 and
    truncate=4 we get a 17-tap kernel that contains >99.99% of the
    Gaussian mass. Used for smoothing the FFT periodogram — replacing
    the previous rectangular (boxcar) kernel which has poor side-lobe
    leakage (its first side-lobe is only −13 dB; Gaussian side-lobes
    vanish monotonically). Zero-leakage smoothing = better peak
    isolation + truer cycle-period identification.
    """
    radius = int(math.ceil(sigma * truncate))
    x = np.arange(-radius, radius + 1, dtype=float)
    kernel = np.exp(-(x ** 2) / (2.0 * sigma ** 2))
    kernel = kernel / kernel.sum()
    return kernel


async def dominant_cycles(
    symbol: str,
    period: str = "10y",
    max_cycles: int = 8,
    smoothing_sigma: float = 2.0,
) -> dict:
    """
    Apply FFT to the log price series and return the most prominent
    cycle periods (in trading days). Uses a simple periodogram method:

      1. log(price)
      2. subtract linear trend
      3. window with Hann
      4. FFT → magnitude squared → PSD
      5. smooth PSD with Gaussian (zero side-lobe leakage; was boxcar-5
         before Phase 10D polish — see `_gaussian_kernel_1d`)
      6. find peaks; convert freq → period = N/freq
      7. drop period < 5 days and > len/2 days
      8. rank by power; return top `max_cycles`

    Returns both a list of dominant cycles and an annotated spectrum
    (raw + smoothed) so the UI can plot PSD vs period.
    """
    fetcher = get_fetcher()
    df = await fetcher.fetch_price_history(symbol, period=period)
    if df is None or df.empty:
        return {"error": f"No price data for {symbol} ({period})"}
    if len(df) < 120:
        return {"error": f"Need ≥120 bars for FFT (got {len(df)})."}

    closes = df["Close"].astype(float).to_numpy()
    log_px = np.log(closes)
    # Detrend: subtract linear fit
    x = np.arange(len(log_px))
    coef = np.polyfit(x, log_px, 1)
    detrended = log_px - (coef[0] * x + coef[1])
    # Hann window
    window = np.hanning(len(detrended))
    windowed = detrended * window
    # FFT and PSD
    fft_vals = np.fft.rfft(windowed)
    psd = np.abs(fft_vals) ** 2
    # Skip DC (index 0) and Nyquist
    freqs = np.fft.rfftfreq(len(detrended), d=1.0)  # cycles per bar
    # Convert to period in days; freqs[i] != 0 → period = 1/freqs[i]
    with np.errstate(divide="ignore", invalid="ignore"):
        periods_arr = np.where(freqs > 0, 1.0 / freqs, np.inf)
    # Drop period < 5 days (noise) and > len/2 (Nyquist)
    valid_mask = (periods_arr >= 5) & (periods_arr <= len(detrended) / 2)
    valid_periods = periods_arr[valid_mask]
    valid_psd     = psd[valid_mask]

    if len(valid_periods) == 0:
        return {"error": "No valid cycles detected."}

    # Find peaks: simple local-max approach. Smooth PSD with Gaussian
    # kernel for zero side-lobe leakage. Replaces boxcar-5 from Phase 10A.
    sigma = max(0.5, float(smoothing_sigma))
    if len(valid_psd) >= 5:
        kernel = _gaussian_kernel_1d(sigma=sigma, truncate=4.0)
        # 'same' length keeps spectrum x-axis intact
        smooth = np.convolve(valid_psd, kernel, mode="same")
    else:
        smooth = valid_psd

    # Local maxima: idx where smooth[i] > smooth[i-1] and > smooth[i+1]
    peaks = []
    for i in range(1, len(smooth) - 1):
        if smooth[i] > smooth[i - 1] and smooth[i] >= smooth[i + 1]:
            peaks.append((float(smooth[i]), float(valid_periods[i])))
    peaks.sort(key=lambda x: -x[0])

    # Round-period binning: collapse near-duplicates within 3% of period
    pruned = []
    for power, p in peaks:
        if any(abs(p - q) / q < 0.03 for _, q in pruned):
            continue
        pruned.append((power, p))
        if len(pruned) >= max_cycles:
            break

    total_power = float(smooth.sum()) if smooth.sum() > 0 else 1.0
    cycles_payload = []
    for power, p in pruned:
        cycles_payload.append({
            "period_days":   round(p, 1),
            "period_label":  _period_label(p),
            "power":         round(float(power), 4),
            "share_pct":     round(100.0 * float(power) / total_power, 2),
        })

    # Spectrum for chart (down-sampled) — emit both raw and Gaussian-smoothed
    # so the UI can overlay them and visualise the leakage reduction.
    spectrum = []
    step = max(1, len(valid_periods) // 240)
    for i in range(0, len(valid_periods), step):
        spectrum.append({
            "period_days":  round(float(valid_periods[i]), 1),
            "power":        round(float(smooth[i]), 4),
            "power_raw":    round(float(valid_psd[i]), 4),
        })

    # Kernel width in taps (for the UI badge)
    kernel_radius = int(math.ceil(sigma * 4.0))
    kernel_width = 2 * kernel_radius + 1

    return {
        "symbol":      symbol,
        "period":      period,
        "as_of":       df.index[-1].strftime("%Y-%m-%d"),
        "data_points": int(len(df)),
        "method":      "FFT (Hann window, linear detrend, Gaussian σ={} / width={} smoothing)".format(
            round(sigma, 2), kernel_width
        ),
        "smoothing": {
            "kernel":      "gaussian",
            "sigma":       round(sigma, 3),
            "width_taps":  kernel_width,
            "note":        "Gaussian side-lobes vanish monotonically (zero spectral leakage); replaces boxcar-5 from Phase 10A.",
        },
        "cycles":      cycles_payload,
        "spectrum":    spectrum,
        "interpretation": (
            f"Top cycle detected for {symbol}: "
            f"{cycles_payload[0]['period_label']} "
            f"({cycles_payload[0]['share_pct']:.1f}% of cycle power). "
            f"Up to {max_cycles} cycles returned. "
            f"Compare periods against known cycle lengths (BTC halving ≈ 1461d, "
            f"Kitchin ≈ 1000d, Juglar ≈ 2300d, presidential ≈ 1461d, lunar ≈ 28d)."
        ) if cycles_payload else f"No dominant cycles detected for {symbol}.",
    }


def _period_label(days: float) -> str:
    """Human label for a cycle period in days."""
    if days < 30:
        return f"{days:.0f} d"
    if days < 365:
        return f"{days / 30:.1f} mo ({days:.0f} d)"
    if days < 365 * 5:
        years = days / 365.25
        return f"{years:.2f} yr ({days:.0f} d)"
    return f"{days / 365.25:.1f} yr ({days:.0f} d)"


# ---------------------------------------------------------------------------
# 5. Multi-asset macro overlay (refactor of btc_macro for any ticker)
# ---------------------------------------------------------------------------

async def compute_macro_context_for_symbol(symbol: str, period: str = "5y") -> dict:
    """
    Symbol-driven version of the BTC macro overlay from Phase 8. Reuses
    the inner helpers from `metrics.btc_macro` (which are pure math on
    already-fetched series) — we just swap which series drives the
    "BTC price" slot.

    Returns the same shape as /api/btc/macro-context, but with `symbol`
    set to whatever was passed in. Verdict + regime are math-only so
    they apply equally to SPY, BTC-USD, GC=F, etc.
    """
    from metrics.btc_macro import (
        summarise_macro,
        compute_macro_correlations,
        build_macro_timeseries,
    )
    from data.fetcher import get_fetcher as _gf

    fetcher = _gf()
    # Price history (any yfinance ticker)
    try:
        df = await fetcher.fetch_price_history(symbol, period=period)
    except Exception as e:
        logger.error(f"compute_macro_context_for_symbol({symbol}): price fetch failed: {e}")
        return {"error": f"{symbol} price fetch failed: {e}"}
    if df is None or df.empty:
        return {"error": f"No price data for {symbol} ({period})"}

    # Strip TZ if present
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)
    asset_close = df["Close"].astype(float)

    # Macro series — all from FRED (CPI, FEDFUNDS, DTWEXBGS).
    # `fetch_fred_data` returns a 1-column DataFrame; we must squeeze it
    # to a Series so downstream `.resample().last().pct_change().corr()`
    # produce scalars, not DataFrames (which would silently inflate
    # correlation into a 2×2 matrix and then numpy concat fails).
    async def _safe_macro(name: str):
        try:
            s = await fetcher.fetch_fred_data(name)
            if s is None or s.empty:
                return None
            if isinstance(s, pd.DataFrame):
                s = s.iloc[:, 0]
            if s.index.tz is not None:
                s = s.copy()
                s.index = s.index.tz_localize(None)
            return s
        except Exception as e:
            logger.warning(f"fetch macro {name} failed: {e}")
            return None

    cpi, fed, dxy = await asyncio.gather(
        _safe_macro("CPI"),
        _safe_macro("FEDFUNDS"),
        _safe_macro("DXY_FRED"),
    )

    if all(s is None or s.empty for s in (cpi, fed, dxy)):
        return {
            "symbol": symbol,
            "as_of": asset_close.index[-1].strftime("%Y-%m-%d"),
            "data_points": int(len(asset_close)),
            f"{_safe_macro_label(symbol)}_price_latest_usd":
                round(float(asset_close.iloc[-1]), 4),
            "macros": {},
            "regime": {},
            "correlations": {},
            "timeseries": {"price": []},
            "warning": "No macro data available — only price series returned",
        }

    # Downsample price to monthly for correlation/timeseries.
    # Macro series don't need explicit alignment — `_align_monthly` inside
    # `compute_macro_correlations` already does intersection on month-end
    # bins. We just need to ensure series have matching shape (dropna)
    # and skip correlation calls that would produce 0 valid returns.
    monthly_close = asset_close.resample("ME").last().dropna()

    def _monthlyize(s):
        if s is None or s.empty:
            return pd.Series(dtype=float)
        if s.index.tz is not None:
            s = s.copy()
            s.index = s.index.tz_localize(None)
        return s.resample("ME").last().dropna()

    cpi_m = _monthlyize(cpi)
    fed_m = _monthlyize(fed)
    dxy_m = _monthlyize(dxy)

    summary = summarise_macro(cpi_m, fed_m, dxy_m)

    correlations = compute_macro_correlations(
        monthly_close,
        cpi_m,
        fed_m,
        dxy_m,
    )

    timeseries = build_macro_timeseries(
        asset_close, cpi, fed, dxy
    )
    # Replace 'btc_price' key with 'price' (or symbol-derived)
    if "btc_price" in timeseries:
        timeseries["price"] = timeseries.pop("btc_price")
    # Timeseries helper still labels as 'btc_price' in the series itself;
    # leave as-is to avoid touching the shared helper.

    return {
        "symbol": symbol,
        "as_of": asset_close.index[-1].strftime("%Y-%m-%d"),
        "data_points": int(len(asset_close)),
        "price_latest":     round(float(asset_close.iloc[-1]), 4),
        "macros":    summary["macros"],
        "regime":    summary["regime"],
        "correlations": correlations,
        "timeseries": timeseries,
    }


def _safe_macro_label(symbol: str) -> str:
    """Return a JSON-safe column prefix from a symbol."""
    return symbol.replace("=", "").replace("-", "_").replace("^", "").lower()


# ---------------------------------------------------------------------------
# 6. Real close prices, downsampled, for ribbon plot (Phase 10D)
# ---------------------------------------------------------------------------

async def closes_downsampled(symbol: str, period: str = "10y", freq: str = "W") -> dict:
    """
    Return the symbol's actual close prices downsampled to a chosen
    frequency (W=weekly, M=monthly, Q=quarterly). This is the *real*
    price history backing the cycle ribbon — Phase 10A used a synthetic
    avg-return compounded ribbon as a placeholder; with the closes
    endpoint the CyclesPhaseSection can render true close prices on
    top of (or instead of) the synthetic ribbon.

    Returns:
      * dates: list of YYYY-MM-DD strings (downsampled timestamps)
      * closes: list of float closes aligned to dates (NaN -> null on
        transport)
      * start/end/data_points/period
    """
    from data.fetcher import get_fetcher as _gf
    fetcher = _gf()
    df = await fetcher.fetch_price_history(symbol, period=period)
    if df is None or df.empty:
        return {"error": f"No price data for {symbol} ({period})"}

    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)

    closes = df["Close"].astype(float)
    # Map friendly freq names to pandas offset aliases
    freq_map = {"D": "D", "W": "W", "M": "ME", "ME": "ME", "Q": "QE", "QE": "QE"}
    pd_freq = freq_map.get(freq.upper(), "W")

    # Resample with last-bar-of-period close; drop weeks with no data
    series = closes.resample(pd_freq).last().dropna()
    dates = [d.strftime("%Y-%m-%d") for d in series.index]
    vals  = [None if (isinstance(v, float) and np.isnan(v)) else round(float(v), 6) for v in series.values]

    return {
        "symbol":       symbol,
        "period":       period,
        "freq":         pd_freq,
        "data_points":  int(len(vals)),
        "start_date":   dates[0] if dates else None,
        "end_date":     dates[-1] if dates else None,
        "dates":        dates,
        "closes":       vals,
    }


# ---------------------------------------------------------------------------
# 7. Cross-asset correlation matrix (Phase 10D polish)
# ---------------------------------------------------------------------------

async def compute_cross_correlations(
    symbols: list[str],
    period: str = "2y",
    method: str = "log_returns",
) -> dict:
    """
    Build an N x N pairwise correlation matrix over a user-supplied
    asset list. Default return type = daily log returns. This complements
    the existing `/api/analyze/correlation` (price-level Pearson) with
    a return-series view, which is what most asset-allocation literature
    actually uses for diversification/co-movement analysis (Markowitz
    expects covariance of returns, not prices).

    Steps:
      1. Normalise every ticker through `asset_universe.normalize`.
      2. Fetch each symbol's price history concurrently.
      3. Convert to log returns, inner-join on common dates.
      4. Compute Pearson correlation matrix (N×N).
      5. Return both the matrix and the 3 strongest + 3 weakest pairs.

    The default `period=2y` keeps the matrix relevant to current regime
    and avoids overweighting very old crisis-era co-movement patterns.
    """
    if not symbols or len(symbols) < 2:
        return {"error": "Need at least 2 symbols for cross-correlation."}
    if method not in ("log_returns", "returns", "prices"):
        return {"error": f"Unknown method: {method!r}. Use log_returns, returns, or prices."}

    # Normalise tickers through asset_universe (so 'BTC' → 'BTC-USD' etc.)
    normalised: list[str] = []
    seen: set = set()
    for s in symbols:
        n = _normalize_ticker(s)
        if n not in seen:
            normalised.append(n)
            seen.add(n)
    symbols = normalised
    if len(symbols) < 2:
        return {"error": "After normalisation only one unique symbol remained; need ≥2 for correlation."}

    fetcher = get_fetcher()

    # Fetch concurrently — avoid sequential waterfall for 5-8 assets
    async def _one(sym: str):
        try:
            df = await fetcher.fetch_price_history(sym, period=period)
            if df is None or df.empty:
                return sym, None, "No price data"
            if df.index.tz is not None:
                df.index = df.index.tz_localize(None)
            # Drop duplicate dates just in case
            df = df[~df.index.duplicated(keep="last")]
            return sym, df["Close"].astype(float), None
        except Exception as e:
            return sym, None, str(e)

    fetched = await asyncio.gather(*[_one(s) for s in symbols])
    price_data: dict[str, pd.Series] = {}
    errors: list[dict] = []
    for sym, series, err in fetched:
        if series is not None:
            price_data[sym] = series
        else:
            errors.append({"symbol": sym, "error": err or "Unknown error"})

    if len(price_data) < 2:
        return {
            "error":       f"Only {len(price_data)}/{len(symbols)} symbols had data — need ≥2.",
            "errors":      errors,
            "symbols":     symbols,
            "period":      period,
            "method":      method,
            "matrix":      [],
            "data_points": 0,
        }

    # Inner-join into a single DataFrame of (date x symbol) closes
    aligned = pd.concat(
        [s.rename(c) for c, s in price_data.items()],
        axis=1,
        join="inner",
    ).sort_index()

    # Convert to returns as required
    if method == "log_returns":
        returns_df = np.log(aligned).diff().iloc[1:]
    elif method == "returns":
        returns_df = aligned.pct_change(fill_method=None).iloc[1:]
    else:
        # Use raw prices — Pearson on levels (legacy mode kept for parity)
        returns_df = aligned

    returns_df = returns_df.dropna()
    if len(returns_df) < 30:
        return {
            "error":       f"Only {len(returns_df)} overlapping bars after alignment — need ≥30.",
            "errors":      errors,
            "symbols":     list(price_data.keys()),
            "period":      period,
            "method":      method,
            "matrix":      [],
            "data_points": int(len(returns_df)),
        }

    corr = returns_df.corr()

    # Order matrix by the original (post-normalisation) symbol order
    ordered_symbols = [s for s in symbols if s in price_data]
    corr = corr.loc[ordered_symbols, ordered_symbols]

    # Build matrix payload — 2D list aligned to ordered_symbols
    matrix = []
    for i, row_sym in enumerate(ordered_symbols):
        row = []
        for j, col_sym in enumerate(ordered_symbols):
            v = float(corr.iloc[i, j])
            if math.isnan(v):
                v = None
            row.append({
                "row":       row_sym,
                "col":       col_sym,
                "value":     None if v is None else round(v, 4),
                "category":  _corr_category(v) if v is not None else "unknown",
                "strength":  _corr_strength(v) if v is not None else "unknown",
            })
        matrix.append(row)

    # Off-diagonal pairs ranked
    pairs = []
    for i in range(len(ordered_symbols)):
        for j in range(i + 1, len(ordered_symbols)):
            v = corr.iloc[i, j]
            if pd.isna(v):
                continue
            pairs.append({
                "asset_a":       ordered_symbols[i],
                "asset_b":       ordered_symbols[j],
                "correlation":   round(float(v), 4),
                "category":      _corr_category(v),
                "strength":      _corr_strength(v),
            })
    pairs.sort(key=lambda p: p["correlation"], reverse=True)
    strongest = pairs[:3] if len(pairs) >= 3 else pairs[:]
    weakest   = (pairs[-3:][::-1]) if len(pairs) >= 3 else []

    # Diagonal correlations = 1, so off-diagonal-only average is more useful
    triu_indices = np.triu_indices_from(corr, k=1)
    if triu_indices[0].size > 0:
        vals = corr.values[triu_indices]
        vals = vals[~np.isnan(vals)]
        avg_off = float(vals.mean()) if vals.size else None
    else:
        avg_off = None

    return {
        "symbols":          ordered_symbols,
        "period":           period,
        "method":           method,
        "data_points":      int(len(returns_df)),
        "start_date":       returns_df.index[0].strftime("%Y-%m-%d"),
        "end_date":         returns_df.index[-1].strftime("%Y-%m-%d"),
        "matrix":           matrix,
        "avg_correlation":  None if avg_off is None else round(avg_off, 4),
        "strongest_pairs":  strongest,
        "weakest_pairs":    weakest,
        "errors":           errors,
        "interpretation":   _interpret_cross_corr(
            ordered_symbols, strongest, weakest, avg_off, period, method
        ),
    }


def _corr_category(v) -> str:
    """Bucket label for a Pearson correlation coefficient."""
    if v is None:
        return "unknown"
    a = abs(v)
    if a >= 0.8: return "very_strong"
    if a >= 0.6: return "strong"
    if a >= 0.4: return "moderate"
    if a >= 0.2: return "weak"
    if a >= 0.05: return "very_weak"
    return "near_zero"


def _corr_strength(v) -> str:
    """Directional description."""
    if v is None:
        return "unknown"
    if v >= 0.8:  return "very strong positive"
    if v >= 0.6:  return "strong positive"
    if v >= 0.4:  return "moderate positive"
    if v >= 0.2:  return "weak positive"
    if v >= 0.05: return "negligible positive"
    if v > -0.05: return "near zero"
    if v > -0.2:  return "negligible negative"
    if v > -0.4:  return "weak negative"
    if v > -0.6:  return "moderate negative"
    if v > -0.8:  return "strong negative"
    return "very strong negative"


def _interpret_cross_corr(symbols, strongest, weakest, avg_off, period, method) -> str:
    if not strongest:
        return f"Cross-asset correlation over {period} ({method}): insufficient overlapping data."
    head = (
        f"Cross-asset correlation over the last {period} on {method}. "
        f"Average off-diagonal correlation: "
        f"{'+' if avg_off and avg_off >= 0 else ''}{avg_off:.2f}. " if avg_off is not None else ""
    )
    parts = []
    if strongest and strongest[0]["correlation"] >= 0.7:
        top = strongest[0]
        parts.append(
            f"Tightest coupling: {top['asset_a']} × {top['asset_b']} "
            f"(ρ={top['correlation']:+.2f}, {top['strength']})."
        )
    if weakest and weakest[0]["correlation"] <= 0.3:
        bot = weakest[0]
        parts.append(
            f"Best diversifier pair: {bot['asset_a']} × {bot['asset_b']} "
            f"(ρ={bot['correlation']:+.2f}, {bot['strength']})."
        )
    body = " ".join(parts) if parts else "All pairs show broadly similar co-movement in this window."
    return f"{head}{body}"
