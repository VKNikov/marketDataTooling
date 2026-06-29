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
    interpret_correlation,
    get_correlation_insights,
    simulate_dca,
    interpret_dca_result,
    backtest_portfolio,
    interpret_backtest_result,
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
        
        var_bands = calculate_var_bands(close_prices)
        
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
                "var_95": float(var_bands["var_95"]["value"]),
                "var_95_pct": float(var_bands["var_95"]["pct"]),
                "cvar_95": float(calculate_cvar(close_prices, 0.95)["cvar"]),
                "var_99": float(var_bands["var_99"]["value"]),
                "var_99_pct": float(var_bands["var_99"]["pct"]),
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
        df = await fetcher.fetch_price_history(symbol, period=period)
        
        if df.empty:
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
    
    var_bands = calculate_var_bands(df["Close"])
    cvar = calculate_cvar(df["Close"], 0.95)
    
    return {
        "symbol": symbol,
        "var_95": float(var_bands["var_95"]["value"]),
        "var_95_pct": float(var_bands["var_95"]["pct"]),
        "cvar_95": float(cvar["cvar"]),
        "cvar_95_pct": float(cvar["cvar_pct"]),
        "var_99": float(var_bands["var_99"]["value"]),
        "var_99_pct": float(var_bands["var_99"]["pct"]),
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
            var_bands = calculate_var_bands(close)
            
            results.append({
                "symbol": symbol,
                "latest_price": float(close.iloc[-1]),
                "volatility": float(vol),
                "volatility_pct": float(vol * 100),
                "sharpe_ratio": float(sharpe),
                "max_drawdown": float(dd_info["max_drawdown"]),
                "max_drawdown_pct": float(dd_info["max_drawdown_pct"]),
                "var_95": float(var_bands["var_95"]["value"]),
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
        corr = calculate_correlation_matrix(price_data)
        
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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
