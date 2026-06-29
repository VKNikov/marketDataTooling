"""
SQLite database for storing prices and computed metrics.
"""
import aiosqlite
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import Optional
import json

DATABASE_PATH = Path(__file__).parent.parent / "data" / "market_data.db"


async def init_database():
    """Initialize the SQLite database with required tables."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # Prices table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                date DATE NOT NULL,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume REAL,
                adjusted_close REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(symbol, date)
            )
        """)
        
        # Macro indicators table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS macro_indicators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                indicator TEXT NOT NULL,
                date DATE NOT NULL,
                value REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(indicator, date)
            )
        """)
        
        # Metrics cache table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS metrics_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                metric_name TEXT NOT NULL,
                period_days INTEGER,
                value REAL NOT NULL,
                calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(symbol, metric_name, period_days)
            )
        """)
        
        # Asset metadata table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT UNIQUE NOT NULL,
                name TEXT,
                asset_type TEXT,  -- 'crypto', 'stock', 'etf', 'index', 'forex', 'commodity'
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes for faster lookups
        await db.execute("CREATE INDEX IF NOT EXISTS idx_prices_symbol_date ON prices(symbol, date)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_macro_date ON macro_indicators(indicator, date)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_metrics_lookup ON metrics_cache(symbol, metric_name, period_days)")
        
        await db.commit()
        
        print(f"Database initialized at {DATABASE_PATH}")


async def save_price_data(symbol: str, df: pd.DataFrame):
    """Save price data to database."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        for date, row in df.iterrows():
            await db.execute("""
                INSERT OR REPLACE INTO prices 
                (symbol, date, open, high, low, close, volume, adjusted_close)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                symbol,
                date.strftime('%Y-%m-%d') if hasattr(date, 'strftime') else str(date),
                row.get('Open'),
                row.get('High'),
                row.get('Low'),
                row.get('Close'),
                row.get('Volume'),
                row.get('Adj Close')
            ))
        await db.commit()


async def get_price_data(
    symbol: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: Optional[int] = None
) -> pd.DataFrame:
    """Retrieve price data from database."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        query = "SELECT date, open, high, low, close, volume, adjusted_close FROM prices WHERE symbol = ?"
        params = [symbol]
        
        if start_date:
            query += " AND date >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND date <= ?"
            params.append(end_date)
        
        query += " ORDER BY date ASC"
        
        if limit:
            query += f" LIMIT {limit}"
        
        async with db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            columns = ["date", "open", "high", "low", "close", "volume", "adjusted_close"]
            return pd.DataFrame(rows, columns=columns)


async def save_metric(
    symbol: str,
    metric_name: str,
    period_days: int,
    value: float
):
    """Cache a computed metric."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            INSERT OR REPLACE INTO metrics_cache (symbol, metric_name, period_days, value, calculated_at)
            VALUES (?, ?, ?, ?, ?)
        """, (symbol, metric_name, period_days, value, datetime.now().isoformat()))
        await db.commit()


async def get_cached_metric(
    symbol: str,
    metric_name: str,
    period_days: int
) -> Optional[float]:
    """Retrieve cached metric if fresh (within 15 minutes)."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("""
            SELECT value, calculated_at FROM metrics_cache 
            WHERE symbol = ? AND metric_name = ? AND period_days = ?
        """, (symbol, metric_name, period_days)) as cursor:
            row = await cursor.fetchone()
            if row:
                # Check if less than 15 minutes old
                calc_time = datetime.fromisoformat(row[1])
                if (datetime.now() - calc_time).total_seconds() < 900:
                    return row[0]
            return None


async def save_macro_data(indicator: str, df: pd.DataFrame):
    """Save macro indicator data to database."""
    import math
    async with aiosqlite.connect(DATABASE_PATH) as db:
        for date, row in df.iterrows():
            if len(row) == 0:
                continue
            value = row.iloc[0]
            # FRED uses '.' or empty string for missing values — skip these rows
            if value is None:
                continue
            try:
                value_float = float(value)
            except (ValueError, TypeError):
                continue
            # NaN/inf can't be stored in NOT NULL columns
            if math.isnan(value_float) or math.isinf(value_float):
                continue
            await db.execute("""
                INSERT OR REPLACE INTO macro_indicators (indicator, date, value)
                VALUES (?, ?, ?)
            """, (
                indicator,
                date.strftime('%Y-%m-%d') if hasattr(date, 'strftime') else str(date),
                value_float,
            ))
        await db.commit()


async def get_macro_data(
    indicator: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> pd.DataFrame:
    """
    Retrieve macro indicator data.

    Returns a DataFrame with:
      - DatetimeIndex named 'date' (consistent with DataFetcher.fetch_fred_data output)
      - Single 'value' column

    Callers that need the value column renamed (e.g. for a specific indicator)
    should rename it themselves.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        query = "SELECT date, value FROM macro_indicators WHERE indicator = ?"
        params = [indicator]

        if start_date:
            query += " AND date >= ?"
            params.append(start_date)

        if end_date:
            query += " AND date <= ?"
            params.append(end_date)

        query += " ORDER BY date ASC"

        async with db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            df = pd.DataFrame(rows, columns=["date", "value"])

        if df.empty:
            return df

        # Parse date and set as index — matches what fetcher.fetch_fred_data returns
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date"])
        df = df.set_index("date")
        df.index.name = "date"
        df = df.sort_index()
        return df


async def register_asset(symbol: str, name: str, asset_type: str):
    """Register a new asset in the database."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            INSERT OR IGNORE INTO assets (symbol, name, asset_type)
            VALUES (?, ?, ?)
        """, (symbol, name, asset_type))
        await db.commit()


async def get_assets() -> list[dict]:
    """Get all registered assets."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT symbol, name, asset_type, is_active FROM assets WHERE is_active = 1") as cursor:
            rows = await cursor.fetchall()
            return [
                {"symbol": r[0], "name": r[1], "asset_type": r[2], "is_active": bool(r[3])}
                for r in rows
            ]
