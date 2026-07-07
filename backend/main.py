"""
Crypto Risk Dashboard — FastAPI Backend
"""
import asyncio
import math
import json
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def sanitize_for_json(obj):
    """
    Recursively replace NaN/inf with None in dicts/lists for JSON compatibility.
    """
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [sanitize_for_json(v) for v in obj]
    elif isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    elif isinstance(obj, (int, str, bool)) or obj is None:
        return obj
    elif hasattr(obj, 'item'):  # numpy types
        try:
            value = obj.item()
            if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
                return None
            return value
        except (ValueError, AttributeError):
            return obj
    return obj


class SafeJSONResponse(JSONResponse):
    """JSONResponse that sanitizes NaN/inf values before serialization."""
    def render(self, content) -> bytes:
        sanitized = sanitize_for_json(content)
        return json.dumps(
            sanitized,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        ).encode("utf-8")

from data import (
    init_database,
    get_fetcher,
    DEFAULT_ASSETS,
    get_price_data,
    save_price_data,
    get_cached_metric,
    save_metric,
    register_asset,
    get_assets,
    save_macro_data,
    get_macro_data,
    FRED_INDICATORS,
)
from data.onchain import get_onchain_fetcher
from data.dominance import get_dominance_fetcher
from data.asset_universe import (
    list_assets as universe_list_assets,
    normalize as universe_normalize,
    lookup as universe_lookup,
    ASSET_CLASS_LABEL,
)
from metrics.cycle_analysis import (
    compute_presidential_phases,
    find_similar_periods,
    dominant_cycles,
    compute_macro_context_for_symbol,
    closes_downsampled,
    compute_cross_correlations,
)
from metrics.stock_valuation import (
    compute_buffett_indicator,
    compute_tobins_q,
    compute_shiller_cape,
    compute_trailing_pe,
    compute_equity_yield,
)
from metrics import (
    calculate_volatility,
    calculate_sharpe_ratio,
    calculate_sortino_ratio,
    calculate_max_drawdown,
    calculate_calmar_ratio,
    calculate_var,
    calculate_cvar,
    calculate_var_bands,
    get_volatility_interpretation,
    get_sharpe_interpretation,
    get_drawdown_interpretation,
    get_var_interpretation,
    calculate_correlation_matrix,
    calculate_rolling_correlation,
    interpret_correlation,
    get_correlation_insights,
    simulate_dca,
    interpret_dca_result,
    backtest_portfolio,
    interpret_backtest_result,
    compute_full_btc_cycle_snapshot,
    backtest_all_cycles,
    compute_macro_context,
)
from portfolio import (
    optimize_max_sharpe,
    optimize_min_volatility,
    optimize_target_return,
    optimize_target_risk,
    efficient_frontier,
    calculate_risk_contributions,
    get_diversification_score,
    infer_trading_days,
    prepare_returns_matrix,
    calculate_portfolio_stats,
    calculate_risk_parity,
    RISK_PARITY_METHODS,
)


# Pydantic models for API responses
class Asset(BaseModel):
    symbol: str
    name: str
    asset_type: str
    is_active: bool


class PriceResponse(BaseModel):
    symbol: str
    period: str
    data_points: int
    start_date: str
    end_date: str
    latest_price: float


class VolatilityResponse(BaseModel):
    symbol: str
    volatility: float
    volatility_pct: float
    category: str
    risk_level: str
    description: str


class SharpeResponse(BaseModel):
    symbol: str
    sharpe_ratio: float
    category: str
    rating: str
    description: str


class DrawdownResponse(BaseModel):
    symbol: str
    max_drawdown: float
    max_drawdown_pct: float
    peak_date: Optional[str]
    trough_date: Optional[str]
    recovery_date: Optional[str]
    in_drawdown: bool
    current_drawdown_pct: float
    category: str
    risk_level: str


class VaRResponse(BaseModel):
    symbol: str
    var_95: float
    var_95_pct: float
    cvar_95: float
    cvar_95_pct: float
    var_99: float
    var_99_pct: float
    interpretation: str


class MetricSummary(BaseModel):
    symbol: str
    volatility: VolatilityResponse
    sharpe: SharpeResponse
    drawdown: DrawdownResponse
    var: VaRResponse


# Pydantic models for portfolio optimization
class OptimizeRequest(BaseModel):
    symbols: list[str]
    period: str = "1y"
    mode: str = "max_sharpe"  # max_sharpe | min_volatility | target_return | target_risk
    target_return: Optional[float] = None
    target_risk: Optional[float] = None
    risk_free_rate: float = 0.02


class EfficientFrontierRequest(BaseModel):
    symbols: list[str]
    period: str = "1y"
    n_points: int = 50
    risk_free_rate: float = 0.02


class RiskParityRequest(BaseModel):
    symbols: list[str]
    period: str = "1y"
    method: str = "erc_full"  # inverse_vol | erc_diag | erc_full


class PortfolioStatsRequest(BaseModel):
    weights: dict[str, float]
    period: str = "1y"
    risk_free_rate: float = 0.02


# Pydantic model for DCA simulation
class DCARequest(BaseModel):
    symbol: str
    amount_per_period: float
    frequency: str  # 'daily' | 'weekly' | 'biweekly' | 'monthly' | 'quarterly'
    period: str = "2y"
    start_date: Optional[str] = None
    end_date: Optional[str] = None


# Pydantic model for portfolio backtest
class BacktestRequest(BaseModel):
    symbols: list[str]
    weights: dict[str, float]
    period: str = "2y"
    rebalance_frequency: str = "monthly"  # 'none' | 'monthly' | 'quarterly'
    initial_capital: float = 10000.0
    transaction_cost_pct: float = 0.0
    benchmark: Optional[str] = None  # ticker symbol; None disables benchmark
    risk_free_rate: float = 0.02


# Pydantic models for macro indicators
INDICATOR_META = {
    "CPI":          {"name": "Consumer Price Index",         "unit": "index",   "category": "Inflation"},
    "FEDFUNDS":     {"name": "Federal Funds Rate",           "unit": "percent", "category": "Rates"},
    "GDP":          {"name": "Real Gross Domestic Product",  "unit": "billions $", "category": "Growth"},
    "DXY_FRED":     {"name": "Trade-Weighted USD Index",     "unit": "index",   "category": "FX"},
    "10Y_YIELD":    {"name": "10-Year Treasury Yield",       "unit": "percent", "category": "Rates"},
    "2Y_YIELD":     {"name": "2-Year Treasury Yield",        "unit": "percent", "category": "Rates"},
    "UNEMPLOYMENT": {"name": "Unemployment Rate",            "unit": "percent", "category": "Labour"},
}


def _format_indicator_value(value: float, unit: str) -> str:
    """Format a value with its unit for display."""
    if value is None:
        return "N/A"
    if unit == "percent":
        return f"{value:.2f}%"
    if unit == "billions $":
        if abs(value) >= 1000:
            return f"${value / 1000:.2f}T"
        return f"${value:,.1f}B"
    if unit == "index":
        return f"{value:,.2f}"
    return f"{value:.2f}"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize on startup."""
    print("🚀 Starting Crypto Risk Dashboard API...")
    await init_database()
    
    # Register default assets
    asset_map = {
        "BTC-USD": ("Bitcoin", "crypto"),
        "ETH-USD": ("Ethereum", "crypto"),
        "SPY": ("S&P 500 ETF", "etf"),
        "QQQ": ("Nasdaq ETF", "etf"),
        "DXY": ("US Dollar Index", "forex"),
        "GLD": ("Gold ETF", "commodity"),
        "TLT": ("20+ Year Treasury Bond", "bond"),
        "EURUSD=X": ("Euro/USD", "forex"),
    }
    for symbol, (name, atype) in asset_map.items():
        await register_asset(symbol, name, atype)
    
    print(f"📊 Registered {len(asset_map)} default assets")
    yield
    print("👋 Shutting down...")


app = FastAPI(
    title="Crypto Risk Dashboard API",
    description="Quantitative market analysis with risk metrics",
    version="1.0.0",
    lifespan=lifespan,
    default_response_class=SafeJSONResponse,
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Health check."""
    return {
        "status": "ok",
        "message": "Crypto Risk Dashboard API",
        "docs": "/docs",
    }


@app.get("/api/assets", response_model=list[Asset])
async def list_assets():
    """List all available assets."""
    assets = await get_assets()
    return assets


@app.get("/api/prices/{symbol}")
async def get_prices(
    symbol: str,
    period: str = Query("2y", description="Data period: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, max"),
    save: bool = Query(False, description="Save to database"),
):
    """
    Get price history summary for a symbol.
    """
    fetcher = get_fetcher()

    try:
        df = await fetcher.fetch_price_history(symbol, period=period)
        
        if df.empty:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        if save:
            await save_price_data(symbol, df)
        
        return {
            "symbol": symbol,
            "period": period,
            "data_points": len(df),
            "start_date": df.index[0].strftime("%Y-%m-%d"),
            "end_date": df.index[-1].strftime("%Y-%m-%d"),
            "latest_price": float(df["Close"].iloc[-1]),
            "latest_date": df.index[-1].strftime("%Y-%m-%d %H:%M"),
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/prices/{symbol}/history")
async def get_price_history(
    symbol: str,
    period: str = Query("2y", description="Data period: 1mo, 3mo, 6mo, 1y, 2y, 5y, max"),
):
    """
    Get full price history (OHLCV) for charting.
    """
    fetcher = get_fetcher()
    
    try:
        df = await fetcher.fetch_price_history(symbol, period=period)
        
        if df.empty:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        # Convert DataFrame to JSON-friendly format
        history = []
        for date, row in df.iterrows():
            history.append({
                "date": date.strftime("%Y-%m-%d"),
                "open": float(row.get("Open", 0)) if row.get("Open") is not None else None,
                "high": float(row.get("High", 0)) if row.get("High") is not None else None,
                "low": float(row.get("Low", 0)) if row.get("Low") is not None else None,
                "close": float(row.get("Close", 0)) if row.get("Close") is not None else None,
                "volume": float(row.get("Volume", 0)) if row.get("Volume") is not None else None,
            })
        
        return {
            "symbol": symbol,
            "period": period,
            "data_points": len(history),
            "history": history,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/metrics/{symbol}/summary")
async def get_metric_summary(symbol: str, period: str = "2y"):
    """
    Get complete metric summary for a symbol.
    """
    fetcher = get_fetcher()
    
    try:
        df = await fetcher.fetch_price_history(symbol, period=period)
        
        if df.empty or len(df) < 30:
            raise HTTPException(status_code=404, detail="Not enough data (need at least 30 days)")
        
        close_prices = df["Close"]
        
        # Calculate all metrics
        vol = calculate_volatility(close_prices)
        vol_interp = get_volatility_interpretation(vol)
        
        sharpe = calculate_sharpe_ratio(close_prices)
        sharpe_interp = get_sharpe_interpretation(sharpe)
        
        dd_info = calculate_max_drawdown(close_prices)
        dd_interp = get_drawdown_interpretation(dd_info["max_drawdown"])

        # VaR at 95% and 99% (one call per confidence; calculate_var_bands now
        # returns a long-form DataFrame for charting, not a multi-level summary)
        var_95 = calculate_var(close_prices, confidence=0.95)
        var_99 = calculate_var(close_prices, confidence=0.99)

        # Determine trading days (crypto = 365, stocks = 252)
        trading_days = 365 if "BTC" in symbol or "ETH" in symbol else 252

        return {
            "symbol": symbol,
            "period": period,
            "data_points": int(len(df)),
            "volatility": {
                "value": float(vol),
                "pct": float(vol * 100),
                **vol_interp,
            },
            "sharpe_ratio": {
                "value": float(sharpe),
                **sharpe_interp,
            },
            "sortino_ratio": {
                "value": float(calculate_sortino_ratio(close_prices)),
            },
            "calmar_ratio": {
                "value": float(calculate_calmar_ratio(close_prices, trading_days)),
            },
            "max_drawdown": {
                "max_drawdown": float(dd_info["max_drawdown"]),
                "max_drawdown_pct": float(dd_info["max_drawdown_pct"]),
                "peak_date": dd_info["peak_date"],
                "trough_date": dd_info["trough_date"],
                "recovery_date": dd_info["recovery_date"],
                "drawdown_duration_days": int(dd_info["drawdown_duration_days"]) if dd_info["drawdown_duration_days"] is not None else None,
                "current_drawdown": float(dd_info["current_drawdown"]),
                "current_drawdown_pct": float(dd_info["current_drawdown_pct"]),
                "in_drawdown": bool(dd_info["in_drawdown"]),
                **dd_interp,
            },
            "var": {
                "var_95": float(var_95["var"]),
                "var_95_pct": float(var_95["var_pct"]),
                "cvar_95": float(calculate_cvar(close_prices, 0.95)["cvar"]),
                "var_99": float(var_99["var"]),
                "var_99_pct": float(var_99["var_pct"]),
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/metrics/{symbol}/volatility")
async def get_volatility(symbol: str, period: str = "2y"):
    """Get volatility metric."""
    # Check cache
    cached = await get_cached_metric(symbol, "volatility", 0)
    if cached:
        vol = cached
    else:
        fetcher = get_fetcher()
        try:
            df = await fetcher.fetch_price_history(symbol, period=period)
        except (ValueError, KeyError) as e:
            # Unknown / unsupported symbol — return a clean 404 instead of 500
            raise HTTPException(
                status_code=404,
                detail=f"No data available for symbol '{symbol}': {e}",
            )
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Data fetch failed: {e}")

        if df is None or df.empty:
            raise HTTPException(status_code=404, detail="No data found")

        vol = calculate_volatility(df["Close"])
        await save_metric(symbol, "volatility", 0, vol)

    interp = get_volatility_interpretation(vol)

    return {
        "symbol": symbol,
        "volatility": float(vol),
        "volatility_pct": float(vol * 100),
        **interp,
    }


@app.get("/api/metrics/{symbol}/sharpe")
async def get_sharpe(symbol: str, period: str = "2y"):
    """Get Sharpe ratio."""
    fetcher = get_fetcher()
    df = await fetcher.fetch_price_history(symbol, period=period)
    
    if df.empty:
        raise HTTPException(status_code=404, detail="No data found")
    
    sharpe = calculate_sharpe_ratio(df["Close"])
    interp = get_sharpe_interpretation(sharpe)
    
    return {
        "symbol": symbol,
        "sharpe_ratio": float(sharpe),
        **interp,
    }


@app.get("/api/metrics/{symbol}/drawdown")
async def get_drawdown(symbol: str, period: str = "2y"):
    """Get maximum drawdown."""
    fetcher = get_fetcher()
    df = await fetcher.fetch_price_history(symbol, period=period)
    
    if df.empty:
        raise HTTPException(status_code=404, detail="No data found")
    
    dd_info = calculate_max_drawdown(df["Close"])
    interp = get_drawdown_interpretation(dd_info["max_drawdown"])
    
    return {
        "symbol": symbol,
        "max_drawdown": float(dd_info["max_drawdown"]),
        "max_drawdown_pct": float(dd_info["max_drawdown_pct"]),
        "peak_date": dd_info["peak_date"],
        "trough_date": dd_info["trough_date"],
        "recovery_date": dd_info["recovery_date"],
        "drawdown_duration_days": int(dd_info["drawdown_duration_days"]) if dd_info["drawdown_duration_days"] is not None else None,
        "current_drawdown": float(dd_info["current_drawdown"]),
        "current_drawdown_pct": float(dd_info["current_drawdown_pct"]),
        "in_drawdown": bool(dd_info["in_drawdown"]),
        **interp,
    }


@app.get("/api/metrics/{symbol}/var")
async def get_var(symbol: str, period: str = "2y"):
    """Get Value at Risk metrics."""
    fetcher = get_fetcher()
    df = await fetcher.fetch_price_history(symbol, period=period)
    
    if len(df) < 30:
        raise HTTPException(status_code=404, detail="Need at least 30 data points")
    
    var_95 = calculate_var(df["Close"], confidence=0.95)
    var_99 = calculate_var(df["Close"], confidence=0.99)
    cvar = calculate_cvar(df["Close"], 0.95)

    return {
        "symbol": symbol,
        "var_95": float(var_95["var"]),
        "var_95_pct": float(var_95["var_pct"]),
        "cvar_95": float(cvar["cvar"]),
        "cvar_95_pct": float(cvar["cvar_pct"]),
        "var_99": float(var_99["var"]),
        "var_99_pct": float(var_99["var_pct"]),
        "interpretation": cvar["interpretation"],
    }


@app.get("/api/analyze/compare")
async def compare_assets(
    symbols: str = Query(..., description="Comma-separated symbols (e.g., BTC-USD,ETH-USD,SPY)"),
    period: str = "2y",
):
    """Compare metrics across multiple assets."""
    symbol_list = [s.strip() for s in symbols.split(",")]
    fetcher = get_fetcher()
    
    results = []
    
    for symbol in symbol_list:
        try:
            df = await fetcher.fetch_price_history(symbol, period=period)
            
            if df.empty or len(df) < 30:
                results.append({"symbol": symbol, "error": "Not enough data"})
                continue
            
            close = df["Close"]
            
            vol = calculate_volatility(close)
            sharpe = calculate_sharpe_ratio(close)
            dd_info = calculate_max_drawdown(close)
            var_95 = calculate_var(close, confidence=0.95)

            results.append({
                "symbol": symbol,
                "latest_price": float(close.iloc[-1]),
                "volatility": float(vol),
                "volatility_pct": float(vol * 100),
                "sharpe_ratio": float(sharpe),
                "max_drawdown": float(dd_info["max_drawdown"]),
                "max_drawdown_pct": float(dd_info["max_drawdown_pct"]),
                "var_95": float(var_95["var"]),
                "in_drawdown": bool(dd_info["in_drawdown"]),
            })
        except Exception as e:
            results.append({"symbol": symbol, "error": str(e)})
    
    return {"period": period, "assets": results}


@app.get("/api/analyze/correlation")
async def correlation_matrix(
    symbols: str = Query(..., description="Comma-separated symbols (e.g., BTC-USD,ETH-USD,SPY)"),
    period: str = "1y",
):
    """
    Calculate correlation matrix between multiple assets.
    
    Returns:
    - symbols: list of asset symbols
    - matrix: 2D list of correlation values (-1 to 1)
    - insights: diversification analysis (high/low correlation pairs, average)
    """
    symbol_list = [s.strip() for s in symbols.split(",")]
    fetcher = get_fetcher()
    
    # Fetch price data for all symbols
    price_data = {}
    errors = []
    
    for symbol in symbol_list:
        try:
            df = await fetcher.fetch_price_history(symbol, period=period)
            if df.empty or len(df) < 30:
                errors.append({"symbol": symbol, "error": "Not enough data"})
                continue
            price_data[symbol] = df["Close"]
        except Exception as e:
            logger.error(f"Correlation fetch failed for {symbol}: {type(e).__name__}: {e}")
            errors.append({"symbol": symbol, "error": str(e)})
    
    if len(price_data) < 2:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least 2 valid assets for correlation. Got: {list(price_data.keys())}"
        )
    
    try:
        # Normalize dates for proper alignment
        # yfinance returns:
        #   - Crypto with UTC timestamps at midnight
        #   - Stocks with US/Eastern timestamps at market close
        # We need to strip timezone info and time component for alignment
        normalized_data = {}
        for sym, prices in price_data.items():
            normalized = prices.copy()
            idx = normalized.index
            
            # Step 1: Strip timezone if present
            if hasattr(idx, 'tz') and idx.tz is not None:
                idx = idx.tz_localize(None)
            
            # Step 2: Convert to date-only (strip time)
            # Use .date for safest conversion regardless of tz
            normalized.index = pd.to_datetime([d.date() for d in idx])
            
            # Step 3: Remove duplicate dates (keep last)
            normalized = normalized[~normalized.index.duplicated(keep='last')]
            normalized_data[sym] = normalized
            
            logger.info(f"{sym}: {len(normalized)} normalized data points, range {normalized.index[0]} to {normalized.index[-1]}")
        
        # Align all series on common dates (inner join)
        aligned = pd.DataFrame(normalized_data)
        aligned = aligned.dropna()
        
        logger.info(f"After alignment: {len(aligned)} common data points across {len(normalized_data)} assets")
        
        if len(aligned) < 30:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough overlapping data points: {len(aligned)}. Try a longer period or different assets."
            )
        
        # Calculate correlation matrix
        # Use 'aligned' (already timezone-normalized + dropna'd) instead of raw 'price_data'.
        # Without this, mixed-tz Series (BTC/ETH=UTC, SPY=America/New_York) make
        # pct_change().corr() return all-NaN, breaking the response shape.
        corr = calculate_correlation_matrix(aligned)
        
        # Get insights
        insights = get_correlation_insights(corr)
        
        # Build matrix response (2D list, with row/column labels)
        matrix = []
        for i, row_sym in enumerate(corr.columns):
            row = []
            for j, col_sym in enumerate(corr.columns):
                value = corr.iloc[i, j]
                interp = interpret_correlation(float(value))
                row.append({
                    "row": row_sym,
                    "col": col_sym,
                    "value": float(value),
                    "category": interp["category"],
                    "strength": interp["strength"]
                })
            matrix.append(row)
        
        return {
            "period": period,
            "symbols": list(corr.columns),
            "matrix": matrix,
            "data_points": len(aligned),
            "insights": insights,
            "errors": errors
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Correlation calculation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Rolling correlation between a pair (for time-series correlation charts)
# ---------------------------------------------------------------------------

@app.get("/api/analyze/correlation/rolling")
async def rolling_correlation(
    symbol_a: str = Query(..., description="First asset symbol (e.g., BTC-USD)"),
    symbol_b: str = Query(..., description="Second asset symbol (e.g., SPY)"),
    period: str = Query("2y", description="Lookback window (e.g., 1y, 2y, 5y, max)"),
    window: int = Query(30, ge=5, le=365, description="Rolling correlation window in days"),
):
    """
    Compute rolling Pearson correlation between two assets' daily returns.

    Returns a time series (one point per trading day, NaN-padded at the start)
    plus a summary block (current / min / max / mean / std) and a textual
    interpretation of the latest correlation value.

    Critical: yfinance returns mixed-tz Series (BTC=UTC, SPY=America/New_York)
    so we apply the same tz-strip + date-alignment + inner-join as the static
    `/api/analyze/correlation` endpoint. Without this, ``pct_change().rolling().
    corr()`` silently returns all-NaN (lesson from session 31).
    """
    fetcher = get_fetcher()

    # Fetch both — independent so one bad symbol doesn't kill the other
    series: dict[str, pd.Series] = {}
    fetch_errors: list[dict] = []
    for sym in (symbol_a, symbol_b):
        try:
            df = await fetcher.fetch_price_history(sym, period=period)
        except Exception as e:
            logger.error(f"Rolling-corr fetch failed for {sym}: {type(e).__name__}: {e}")
            raise HTTPException(
                status_code=404,
                detail=f"No data available for symbol '{sym}': {e}",
            )
        if df is None or df.empty or len(df) < window + 5:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough data for '{sym}' (need ≥{window + 5} points, got {0 if df is None else len(df)})",
            )
        series[sym] = df["Close"]

    # Normalize: strip tz + coerce to date-only + dedupe (same as matrix endpoint)
    normalized: dict[str, pd.Series] = {}
    for sym, prices in series.items():
        s = prices.copy()
        idx = s.index
        if hasattr(idx, "tz") and idx.tz is not None:
            idx = idx.tz_localize(None)
        s.index = pd.to_datetime([d.date() for d in idx])
        s = s[~s.index.duplicated(keep="last")]
        normalized[sym] = s

    # Inner-join on dates, then drop any remaining NaN
    aligned = pd.DataFrame(normalized).dropna()
    if len(aligned) < window + 5:
        raise HTTPException(
            status_code=400,
            detail=f"Not enough overlapping data ({len(aligned)} rows). Try a longer period or different assets.",
        )

    rolling = calculate_rolling_correlation(
        aligned[symbol_a],
        aligned[symbol_b],
        window=window,
    ).dropna()

    if rolling.empty:
        raise HTTPException(
            status_code=400,
            detail="Rolling correlation is undefined (constant returns?)",
        )

    # Build the JSON series (date + value) for the chart
    series_json = [
        {"date": d.strftime("%Y-%m-%d"), "value": float(v)}
        for d, v in rolling.items()
    ]
    values = [p["value"] for p in series_json]
    current = float(values[-1])
    mean = float(sum(values) / len(values))
    std = float(pd.Series(values).std())

    return {
        "symbol_a": symbol_a,
        "symbol_b": symbol_b,
        "period": period,
        "window": int(window),
        "data_points": int(len(rolling)),
        "start_date": series_json[0]["date"],
        "end_date": series_json[-1]["date"],
        "series": series_json,
        "summary": {
            "current": current,
            "min": float(min(values)),
            "max": float(max(values)),
            "mean": mean,
            "std": std,
            "regime_changes": int(sum(
                1 for i in range(1, len(values))
                if (values[i - 1] > 0) != (values[i] > 0)
            )),
        },
        "interpretation": interpret_correlation(current),
    }


# ---------------------------------------------------------------------------
# DCA (Dollar-Cost Averaging) simulator endpoint
# ---------------------------------------------------------------------------

@app.post("/api/analyze/dca")
async def dca_simulation(req: DCARequest):
    """
    Simulate a Dollar-Cost Averaging strategy for a single asset.

    Body:
      symbol:             ticker, e.g. 'BTC-USD'
      amount_per_period:  fixed amount invested at each purchase (USD)
      frequency:          'daily' | 'weekly' | 'biweekly' | 'monthly' | 'quarterly'
      period:             price history period (e.g. '2y', '5y', 'max') — used when
                          start_date/end_date are not provided
      start_date:         optional ISO date YYYY-MM-DD (inclusive)
      end_date:           optional ISO date YYYY-MM-DD (inclusive)

    Returns summary stats + full timeseries for charting.
    """
    if req.amount_per_period <= 0:
        raise HTTPException(status_code=400, detail="amount_per_period must be > 0")
    if req.frequency not in ("daily", "weekly", "biweekly", "monthly", "quarterly"):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid frequency '{req.frequency}'. "
                   f"Use: daily, weekly, biweekly, monthly, quarterly.",
        )

    fetcher = get_fetcher()

    # If explicit dates aren't provided, derive from the requested period
    fetch_period = req.period
    if req.start_date or req.end_date:
        # Need a long enough range that we can trim to start_date.
        # If user pins start_date but doesn't pin end_date, keep `period` for the end.
        # If user pins both, use 'max' so we have data covering both bounds.
        fetch_period = "max"

    try:
        df = await fetcher.fetch_price_history(req.symbol, period=fetch_period)
    except Exception as e:
        logger.error(f"DCA: price fetch failed for {req.symbol}: {e}")
        raise HTTPException(status_code=502, detail=f"Failed to fetch prices: {e}")

    if df is None or df.empty or len(df) < 2:
        raise HTTPException(
            status_code=404,
            detail=f"Not enough price data for {req.symbol} (got {len(df) if df is not None else 0} rows)",
        )

    close = df["Close"]
    # Strip tz for clean date comparisons
    if hasattr(close.index, "tz") and close.index.tz is not None:
        close = close.copy()
        close.index = close.index.tz_localize(None)

    try:
        result = simulate_dca(
            prices=close,
            amount_per_period=req.amount_per_period,
            frequency=req.frequency,
            start_date=req.start_date,
            end_date=req.end_date,
            symbol=req.symbol,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"DCA simulation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    # Attach human interpretation
    interpretation = interpret_dca_result(result)
    result["interpretation"] = interpretation
    return result


# ---------------------------------------------------------------------------
# Portfolio Backtester endpoint
# ---------------------------------------------------------------------------

@app.post("/api/analyze/backtest")
async def backtest_endpoint(req: BacktestRequest):
    """
    Run a portfolio backtest over historical data.

    Body:
      symbols:              list of tickers (>= 2)
      weights:              dict mapping each ticker → target weight (need not sum
                            to 1 exactly — server normalises)
      period:               price history period ('1y', '2y', '5y', 'max')
      rebalance_frequency:  'none' | 'monthly' | 'quarterly'
      initial_capital:      starting USD value
      transaction_cost_pct: cost per rebalance as a fraction (0.001 = 10 bps)
      benchmark:            optional ticker to compare against (e.g. 'BTC-USD',
                            'SPY'); None to disable
      risk_free_rate:       annualised, used for Sharpe/Sortino

    Returns:
      Summary stats (total return, CAGR, Sharpe, Sortino, max DD, volatility),
      full value timeseries + weight drift, optional benchmark + alpha.
    """
    if len(req.symbols) < 2:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least 2 assets for a portfolio backtest. Got {len(req.symbols)}.",
        )
    if not req.weights:
        raise HTTPException(status_code=400, detail="weights dict is empty")
    if req.initial_capital <= 0:
        raise HTTPException(status_code=400, detail="initial_capital must be > 0")
    if req.rebalance_frequency not in ("none", "monthly", "quarterly"):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid rebalance_frequency '{req.rebalance_frequency}'. "
                   f"Use: none, monthly, quarterly.",
        )

    fetcher = get_fetcher()
    price_data: dict = {}
    errors: list[dict] = []

    # Fetch all assets in the portfolio
    for sym in req.symbols:
        try:
            df = await fetcher.fetch_price_history(sym, period=req.period)
            if df.empty or len(df) < 2:
                errors.append({"symbol": sym, "error": "Not enough data"})
                continue
            price_data[sym] = df["Close"]
        except Exception as e:
            errors.append({"symbol": sym, "error": str(e)})

    if len(price_data) < 2:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Need at least 2 valid assets. Got {list(price_data.keys())}. "
                f"Errors: {errors}"
            ),
        )

    # Build aligned prices DataFrame
    try:
        # IMPORTANT: normalise tz-aware Series to plain dates BEFORE building
        # the DataFrame, otherwise pd.DataFrame(dict) does a tz-converted UNION
        # (e.g. SPY's 2024-07-01 00:00 NY → 2024-07-01 04:00 UTC, which doesn't
        # match BTC's 2024-07-01 00:00 UTC).
        normalized = {}
        for sym, s in price_data.items():
            s_copy = s.copy()
            idx = s_copy.index
            if hasattr(idx, "tz") and idx.tz is not None:
                idx = idx.tz_localize(None)
            s_copy.index = pd.to_datetime([d.date() for d in idx])
            s_copy = s_copy[~s_copy.index.duplicated(keep="last")]
            normalized[sym] = s_copy
        prices_df = pd.DataFrame(normalized).sort_index()
        aligned = prices_df.dropna()
        if len(aligned) < 30:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Not enough overlapping data points ({len(aligned)}). "
                    f"Try a longer period or check symbol availability. "
                    f"Errors: {errors}"
                ),
            )
        # Preserve original symbol order
        aligned = aligned[req.symbols]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Backtest alignment failed: {e}")
        raise HTTPException(status_code=500, detail=f"Data alignment failed: {e}")

    # Fetch benchmark if requested
    benchmark_prices = None
    benchmark_name = "Benchmark"
    if req.benchmark:
        try:
            bm_df = await fetcher.fetch_price_history(req.benchmark, period=req.period)
            if not bm_df.empty and len(bm_df) >= 2:
                benchmark_prices = bm_df["Close"]
                benchmark_name = req.benchmark
            else:
                logger.warning(f"Benchmark {req.benchmark} returned insufficient data; ignoring")
        except Exception as e:
            logger.warning(f"Benchmark fetch failed for {req.benchmark}: {e}; ignoring")

    # Infer trading days: if any crypto, use 365; otherwise 252
    has_crypto = any(("BTC" in s or "ETH" in s) for s in aligned.columns)
    trading_days = 365 if has_crypto else 252

    try:
        result = backtest_portfolio(
            prices=aligned,
            target_weights=req.weights,
            initial_capital=req.initial_capital,
            rebalance_frequency=req.rebalance_frequency,
            transaction_cost_pct=req.transaction_cost_pct,
            benchmark_prices=benchmark_prices,
            benchmark_name=benchmark_name,
            risk_free_rate=req.risk_free_rate,
            trading_days=trading_days,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Backtest failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    result["interpretation"] = interpret_backtest_result(result)
    result["fetch_errors"] = errors
    return result


# ---------------------------------------------------------------------------
# Macro indicators endpoints (FRED)
# ---------------------------------------------------------------------------

@app.get("/api/macro/indicators")
async def list_macro_indicators():
    """List all available macro indicators with metadata."""
    indicators = []
    for key, fred_code in FRED_INDICATORS.items():
        meta = INDICATOR_META.get(key, {})
        indicators.append({
            "key": key,
            "fred_code": fred_code,
            "name": meta.get("name", key),
            "unit": meta.get("unit", ""),
            "category": meta.get("category", "Other"),
        })
    # Group by category for UI rendering
    by_category: dict[str, list] = {}
    for ind in indicators:
        by_category.setdefault(ind["category"], []).append(ind)
    return {"indicators": indicators, "by_category": by_category}





@app.get("/api/macro/yield-curve")
async def yield_curve():
    """
    Special endpoint for the 2Y-10Y Treasury spread.
    Negative spread = yield curve inversion = recession indicator.
    """
    fetcher = get_fetcher()

    # Ensure both series loaded
    for ind in ("2Y_YIELD", "10Y_YIELD"):
        df = await get_macro_data(ind)
        if df is None or df.empty or len(df) < 5:
            try:
                fdf = await fetcher.fetch_fred_data(ind)
                if not fdf.empty:
                    await save_macro_data(ind, fdf)
            except Exception as e:
                logger.error(f"FRED fetch failed for {ind}: {e}")

    df_2y = await get_macro_data("2Y_YIELD")
    df_10y = await get_macro_data("10Y_YIELD")

    if df_2y is None or df_2y.empty or df_10y is None or df_10y.empty:
        raise HTTPException(status_code=502, detail="Failed to load yield curve data")

    # Rename generic 'value' column to the indicator name expected by downstream code
    df_2y = df_2y.rename(columns={"value": "2Y_YIELD"})
    df_10y = df_10y.rename(columns={"value": "10Y_YIELD"})

    # Coerce numeric, drop missing
    df_2y["2Y_YIELD"] = pd.to_numeric(df_2y["2Y_YIELD"], errors="coerce")
    df_10y["10Y_YIELD"] = pd.to_numeric(df_10y["10Y_YIELD"], errors="coerce")
    df_2y = df_2y.dropna()
    df_10y = df_10y.dropna()

    # Set date as index for joining (avoid 'date' column overlap)
    if "date" in df_2y.columns:
        df_2y["date"] = pd.to_datetime(df_2y["date"], errors="coerce")
        df_2y = df_2y.dropna(subset=["date"]).set_index("date")
    if "date" in df_10y.columns:
        df_10y["date"] = pd.to_datetime(df_10y["date"], errors="coerce")
        df_10y = df_10y.dropna(subset=["date"]).set_index("date")

    # Inner-join on common dates
    joined = df_2y.join(df_10y, how="inner").dropna()
    if joined.empty:
        raise HTTPException(status_code=502, detail="No overlapping 2Y/10Y data")

    # Spread = 10Y - 2Y
    joined["SPREAD"] = joined["10Y_YIELD"] - joined["2Y_YIELD"]

    latest_date = joined.index[-1]
    latest_2y = float(joined["2Y_YIELD"].iloc[-1])
    latest_10y = float(joined["10Y_YIELD"].iloc[-1])
    latest_spread = float(joined["SPREAD"].iloc[-1])

    is_inverted = latest_spread < 0

    # Build response series (trim to last 5 years for reasonable chart size)
    cutoff = latest_date - pd.Timedelta(days=5 * 365)
    trimmed = joined[joined.index >= cutoff]
    series = []
    for date, row in trimmed.iterrows():
        series.append({
            "date": date.strftime("%Y-%m-%d"),
            "yield_2y": float(row["2Y_YIELD"]),
            "yield_10y": float(row["10Y_YIELD"]),
            "spread": float(row["SPREAD"]),
        })

    # Count recent inversion days (last 6 months)
    six_mo_ago = latest_date - pd.Timedelta(days=180)
    recent = joined[joined.index >= six_mo_ago]
    inversion_days = int((recent["SPREAD"] < 0).sum())
    total_recent_days = int(len(recent))

    return {
        "latest_date": latest_date.strftime("%Y-%m-%d"),
        "yield_2y": latest_2y,
        "yield_10y": latest_10y,
        "spread": latest_spread,
        "spread_bps": latest_spread * 100,  # basis points
        "is_inverted": is_inverted,
        "inversion_days_last_6mo": inversion_days,
        "total_days_last_6mo": total_recent_days,
        "interpretation": (
            "Yield curve INVERTED — historically a recession warning signal"
            if is_inverted
            else "Yield curve normal — 10Y > 2Y (no inversion)"
        ),
        "data_points": len(series),
        "series": series,
    }


# ---------------------------------------------------------------------------
# Portfolio Optimization endpoints
# ---------------------------------------------------------------------------

async def _fetch_aligned_returns(symbols: list[str], period: str) -> tuple[pd.DataFrame, int]:
    """
    Fetch and align price data for the given symbols.

    Returns (returns_df, trading_days).
    """
    fetcher = get_fetcher()
    price_data: dict = {}

    for symbol in symbols:
        df = await fetcher.fetch_price_history(symbol, period=period)
        if df.empty or len(df) < 30:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough data for {symbol} (need 30+ days)"
            )
        price_data[symbol] = df["Close"]

    try:
        returns = prepare_returns_matrix(price_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    trading_days = infer_trading_days(symbols)
    return returns, trading_days


def _build_optimization_response(
    result: dict,
    returns_df: pd.DataFrame,
    trading_days: int,
    symbols: list[str],
    period: str,
) -> dict:
    """Augment an optimization result with risk contributions and diversification."""
    weights = np.array([result["weights"][s] for s in returns_df.columns])

    risk_contribs = calculate_risk_contributions(weights, returns_df, trading_days)
    div = get_diversification_score(weights)

    return {
        "symbols": symbols,
        "period": period,
        "trading_days": trading_days,
        "data_points": int(len(returns_df)),
        "weights": result["weights"],
        "expected_return": float(result["expected_return"]),
        "volatility": float(result["volatility"]),
        "sharpe_ratio": float(result["sharpe_ratio"]),
        "method": result["method"],
        "risk_contributions": risk_contribs,
        "diversification": div,
    }


@app.get("/api/macro/buffett-indicator")
async def macro_buffett_indicator(
    period: str = Query("20y", description="Lookback window. 5y/10y/20y/max."),
):
    """
    **Buffett Indicator** — US total equity market cap / US GDP × 100.

    Numerator: FRED `NCBEILQ027S` (Nonfinancial Corporate Business; Corporate
    Equities; Asset, Level, USD Billions). Denominator: FRED `GDP` (Real
    Gross Domestic Product, USD Billions). Both quarterly, inner-joined.

    Returns:
      * latest.buffett_pct
      * latest.equity_mcap_usd_b
      * latest.gdp_usd_b
      * regime: category/label/color
      * percentile_rank: current vs full FRED history
      * history_summary: min/max/mean/median + dates
      * regime_thresholds: 7 buckets (deep_value → extreme_overvalued)
      * series: quarterly [{date, buffett_pct, equity_mcap_usd_b, gdp_usd_b}]
      * interpretation, methodology
    """
    try:
        result = await compute_buffett_indicator(period=period)
    except Exception as e:
        logger.error(f"buffett-indicator({period}) failed: {e}")
        raise HTTPException(status_code=500, detail=f"Buffett indicator failed: {e}")
    if "error" in result and not result.get("series"):
        raise HTTPException(status_code=400, detail=result["error"])
    return result


# ============================================================================
# Session 36 — Additional valuation indicators
# Literal paths MUST come BEFORE the /api/macro/{indicator} wildcard below,
# otherwise FastAPI's positional routing catches them with "Unknown indicator".
# ============================================================================

@app.get("/api/macro/tobins-q")
async def macro_tobins_q(
    period: str = Query("20y", description="Lookback window. 5y/10y/20y/max."),
):
    """
    **Tobin's Q** — US total equity market cap / US corporate net worth (Fed Z.1).

    NOTE: As of Session 36, this endpoint is disabled because the FRED series
    for nonfinancial corporate net worth (NCBINDFUNDRESEQ027S / TNWMVBSNNCB)
    returns 404 since 2025. See /api/macro/equity-yield for an alternative
    US valuation metric using real corporate profits.

    Returns a 503 Service Unavailable with a graceful explanation.
    """
    result = await compute_tobins_q(period=period)
    if "error" in result:
        raise HTTPException(status_code=503, detail=result["error"])
    if result.get("status") == "disabled":
        raise HTTPException(status_code=503, detail=result.get("error", "disabled"))
    return result


@app.get("/api/macro/shiller-cape")
async def macro_shiller_cape(
    period: str = Query("20y", description="Lookback window. 5y/10y/20y/max."),
):
    """
    **Shiller CAPE** — DISABLED in Session 36.

    FRED SP500 daily series only dates back to 2016-07-05 (S&P license
    restriction) and the quarterly alignment with BEA A053RC1Q027SBEA was
    unreliable in production. See multpl.com/shiller-pe for the canonical
    Shiller series, or /api/macro/equity-yield for a working FRED-only proxy.
    """
    return await compute_shiller_cape(period=period)


@app.get("/api/macro/trailing-pe")
async def macro_trailing_pe(
    period: str = Query("20y", description="Lookback window. 5y/10y/20y/max."),
):
    """
    **Trailing P/E ratio** — DISABLED in Session 36.

    Same reason as shiller-cape (FRED SP500 only back to 2016-07). The
    /api/macro/equity-yield endpoint returns an inverse-PE proxy (yield)
    that works with stable FRED series.
    """
    return await compute_trailing_pe(period=period)


@app.get("/api/macro/equity-yield")
async def macro_equity_yield(
    period: str = Query("20y", description="Lookback window. 5y/10y/20y/max."),
):
    """
    **Equity Earnings Yield** = Real Corporate Profits (SAAR) / Equity Market Cap.

    Rational P/E proxy: returns the earnings yield percentage AND its
    inverse (implicit trailing P/E ratio). No resampling required — both
    inputs are FRED quarterly series.

    Inputs:
      * FRED A053RC1Q027SBEA — Corporate Profits Before Tax (BEA quarterly,
        USD Billions, SAAR). Already annualised at source.
      * FRED NCBEILQ027S — Nonfinancial Corporate Equity Market Value
        (Fed Z.1, quarterly, USD Millions -> /1000).

    Returns the same shape as /api/macro/buffett-indicator plus an
    extra ``yield_pct`` field. Higher yield = cheaper valuation.
    """
    try:
        result = await compute_equity_yield(period=period)
    except Exception as e:
        logger.error(f"equity-yield({period}) failed: {e}")
        raise HTTPException(status_code=500, detail=f"Equity yield failed: {e}")
    if "error" in result and not result.get("series"):
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.get("/api/macro/{indicator}")
async def get_macro_series(
    indicator: str,
    start_date: Optional[str] = Query(None, description="Start date YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="End date YYYY-MM-DD"),
    limit: int = Query(2000, description="Max data points to return"),
):
    """
    Get time series for a macro indicator.

    Tries DB cache first; falls back to FRED API and persists.
    """
    if indicator not in FRED_INDICATORS:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown indicator '{indicator}'. Available: {list(FRED_INDICATORS.keys())}"
        )

    fetcher = get_fetcher()

    # Try DB cache first
    df = await get_macro_data(indicator, start_date, end_date)

    # If DB empty or has too little data, fetch from FRED
    if df is None or len(df) < 5:
        try:
            df = await fetcher.fetch_fred_data(indicator, start_date, end_date)
            if not df.empty:
                await save_macro_data(indicator, df)
        except Exception as e:
            logger.error(f"FRED fetch failed for {indicator}: {e}")
            if df is None or df.empty:
                raise HTTPException(status_code=502, detail=f"FRED fetch failed: {e}")

    if df is None or df.empty:
        raise HTTPException(status_code=404, detail=f"No data for {indicator}")

    # Trim to limit (most recent N rows)
    if len(df) > limit:
        df = df.tail(limit)

    # Sanitize values: ensure JSON-serializable floats
    # DB returns generic 'value' column; rename to indicator name for consistency
    if "value" in df.columns and indicator not in df.columns:
        df = df.rename(columns={"value": indicator})

    # Normalize date column — coerce to datetime so we can strftime uniformly
    if "date" in df.columns and not pd.api.types.is_datetime64_any_dtype(df["date"]):
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date"])
        df = df.set_index("date")

    series = []
    for date, row in df.iterrows():
        raw = row[indicator] if indicator in df.columns else row.get("value")
        try:
            v = float(raw) if raw is not None else None
        except (ValueError, TypeError):
            v = None
        # Format date consistently
        if hasattr(date, "strftime"):
            date_str = date.strftime("%Y-%m-%d")
        else:
            date_str = str(date)
        series.append({"date": date_str, "value": v})

    meta = INDICATOR_META.get(indicator, {})
    return {
        "indicator": indicator,
        "fred_code": FRED_INDICATORS[indicator],
        "name": meta.get("name", indicator),
        "unit": meta.get("unit", ""),
        "category": meta.get("category", "Other"),
        "data_points": len(series),
        "start_date": series[0]["date"] if series else None,
        "end_date": series[-1]["date"] if series else None,
        "series": series,
    }


@app.get("/api/macro/{indicator}/summary")
async def get_macro_summary(indicator: str):
    """
    Get a summary for a macro indicator:
      - current (latest) value
      - 1M, 3M, 6M, 1Y, 5Y changes (absolute and pct)
      - 52-week high/low
      - inversion flag (for yield curve)
    """
    if indicator not in FRED_INDICATORS:
        raise HTTPException(status_code=404, detail=f"Unknown indicator '{indicator}'")

    fetcher = get_fetcher()

    # Ensure data is loaded
    df = await get_macro_data(indicator)
    if df is None or df.empty or len(df) < 5:
        try:
            df = await fetcher.fetch_fred_data(indicator)
            if not df.empty:
                await save_macro_data(indicator, df)
        except Exception as e:
            logger.error(f"FRED fetch failed for {indicator}: {e}")
            raise HTTPException(status_code=502, detail=f"FRED fetch failed: {e}")

    if df is None or df.empty:
        raise HTTPException(status_code=404, detail=f"No data for {indicator}")

    # Defensive: ensure date-as-DatetimeIndex (older DB rows or unexpected
    # sources may have 'date' as a column rather than the index).
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date"]).set_index("date")
        df.index.name = "date"

    # Drop missing values (FRED uses '.')
    if "value" in df.columns and indicator not in df.columns:
        df = df.rename(columns={"value": indicator})
    if indicator in df.columns:
        df[indicator] = pd.to_numeric(df[indicator], errors="coerce")
        df = df.dropna()

    if df.empty:
        raise HTTPException(status_code=404, detail=f"No valid data for {indicator}")

    latest_date = df.index[-1]
    latest_value = float(df[indicator].iloc[-1])

    def _value_at_offset(years: float):
        target = latest_date - pd.Timedelta(days=int(years * 365.25))
        prior = df[df.index <= target]
        if prior.empty:
            return None
        return float(prior[indicator].iloc[-1])

    offsets = {
        "1M":  1 / 12,
        "3M":  3 / 12,
        "6M":  6 / 12,
        "1Y":  1.0,
        "5Y":  5.0,
    }
    changes = {}
    for label, yrs in offsets.items():
        prev = _value_at_offset(yrs)
        if prev is None:
            changes[label] = {"absolute": None, "pct": None}
        else:
            abs_change = latest_value - prev
            pct_change = (abs_change / prev * 100.0) if prev != 0 else None
            changes[label] = {
                "absolute": abs_change,
                "pct": pct_change,
            }

    # 52-week high/low (use last 252 trading days equivalent: 365 calendar days)
    cutoff_52w = latest_date - pd.Timedelta(days=365)
    window_52w = df[df.index >= cutoff_52w][indicator]
    high_52w = float(window_52w.max()) if not window_52w.empty else None
    low_52w = float(window_52w.min()) if not window_52w.empty else None

    meta = INDICATOR_META.get(indicator, {})
    return {
        "indicator": indicator,
        "name": meta.get("name", indicator),
        "unit": meta.get("unit", ""),
        "category": meta.get("category", "Other"),
        "latest_date": latest_date.strftime("%Y-%m-%d"),
        "latest_value": latest_value,
        "latest_value_display": _format_indicator_value(latest_value, meta.get("unit", "")),
        "changes": changes,
        "high_52w": high_52w,
        "low_52w": low_52w,
    }


@app.post("/api/portfolio/optimize")
async def optimize_portfolio(req: OptimizeRequest):
    """
    Mean-Variance portfolio optimization (Markowitz).

    Modes:
      - max_sharpe      : maximize Sharpe ratio (tangent portfolio)
      - min_volatility  : minimize portfolio volatility (no target)
      - target_return   : minimize vol for given expected return (req.target_return)
      - target_risk     : maximize return for given max volatility (req.target_risk)

    Returns optimal weights, expected return, volatility, Sharpe ratio,
    per-asset risk contributions and a diversification score.
    """
    if len(req.symbols) < 2:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least 2 symbols for portfolio optimization. Got {len(req.symbols)}."
        )

    if req.mode not in ("max_sharpe", "min_volatility", "target_return", "target_risk"):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid mode '{req.mode}'. Use: max_sharpe, min_volatility, target_return, target_risk."
        )

    if req.mode == "target_return" and req.target_return is None:
        raise HTTPException(status_code=400, detail="target_return is required for mode='target_return'")
    if req.mode == "target_risk" and req.target_risk is None:
        raise HTTPException(status_code=400, detail="target_risk is required for mode='target_risk'")

    try:
        returns_df, trading_days = await _fetch_aligned_returns(req.symbols, req.period)
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Portfolio data fetch failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

    try:
        if req.mode == "max_sharpe":
            result = optimize_max_sharpe(returns_df, req.risk_free_rate, trading_days)
        elif req.mode == "min_volatility":
            result = optimize_min_volatility(returns_df, req.risk_free_rate, trading_days)
        elif req.mode == "target_return":
            result = optimize_target_return(returns_df, req.target_return, req.risk_free_rate, trading_days)
        else:  # target_risk
            result = optimize_target_risk(returns_df, req.target_risk, req.risk_free_rate, trading_days)
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Optimization failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

    return _build_optimization_response(
        result, returns_df, trading_days, req.symbols, req.period
    )


@app.post("/api/portfolio/efficient-frontier")
async def efficient_frontier_endpoint(req: EfficientFrontierRequest):
    """
    Generate the efficient frontier for the given asset universe.

    Returns a list of (expected_return, volatility, sharpe_ratio, weights)
    points along the efficient frontier, plus the max-Sharpe and min-vol
    endpoint portfolios for highlighting.
    """
    if len(req.symbols) < 2:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least 2 symbols. Got {len(req.symbols)}."
        )

    if req.n_points < 5 or req.n_points > 500:
        raise HTTPException(
            status_code=400,
            detail=f"n_points must be between 5 and 500. Got {req.n_points}."
        )

    try:
        returns_df, trading_days = await _fetch_aligned_returns(req.symbols, req.period)
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Efficient frontier data fetch failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

    try:
        frontier = efficient_frontier(returns_df, req.n_points, req.risk_free_rate, trading_days)
    except Exception as e:
        logger.error("Efficient frontier generation failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

    if not frontier:
        raise HTTPException(status_code=500, detail="Failed to generate efficient frontier")

    # Highlight portfolios for plotting
    try:
        max_sharpe = optimize_max_sharpe(returns_df, req.risk_free_rate, trading_days)
    except RuntimeError:
        max_sharpe = None

    try:
        min_vol = optimize_min_volatility(returns_df, req.risk_free_rate, trading_days)
    except RuntimeError:
        min_vol = None

    # Equal-weight benchmark
    n = len(req.symbols)
    eq_weights = {s: 1.0 / n for s in req.symbols}
    eq_return, eq_vol, eq_sharpe = portfolio_performance_for_dict(
        eq_weights, returns_df, req.risk_free_rate, trading_days
    )

    response = {
        "symbols": req.symbols,
        "period": req.period,
        "trading_days": trading_days,
        "data_points": int(len(returns_df)),
        "n_points": len(frontier),
        "risk_free_rate": req.risk_free_rate,
        "frontier": [
            {
                "expected_return": float(p["expected_return"]),
                "volatility": float(p["volatility"]),
                "sharpe_ratio": float(p["sharpe_ratio"]),
            }
            for p in frontier
        ],
        "highlights": {
            "max_sharpe": _format_highlight(max_sharpe) if max_sharpe else None,
            "min_volatility": _format_highlight(min_vol) if min_vol else None,
            "equal_weight": {
                "weights": eq_weights,
                "expected_return": float(eq_return),
                "volatility": float(eq_vol),
                "sharpe_ratio": float(eq_sharpe),
            },
        },
    }
    return response


def portfolio_performance_for_dict(weights_dict, returns_df, risk_free_rate, trading_days):
    """Helper: evaluate weights given as a dict (column order = returns_df columns)."""
    w = np.array([weights_dict[s] for s in returns_df.columns])
    mean_returns = returns_df.mean().values * trading_days
    cov_matrix = returns_df.cov().values * trading_days
    stats = calculate_portfolio_stats(w, mean_returns, cov_matrix, risk_free_rate)
    return stats["expected_return"], stats["volatility"], stats["sharpe_ratio"]


def _format_highlight(result):
    return {
        "weights": result["weights"],
        "expected_return": float(result["expected_return"]),
        "volatility": float(result["volatility"]),
        "sharpe_ratio": float(result["sharpe_ratio"]),
    }


# -----------------------------------------------------------------------
# Risk Parity endpoint
# -----------------------------------------------------------------------

@app.post("/api/portfolio/risk-parity")
async def risk_parity_endpoint(req: RiskParityRequest):
    """
    Compute a risk-parity portfolio for the given assets.

    Risk parity allocates capital so that each asset contributes an EQUAL
    fraction of total portfolio risk (1/N). This avoids the "all eggs in
    one basket" failure mode of naive equal weighting (which gives the same
    dollar weight to a low-vol and a high-vol asset).

    Methods:
      - inverse_vol : w_i ∝ 1/σ_i            (closed-form, ignores correlation)
      - erc_diag    : ERC with diagonal Σ     (iterative, ignores correlation)
      - erc_full    : ERC with full Σ         (default — accounts for correlation)

    Returns weights, per-asset risk contributions, the equal-weight 1/N
    benchmark, plus the chosen method's plain-English description.
    """
    if req.method not in RISK_PARITY_METHODS:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown method {req.method!r}. Choose one of {list(RISK_PARITY_METHODS)}",
        )
    if len(req.symbols) < 2:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least 2 symbols for risk parity. Got {len(req.symbols)}.",
        )

    fetcher = get_fetcher()
    price_data: dict[str, pd.Series] = {}
    errors: list[dict] = []

    for symbol in req.symbols:
        try:
            df = await fetcher.fetch_price_history(symbol, period=req.period)
            if df.empty or len(df) < 30:
                errors.append({"symbol": symbol, "reason": f"only {len(df)} days of data"})
                continue
            price_data[symbol] = df["Close"]
        except HTTPException:
            errors.append({"symbol": symbol, "reason": "fetch failed"})
        except Exception as e:
            logger.warning("Risk-parity fetch failed for %s: %s", symbol, e)
            errors.append({"symbol": symbol, "reason": str(e)[:120]})

    if len(price_data) < 2:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Need at least 2 valid assets to compute risk parity.",
                "errors": errors,
            },
        )

    try:
        result = calculate_risk_parity(price_data, method=req.method)
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Risk parity calculation failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Risk-parity calc failed: {e}")

    # Diversification score for the chosen weights
    weights_arr = np.array([result["weights"][s] for s in result["symbols"]])
    diversification = get_diversification_score(weights_arr)

    # Same for the equal-weight benchmark
    n = len(result["symbols"])
    eq_arr = np.ones(n) / n
    eq_diversification = get_diversification_score(eq_arr)

    return {
        "symbols": req.symbols,
        "period": req.period,
        "method": req.method,
        "available_methods": list(RISK_PARITY_METHODS),
        "trading_days": result["trading_days"],
        "data_points": result["data_points"],
        "weights": result["weights"],
        "weights_array": result["weights_array"],
        "risk_contributions": result["risk_contributions"],
        "annualised_vols": result["annualised_vols"],
        "expected_return": result["expected_return"],
        "volatility": result["volatility"],
        "sharpe_ratio": result["sharpe_ratio"],
        "diversification": diversification,
        "equal_weight_benchmark": {
            **result["equal_weight_benchmark"],
            "diversification": eq_diversification,
        },
        "cov_matrix": result["cov_matrix"],
        "correlation_matrix": result["correlation_matrix"],
        "description": result["description"],
        "fetch_warnings": errors,
    }


@app.post("/api/portfolio/stats")
async def portfolio_stats(req: PortfolioStatsRequest):
    """
    Evaluate user-provided weights and return full portfolio analytics:
    expected return, volatility, Sharpe, risk contributions, diversification.
    """
    if not req.weights:
        raise HTTPException(status_code=400, detail="weights dict is empty")

    # Validate weights sum ~1
    total = sum(req.weights.values())
    if abs(total - 1.0) > 0.01:
        raise HTTPException(
            status_code=400,
            detail=f"Weights must sum to 1.0 (±0.01). Got {total:.4f}."
        )

    symbols = list(req.weights.keys())
    if len(symbols) < 2:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least 2 assets. Got {len(symbols)}."
        )

    try:
        returns_df, trading_days = await _fetch_aligned_returns(symbols, req.period)
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Portfolio stats data fetch failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

    try:
        # Reorder weights dict to match returns_df columns
        ordered_weights = {s: float(req.weights.get(s, 0.0)) for s in returns_df.columns}
        weights_arr = np.array([ordered_weights[s] for s in returns_df.columns])

        expected_return, volatility, sharpe = portfolio_performance_for_dict(
            ordered_weights, returns_df, req.risk_free_rate, trading_days
        )

        risk_contribs = calculate_risk_contributions(weights_arr, returns_df, trading_days)
        div = get_diversification_score(weights_arr)
    except Exception as e:
        logger.error("Portfolio stats calculation failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "symbols": symbols,
        "period": req.period,
        "trading_days": trading_days,
        "data_points": int(len(returns_df)),
        "weights": ordered_weights,
        "weight_sum": float(sum(ordered_weights.values())),
        "expected_return": float(expected_return),
        "volatility": float(volatility),
        "sharpe_ratio": float(sharpe),
        "risk_free_rate": req.risk_free_rate,
        "risk_contributions": risk_contribs,
        "diversification": div,
    }


# ---------------------------------------------------------------------------
# BTC Cycles & On-chain Risk endpoints
#   /api/btc/dominance  — CoinGecko global snapshot (BTC dom %, total mcap)
#   /api/btc/onchain    — blockchain.com: hash-rate / difficulty / miners-rev
#   /api/btc/sentiment  — alternative.me Fear & Greed Index (history + zones)
#   /api/btc/cycle      — proprietary cycle risk snapshot (Mayer, 200W MA,
#                         Pi Cycle proximity, ATH/ATL distance, volatility
#                         windows, halving position)
# ---------------------------------------------------------------------------


def _series_to_chart_records(df: pd.DataFrame, value_col: str, limit: int = 1800) -> list:
    """Convert a (date-indexed) Series/DataFrame to [{date, value}] chart points."""
    if df is None or df.empty:
        return []
    df = df.tail(limit)
    if value_col not in df.columns:
        # First numeric column as fallback
        for c in df.columns:
            if pd.api.types.is_numeric_dtype(df[c]):
                value_col = c
                break
    out = []
    for date, row in df.iterrows():
        date_str = date.strftime("%Y-%m-%d") if hasattr(date, "strftime") else str(date)
        try:
            v = float(row[value_col]) if row[value_col] is not None else None
        except (ValueError, TypeError):
            v = None
        out.append({"date": date_str, "value": v})
    return out


@app.get("/api/btc/dominance")
async def btc_dominance():
    """
    CoinGecko global snapshot: BTC dominance %, altcoin breakdown, total
    market cap and 24h volume. Cached for 30 min upstream.
    """
    fetcher = get_dominance_fetcher()
    try:
        snap = await fetcher.fetch_snapshot()
    except Exception as e:
        logger.error(f"CoinGecko snapshot failed: {e}")
        raise HTTPException(status_code=502, detail=f"CoinGecko fetch failed: {e}")

    # Pull out the pieces the UI cares about, with stable ordering
    total_mcap = snap.get("total_market_cap_usd", 0.0)
    total_vol = snap.get("total_volume_24h_usd", 0.0)
    raw_pct = snap.get("market_cap_percentage", {})

    # Sort by dominance descending
    sorted_pct = dict(sorted(raw_pct.items(), key=lambda kv: kv[1], reverse=True))

    # Compose display strings
    def _mcap_str(v: float) -> str:
        if not v:
            return "N/A"
        if v >= 1e12:
            return f"${v / 1e12:,.2f}T"
        if v >= 1e9:
            return f"${v / 1e9:,.2f}B"
        if v >= 1e6:
            return f"${v / 1e6:,.2f}M"
        return f"${v:,.0f}"

    return {
        "source": snap.get("source", "live"),
        "updated_at": snap.get("updated_at"),
        "total_market_cap_usd": total_mcap,
        "total_market_cap_display": _mcap_str(total_mcap),
        "total_volume_24h_usd": total_vol,
        "total_volume_24h_display": _mcap_str(total_vol),
        "active_cryptocurrencies": snap.get("active_cryptocurrencies", 0),
        "btc_dominance_pct": raw_pct.get("btc"),
        "eth_dominance_pct": raw_pct.get("eth"),
        "stablecoin_dominance_pct": round(
            (raw_pct.get("usdt", 0.0) or 0.0) + (raw_pct.get("usdc", 0.0) or 0.0),
            2,
        ),
        "market_cap_percentage": sorted_pct,
        "interpretation": (
            "BTC dominance is the share of the total crypto market cap held by "
            "Bitcoin. Rising BTC dom = risk-off (capital rotating into BTC). "
            "Falling = alt-season risk-on."
        ),
    }


@app.get("/api/btc/dominance/history")
async def btc_dominance_history(
    period: str = Query(
        "1y",
        description="History window — one of 30d, 90d, 180d, 1y.",
        regex="^(30d|1mo|1m|90d|3mo|3m|180d|6mo|6m|1y|12mo|365d)$",
    ),
    top_n: int = Query(
        20, ge=2, le=20,
        description="Number of top market-cap coins used as the 'total proxy' "
                    "(covers ~92% of crypto market cap at top_n=20).",
    ),
):
    """
    Historical dominance chart data (BTC / ETH / stablecoins / alt share).

    Builds a daily time-series of market-cap-weighted dominance ratios by
    combining yfinance price history with CoinGecko current circulating
    supplies (single /coins/markets call, cached 24h). Returns four daily
    series plus per-series stats (current / min / max / avg / min_date /
    max_date) for fractal/cycle analysis.

    Notes:
      - 'total proxy' excludes ~8% of the market (micro-caps), so absolute
        % values differ slightly from CoinMarketCap; trends and key
        dominance levels are accurate.
      - CoinGecko free-tier /coins/markets has a tight rate limit — the
        fetcher caches supplies 24h. Use period=1y for the most
        for-cycle-relevant lookback.
      - Cached 6 h upstream (history moves only a few % per day).
    """
    fetcher = get_dominance_fetcher()
    try:
        result = await fetcher.fetch_history(period=period, top_n=top_n)
    except Exception as e:
        logger.error(f"Dominance history fetch failed: {e}")
        raise HTTPException(
            status_code=502,
            detail=f"CoinGecko history fetch failed: {e}",
        )
    return result


@app.get("/api/btc/onchain")
async def btc_onchain(
    timespan: str = Query(
        "5years",
        description="One of: 1year, 2years, 3years, 5years, all",
        regex="^(1y|2y|3y|5y|1year|2years|3years|5years|all|max)$",
    ),
    limit: int = Query(1800, description="Max data points returned per metric"),
):
    """
    Bitcoin on-chain network state from public free APIs.

    Returns three series with their latest values + chart history:
      - hash-rate      (TH/s)        — blockchain.com /charts/hash-rate
      - difficulty     (block diff) — blockchain.com /charts/difficulty
      - miners-revenue (USD)         — blockchain.com /charts/miners-revenue
    """
    # Normalise legacy "Xy" aliases to blockchain.com's spelled-out form
    normalised = {
        "1y": "1year", "2y": "2years", "3y": "3years", "5y": "5years",
    }.get(timespan, timespan)
    if normalised == "max":
        normalised = "all"

    fetcher = get_onchain_fetcher()

    # Also fetch live block height (mempool.space) for context
    try:
        block_height = await fetcher.fetch_block_height()
    except Exception as e:
        logger.warning(f"mempool.space block-height fetch failed: {e}")
        block_height = None

    metric_payload = {}
    errors = []

    for metric in ("hash-rate", "difficulty", "miners-revenue"):
        try:
            df = await fetcher.fetch_chain_chart(metric, timespan=normalised)
        except Exception as e:
            logger.error(f"Blockchain.com {metric} failed: {e}")
            errors.append({"metric": metric, "error": str(e)})
            df = None

        if df is None or df.empty:
            metric_payload[metric] = {
                "name": metric,
                "latest_value": None,
                "latest_date": None,
                "history": [],
                "error": "no_data",
            }
            continue

        latest_val = float(df[metric].iloc[-1]) if metric in df.columns else None
        latest_date = df.index[-1].strftime("%Y-%m-%d") if not df.empty else None
        history = _series_to_chart_records(df, metric, limit=limit)

        metric_payload[metric] = {
            "name": metric,
            "latest_value": latest_val,
            "latest_date": latest_date,
            "history": history,
        }

    return {
        "source": "blockchain.info",
        "timespan": normalised,
        "current_block_height": block_height,
        "series": metric_payload,
        "errors": errors,
    }


@app.get("/api/btc/sentiment")
async def btc_sentiment(
    limit: int = Query(730, ge=1, le=4000, description="Days of history to return"),
):
    """
    Fear & Greed Index (alternative.me) + 30/90/365 day averages and zone
    classification. Limiting returned history to keep payload size sane.
    """
    fetcher = get_onchain_fetcher()
    try:
        df = await fetcher.fetch_fear_and_greed(limit=limit)
    except Exception as e:
        logger.error(f"Fear & Greed fetch failed: {e}")
        raise HTTPException(status_code=502, detail=f"Fear & Greed fetch failed: {e}")

    if df.empty:
        raise HTTPException(status_code=502, detail="Fear & Greed returned no data")

    current_value = int(df["value"].iloc[-1])
    current_classification = str(df["classification"].iloc[-1])

    def _mean_of_last(n: int):
        if len(df) < 1:
            return None
        sample = df["value"].iloc[-min(n, len(df)):]
        return round(float(sample.mean()), 2)

    avg_7d = _mean_of_last(7)
    avg_30d = _mean_of_last(30)
    avg_90d = _mean_of_last(90)
    avg_365d = _mean_of_last(365)

    # 30-day history for chart
    history = []
    chart_df = df.tail(180)  # 6 months for chart
    for date, row in chart_df.iterrows():
        history.append({
            "date": date.strftime("%Y-%m-%d"),
            "value": int(row["value"]),
            "classification": str(row["classification"]),
        })

    # Zone interpretation mapping (alternative.me uses 5 zones)
    def _zone(v: int) -> dict:
        if v <= 24:
            return {"zone": "extreme_fear", "label": "Extreme Fear",
                    "description": "Historically a strong buying opportunity — investors are very worried"}
        if v <= 49:
            return {"zone": "fear", "label": "Fear",
                    "description": "Investors are worried — potential buying zone"}
        if v <= 54:
            return {"zone": "neutral", "label": "Neutral",
                    "description": "Market sentiment is balanced"}
        if v <= 74:
            return {"zone": "greed", "label": "Greed",
                    "description": "Investors are getting greedy — be cautious"}
        return {"zone": "extreme_greed", "label": "Extreme Greed",
                "description": "Investors are very greedy — historically a time to be cautious"}

    zone_now = _zone(current_value)
    zone_30 = _zone(int(avg_30d)) if avg_30d is not None else None

    return {
        "source": "alternative.me",
        "current_value": current_value,
        "current_classification": current_classification,
        "current_zone": zone_now,
        "averages": {
            "7d":  avg_7d,
            "30d": avg_30d,
            "90d": avg_90d,
            "365d": avg_365d,
            "zone_30d": zone_30,
        },
        "history": history,
        "data_points": int(len(df)),
        "interpretation": (
            f"Today: {zone_now['label']} ({current_value}/100) — "
            f"{zone_now['description']}. "
            f"30-day average sits at {avg_30d} ({zone_30['label'] if zone_30 else 'n/a'})."
        ),
    }


@app.get("/api/btc/cycle")
async def btc_cycle(period: str = Query("5y", description="BTC-USD history period (default 5y)")):
    """
    Full BTC cycle & risk snapshot — proprietary fair-value framework.

    Combines pure-math price indicators (Mayer Multiple, 200W MA, Pi Cycle
    proximity, ATH/ATL distance, rolling realised volatility windows) with
    halving-cycle position using block height from mempool.space.

    This is our open-data alternative to the Glassnode MVRV Z-Score —
    no paid API key required.
    """
    fetcher = get_fetcher()

    # 1) BTC-USD price history
    try:
        df = await fetcher.fetch_price_history("BTC-USD", period=period)
    except Exception as e:
        logger.error(f"BTC cycle: BTC-USD fetch failed: {e}")
        raise HTTPException(status_code=502, detail=f"BTC-USD price fetch failed: {e}")

    if df.empty or df["Close"].dropna().empty:
        raise HTTPException(status_code=404, detail="No BTC-USD price data")

    prices = df["Close"].dropna()

    # 2) Live block height (mempool.space) — small 5-min cache via fetcher
    onchain = get_onchain_fetcher()
    try:
        current_block = await onchain.fetch_block_height()
    except Exception as e:
        logger.warning(f"BTC cycle: block-height fetch failed: {e}")
        current_block = None

    # 3) Compute full snapshot
    try:
        snapshot = compute_full_btc_cycle_snapshot(prices=prices, current_block=current_block)
    except Exception as e:
        logger.error(f"BTC cycle math failed: {e}")
        raise HTTPException(status_code=500, detail=f"Cycle math failed: {e}")

    snapshot["symbol"] = "BTC-USD"
    snapshot["period"] = period
    return snapshot


@app.get("/api/btc/backtest")
async def btc_backtest_endpoint(period: str = Query("max", description="BTC-USD history period (use 'max' for full history — required for 2013/2017/2021 cycles)")):
    """
    Historical BTC cycle backtest — validates our cycle indicators on past
    bull/bear cycles. For each well-known cycle (2013, 2017, 2021) we replay
    the Mayer Multiple, 200-week MA, and Pi Cycle proximity at +/- 90/30/0
    days relative to the cycle's ATH and trough, and report what our
    signals would have said. Use period='max' to get all 3 cycles.
    """
    fetcher = get_fetcher()
    try:
        df = await fetcher.fetch_price_history("BTC-USD", period=period)
    except Exception as e:
        logger.error(f"BTC backtest: BTC-USD fetch failed: {e}")
        raise HTTPException(status_code=502, detail=f"BTC-USD price fetch failed: {e}")

    if df.empty or df["Close"].dropna().empty:
        raise HTTPException(status_code=404, detail="No BTC-USD price data")

    prices = df["Close"].dropna()
    try:
        result = backtest_all_cycles(prices)
    except Exception as e:
        logger.error(f"BTC backtest math failed: {e}")
        raise HTTPException(status_code=500, detail=f"Backtest math failed: {e}")

    result["symbol"] = "BTC-USD"
    result["period"] = period
    return result


@app.get("/api/btc/macro-context")
async def btc_macro_context_endpoint(
    period: str = Query("5y", description="BTC-USD history period (1y/2y/5y/10y/max). Macro series come from FRED and are limited by their own start dates.")
):
    """
    BTC Macro Overlay — situate Bitcoin's price cycle within the macro backdrop.

    Phase 10C: this endpoint now delegates to the generic symbol-driven
    `compute_macro_context_for_symbol("BTC-USD")` so the math + response
    shape are identical to `/api/cycles/macro-context?symbol=BTC-USD`.
    The legacy `btc_price_latest_usd` field is mirrored from `price_latest`
    so existing consumers (Phase 8 CycleMacroSection.tsx) keep working.

    Returns:
      * macros.{cpi,fedfunds,dxy}     — latest value, 1Y/5Y change, status
      * regime                         — fed stance, inflation regime, dollar regime,
                                          combined BTC tailwind verdict + interpretation
      * correlations                   — BTC vs each macro over 3m / 12m / full-period windows
      * timeseries                     — aligned monthly series for charting
    """
    try:
        result = await compute_macro_context_for_symbol("BTC-USD", period=period)
    except Exception as e:
        logger.error(f"BTC macro-context math failed: {e}")
        raise HTTPException(status_code=500, detail=f"Macro context math failed: {e}")
    if "error" in result and not result.get("macros") and not result.get("regime"):
        raise HTTPException(status_code=502, detail=result["error"])
    # Backward-compat alias for Phase 8 consumers (CycleMacroSection.tsx)
    if "price_latest" in result and "btc_price_latest_usd" not in result:
        result["btc_price_latest_usd"] = result["price_latest"]
    result["period"] = period
    return result


# ============================================================================
#  Phase 10 — Multi-Asset Cycle Analyzer
# ============================================================================
#
#  Cycles tab: a multi-asset workspace that wraps any yfinance-supported
#  ticker (BTC, SPY, GC=F, TLT, ...). Provides:
#    * /api/cycles/assets                  — list of pre-defined assets
#    * /api/cycles/macro-context           — generic macro overlay (any symbol)
#    * /api/cycles/presidential            — presidential-cycle phase overlay
#    * /api/cycles/pattern-match           — DTW-based similar-period finder
#    * /api/cycles/dominant-cycles         — FFT-based dominant cycle detector
#
#  All symbol params accept either pre-defined tickers (BTC-USD, ^GSPC, GC=F,
#  QQQ, IWM, SPY, TLT, ETH-USD) or any free-form yfinance ticker. User-friendly
#  aliases (BTC, SPX, GOLD) are normalised via `universe_normalize`.
#
#  Decision: deliberately does NOT replace /api/btc/macro-context — the old
#  endpoint stays, the new tab talks to /api/cycles/*.
# ---------------------------------------------------------------------------


@app.get("/api/cycles/assets")
async def cycles_assets():
    """
    List the curated asset universe for the Cycles tab.

    Each entry reports which sub-features are available for that asset:
      presidential, dominant_cycles, macro.

    The UI uses `asset_class` to decide whether to show the macro tab
    and whether to use the presidential-cycle as a frame of reference.
    """
    out = []
    for a in universe_list_assets():
        a2 = dict(a)
        a2["class_label"] = ASSET_CLASS_LABEL.get(a["asset_class"], a["asset_class"])
        out.append(a2)
    return {"assets": out, "total": len(out)}


@app.get("/api/cycles/macro-context")
async def cycles_macro_context(
    symbol: str = Query("BTC-USD", description="Any yfinance ticker (BTC-USD, SPY, ^GSPC, GC=F, QQQ, IWM, TLT, ETH-USD). Aliases: BTC, SPX, GOLD."),
    period: str = Query("5y", description="5y / 10y / 2y / 1y / max"),
):
    """
    Symbol-driven macro overlay: aligns an asset's price with FRED CPI,
    Federal Funds Rate, and Trade-Weighted USD Index. Returns the same
    shape as /api/btc/macro-context (the backend BTC tab still uses that
    one for backward compat).

    Regime verdict (Fed stance + inflation + dollar) applies equally to
    any asset — the math doesn't care which one is in the 'price' slot.
    """
    symbol_norm = universe_normalize(symbol)
    try:
        result = await compute_macro_context_for_symbol(symbol_norm, period=period)
    except Exception as e:
        logger.error(f"cycles/macro-context({symbol}) failed: {e}")
        raise HTTPException(status_code=500, detail=f"Macro context failed for {symbol}: {e}")
    if "error" in result and not result.get("macros") and not result.get("regime"):
        raise HTTPException(status_code=502, detail=result["error"])
    result["symbol_requested"] = symbol
    result["symbol_resolved"] = symbol_norm
    return result


@app.get("/api/cycles/presidential")
async def cycles_presidential(
    symbol: str = Query("^GSPC", description="Any yfinance ticker. Best for US equity indexes."),
    period: str = Query("10y", description="Default 10y for a meaningful cycle sample."),
):
    """
    Map each trading day of `symbol` to a 1-4 Presidential cycle year
    (election-cycle convention from Stovall/Yale Hirsch). Returns a phase
    summary (avg return / vol / max DD per cycle year on the available
    history), election/inauguration events within the window, and a
    sparse zone list for shaded rectangle rendering.

    For non-US-equity assets the phase shading is still useful as a
    visual anchor (Bitcoin halving happens to fall in Year 4 of most
    US cycles), but avg-return-per-year stats apply cleanly only to
    US-listed instruments.
    """
    symbol_norm = universe_normalize(symbol)
    try:
        result = await compute_presidential_phases(symbol_norm, period=period)
    except Exception as e:
        logger.error(f"cycles/presidential({symbol}) failed: {e}")
        raise HTTPException(status_code=500, detail=f"Presidential phases failed: {e}")
    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])
    result["symbol_requested"] = symbol
    result["symbol_resolved"] = symbol_norm
    return result


@app.get("/api/cycles/pattern-match")
async def cycles_pattern_match(
    symbol: str = Query("BTC-USD", description="Any yfinance ticker."),
    template_start: str = Query(..., description="ISO date — first day of the pattern to match (e.g. 2024-01-01)."),
    template_end:   str = Query(..., description="ISO date — last day of the pattern (e.g. 2024-06-30)."),
    n:    int = Query(10, ge=1, le=50, description="Number of matches to return."),
    period: str = Query("10y", description="How much history to search across. Longer = slower."),
    distance_method: str = Query("dtw", description="'dtw' (slow, accurate) or 'correlation' (fast)."),
):
    """
    Find the top-N price-history windows of `symbol` that best match a
    user-supplied template window. Pure-math DTW (Dynamic Time Warping)
    with z-scored normalised closes — works on any yfinance ticker.

    Pipeline (see cycle_analysis.find_similar_periods for full code):
      1. Z-score both template and candidate windows.
      2. Pre-rank with cheap Pearson correlation.
      3. Re-score top-250 candidates with full DTW.
      4. Return top-N matches with forward 30-day return.
    """
    symbol_norm = universe_normalize(symbol)
    try:
        result = await find_similar_periods(
            symbol_norm,
            template_start=template_start,
            template_end=template_end,
            n=n,
            period=period,
            distance_method=distance_method,
        )
    except Exception as e:
        logger.error(f"cycles/pattern-match({symbol}) failed: {e}")
        raise HTTPException(status_code=500, detail=f"Pattern match failed: {e}")
    if "error" in result and not result.get("matches"):
        raise HTTPException(status_code=400, detail=result["error"])
    result["symbol_requested"] = symbol
    result["symbol_resolved"] = symbol_norm
    return result


@app.get("/api/cycles/dominant-cycles")
async def cycles_dominant_cycles(
    symbol: str = Query("BTC-USD", description="Any yfinance ticker."),
    period: str = Query("10y", description="Default 10y for FFT resolution."),
    max_cycles: int = Query(8, ge=1, le=20, description="Number of dominant cycles to return."),
):
    """
    Spectral (FFT) decomposition of log-price to find dominant cycle
    periods in trading days. Returns labelled periods (e.g. "4.0 yr"),
    the share of total cycle power each accounts for, and a downsampled
    spectrum for UI plotting.

    Typical 'interesting' periods to cross-reference:
      * ~28 d        — Lunar cycle
      * ~252 d       — Annual seasonality
      * ~1000 d       — Kitchin inventory cycle (~3.3 yr)
      * ~1460 d      — BTC halving / presidential cycle
      * ~2300 d       — Juglar business cycle (~9.2 yr)
    """
    symbol_norm = universe_normalize(symbol)
    try:
        result = await dominant_cycles(symbol_norm, period=period, max_cycles=max_cycles)
    except Exception as e:
        logger.error(f"cycles/dominant-cycles({symbol}) failed: {e}")
        raise HTTPException(status_code=500, detail=f"Dominant cycles failed: {e}")
    if "error" in result and not result.get("cycles"):
        raise HTTPException(status_code=502, detail=result["error"])
    result["symbol_requested"] = symbol
    result["symbol_resolved"] = symbol_norm
    return result


@app.get("/api/cycles/closes")
async def cycles_closes(
    symbol: str = Query("BTC-USD", description="Any yfinance ticker."),
    period: str = Query("10y", description="Default 10y for enough monthly bars."),
    freq:   str = Query("W",   description="Downsample frequency: D (daily), W (weekly, default), M (monthly), Q (quarterly)."),
):
    """
    Return actual close prices downsampled to the chosen frequency.

    Phase 10D backing the Cycles phase ribbon with real prices instead
    of the synthetic avg-return-compounded ribbon. Used for richer
    overlay (synthetic ribbon shows the 'shape of an average cycle',
    real closes show the actual market path; the Cycles tab can layer
    both for context).
    """
    symbol_norm = universe_normalize(symbol)
    try:
        result = await closes_downsampled(symbol_norm, period=period, freq=freq)
    except Exception as e:
        logger.error(f"cycles/closes({symbol}) failed: {e}")
        raise HTTPException(status_code=500, detail=f"Closes fetch failed: {e}")
    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])
    result["symbol_requested"] = symbol
    result["symbol_resolved"] = symbol_norm
    return result


@app.get("/api/cycles/cross-correlation")
async def cycles_cross_correlation(
    symbols: str = Query(
        None,
        description=(
            "Comma-separated tickers. If omitted, defaults to the 8-asset "
            "universe: BTC-USD, ETH-USD, ^GSPC, SPY, QQQ, IWM, GC=F, TLT. "
            "Aliases are normalised (BTC→BTC-USD, SPX→^GSPC, GOLD→GC=F)."
        ),
    ),
    period:  str = Query("2y",  description="Lookback window. 2y is a sensible default for 'current regime'."),
    method:  str = Query("log_returns", description="log_returns | returns | prices."),
):
    """
    Pairwise N x N correlation matrix across multiple assets, designed
    for cross-asset cycle/diversification analysis. Differs from
    `/api/analyze/correlation` (which uses raw prices) by defaulting
    to log returns — the standard input for portfolio-risk matrices.

    Returns:
      * symbols:           resolved, normalised tickers
      * matrix:            N x N list of {row, col, value, category, strength}
      * strongest_pairs:   top-3 most positively correlated pairs
      * weakest_pairs:     top-3 least correlated (most diversifying) pairs
      * avg_correlation:   mean off-diagonal |rho|
      * errors:            per-symbol fetch failures (asset dropped)
    """
    if symbols:
        symbol_list = [s.strip() for s in symbols.split(",") if s.strip()]
    else:
        symbol_list = [
            "BTC-USD", "ETH-USD", "^GSPC", "SPY", "QQQ", "IWM", "GC=F", "TLT",
        ]
    try:
        result = await compute_cross_correlations(symbol_list, period=period, method=method)
    except Exception as e:
        logger.error(f"cycles/cross-correlation({symbol_list}) failed: {e}")
        raise HTTPException(status_code=500, detail=f"Cross-correlation failed: {e}")
    if "error" in result and not result.get("matrix"):
        raise HTTPException(status_code=400, detail=result["error"])
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
