"""
Data fetcher for Yahoo Finance and FRED macro indicators.
"""
import logging
import yfinance as yf
import pandas as pd
import httpx
from datetime import datetime, timedelta
from typing import Optional
import asyncio

logger = logging.getLogger(__name__)

# Default assets to track
DEFAULT_ASSETS = [
    "BTC-USD",
    "ETH-USD",
    "SPY",      # S&P 500 ETF
    "QQQ",      # Nasdaq ETF
    "DXY",      # US Dollar Index
    "GLD",      # Gold ETF
    "TLT",      # 20+ Year Treasury Bond
    "EURUSD=X", # Euro/Dollar
]

# FRED indicators mapping
FRED_INDICATORS = {
    "CPI": "CPIAUCSL",           # Consumer Price Index
    "FEDFUNDS": "FEDFUNDS",      # Federal Funds Rate
    "GDP": "GDP",                # Real GDP
    "DXY_FRED": "DTWEXBGS",      # Trade Weighted USD Index
    "10Y_YIELD": "DGS10",        # 10-Year Treasury Yield
    "2Y_YIELD": "DGS2",          # 2-Year Treasury Yield
    "UNEMPLOYMENT": "UNRATE",    # Unemployment Rate
    "NCBEILQ027S": "NCBEILQ027S",  # Nonfinancial Corporate Business Equity Asset (USD Billions) — Buffett Indicator numerator
    "BOGZ1LM102090005Q": "BOGZ1LM102090005Q",  # Nonfinancial Corporate Business; Net Worth, Market Value Levels (USD Millions) — Tobin's Q denominator (replaced retired NCBINDFUNDRESEQ027S in Session 37)
    "SP500": "SP500",            # S&P 500 close (daily) — for Shiller CAPE & Trailing PE
    "A053RC1Q027SBEA": "A053RC1Q027SBEA",  # Real Corporate Profits (BEA quarterly, USD Billions) — Shiller CAPE/Trailing PE denominator
}


class DataFetcher:
    """Handles fetching and caching of market and macro data."""

    def __init__(self):
        self._cache = {}
        self._cache_expiry = {}

    def _fetch_sync(self, symbol: str, period: str, interval: str) -> pd.DataFrame:
        """Synchronous yfinance call (runs in thread pool)."""
        logger.info(f"Fetching {symbol} (period={period}, interval={interval})...")
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period, interval=interval, auto_adjust=False)
            logger.info(f"Got {len(df)} rows for {symbol}")
            return df
        except Exception as e:
            logger.error(f"yfinance error for {symbol}: {type(e).__name__}: {e}")
            raise

    async def fetch_price_history(
        self,
        symbol: str,
        period: str = "2y",
        interval: str = "1d"
    ) -> pd.DataFrame:
        """
        Fetch historical price data from Yahoo Finance.

        Args:
            symbol: Ticker symbol (e.g., 'BTC-USD', 'SPY')
            period: Data period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
            interval: Data interval (1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo)

        Returns:
            DataFrame with OHLCV data
        """
        cache_key = f"price_{symbol}_{period}_{interval}"

        # Check cache (valid for 15 minutes)
        if cache_key in self._cache:
            if symbol in self._cache_expiry:
                if datetime.now() < self._cache_expiry[symbol]:
                    return self._cache[cache_key]

        # Fetch from yfinance in a thread (don't block event loop)
        df = await asyncio.to_thread(self._fetch_sync, symbol, period, interval)

        if df.empty:
            logger.warning(f"Empty DataFrame returned for {symbol}")
            raise ValueError(f"No data found for symbol: {symbol}")

        # Cache the result
        self._cache[cache_key] = df
        self._cache_expiry[symbol] = datetime.now() + timedelta(minutes=15)

        return df

    async def fetch_multiple(
        self,
        symbols: list[str],
        period: str = "2y",
        interval: str = "1d"
    ) -> dict[str, pd.DataFrame]:
        """Fetch historical data for multiple symbols."""
        results = {}
        for symbol in symbols:
            try:
                df = await self.fetch_price_history(symbol, period, interval)
                results[symbol] = df
            except Exception as e:
                print(f"Error fetching {symbol}: {e}")
                results[symbol] = pd.DataFrame()
        return results

    async def fetch_fred_data(
        self,
        indicator: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Fetch macro indicator from FRED API.

        Note: FRED API requires a free API key for full access.
        This uses the public endpoint without key (limited).
        For production, get a free key from https://fred.stlouisfed.org/docs/api/api_key.html
        """
        if indicator not in FRED_INDICATORS:
            raise ValueError(f"Unknown indicator: {indicator}. Available: {list(FRED_INDICATORS.keys())}")

        fred_code = FRED_INDICATORS[indicator]

        # Build URL (public FRED endpoint)
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={fred_code}"

        if start_date:
            url += f"&cosd={start_date}"
        if end_date:
            url += f"&coed={end_date}"

        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=30.0)
            response.raise_for_status()

            # FRED CSVs can have either 'DATE' or 'observation_date' as the date column
            from io import StringIO
            text = response.text
            first_line = text.split("\n", 1)[0]
            date_col = "observation_date" if "observation_date" in first_line else "DATE"

            df = pd.read_csv(
                StringIO(text),
                parse_dates=[date_col],
                index_col=date_col,
            )
            df.columns = [indicator]
            df.index.name = "date"

            return df

    async def fetch_all_macro(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> dict[str, pd.DataFrame]:
        """Fetch all available macro indicators."""
        results = {}
        for indicator in FRED_INDICATORS.keys():
            try:
                df = await self.fetch_fred_data(indicator, start_date, end_date)
                results[indicator] = df
            except Exception as e:
                print(f"Error fetching FRED indicator {indicator}: {e}")
                results[indicator] = pd.DataFrame()
        return results


# Singleton instance
_fetcher: Optional[DataFetcher] = None

def get_fetcher() -> DataFetcher:
    """Get or create the singleton DataFetcher instance."""
    global _fetcher
    if _fetcher is None:
        _fetcher = DataFetcher()
    return _fetcher
