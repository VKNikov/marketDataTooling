"""
On-chain data fetchers — free public APIs only (no API key required).

Sources:
  - Blockchain.com public charts:
        https://api.blockchain.info/charts/{name}?timespan={span}&format=json
        Endpoints used: hash-rate, difficulty, miners-revenue, market-cap
  - Mempool.space:
        https://mempool.space/api/blocks/tip/height      (current block height)
        https://mempool.space/api/v1/difficulty-adjustment
  - Alternative.me Fear & Greed Index:
        https://api.alternative.me/fng/?limit={n}&format=json
"""
import logging
from datetime import datetime, timedelta
from io import StringIO
from typing import Optional
import asyncio

import httpx
import pandas as pd

logger = logging.getLogger(__name__)

# Endpoints / units per series so we have a single source of truth for metadata
SERIES_META: dict[str, dict] = {
    "hash-rate":      {"name": "Hash Rate",       "unit": "TH/s",   "format_unit": lambda v: f"{v:,.0f} TH/s"  if v is not None else "N/A"},
    "difficulty":     {"name": "Difficulty",      "unit": "block difficulty", "format_unit": lambda v: f"{v/1e12:,.2f} T" if v is not None else "N/A"},
    "miners-revenue": {"name": "Miners Revenue",  "unit": "USD",    "format_unit": lambda v: f"${v/1e6:,.2f}M" if v is not None else "N/A"},
    "market-cap":     {"name": "Market Cap",      "unit": "USD",    "format_unit": lambda v: f"${v/1e9:,.2f}B" if v is not None else "N/A"},
}

_TS_MAP = {
    "1y":   "1year",
    "2y":   "2years",
    "3y":   "3years",
    "5y":   "5years",
    "max":  "all",
}


class OnChainFetcher:
    """
    Async-friendly in-memory cached fetcher for on-chain and sentiment data.

    Caches each (source, params) tuple for an hour; sentiment is typically
    refreshed once a day by the upstream so 1h is fine.
    """

    BASE_BC = "https://api.blockchain.info"
    BASE_FNG = "https://api.alternative.me"
    BASE_MEMPOOL = "https://mempool.space"

    def __init__(self):
        # cache_value, cache_until
        self._cache: dict[tuple, tuple] = {}

    def _get(self, key: tuple):
        if key in self._cache:
            value, until = self._cache[key]
            if datetime.now() < until:
                return value
        return None

    def _set(self, key: tuple, value):
        # 1-hour TTL for everything (long enough to avoid hammering APIs)
        self._cache[key] = (value, datetime.now() + timedelta(hours=1))

    # ------------------------------------------------------------------ #
    # Blockchain.com charts
    # ------------------------------------------------------------------ #
    async def fetch_chain_chart(
        self,
        metric: str,
        timespan: str = "5years",
    ) -> pd.DataFrame:
        """
        Fetch a Blockchain.com chart series and return a DataFrame with a
        DatetimeIndex. Supports: hash-rate, difficulty, miners-revenue,
        market-cap.
        """
        if metric not in SERIES_META:
            raise ValueError(
                f"Unknown chain metric '{metric}'. "
                f"Supported: {list(SERIES_META.keys())}"
            )

        cache_key = ("chain", metric, timespan)
        cached = self._get(cache_key)
        if cached is not None:
            return cached

        url = f"{self.BASE_BC}/charts/{metric}?timespan={timespan}&format=json"

        async with httpx.AsyncClient(timeout=30.0, headers={"User-Agent": "Mozilla/5.0"}) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            payload = resp.json()

        values = payload.get("values") or []
        if not values:
            logger.warning("Blockchain.com returned no values for %s", metric)
            return pd.DataFrame(columns=["date", metric]).set_index("date")

        # Blockchain.com returns [{"x": unix_ts, "y": value}, ...]
        records = [{"date": pd.to_datetime(v["x"], unit="s", utc=True),
                    metric: float(v["y"])} for v in values]
        df = pd.DataFrame(records).set_index("date").sort_index()
        # Strip UTC for plain dates — easier for chart labels
        df.index = df.index.tz_localize(None)
        df.index.name = "date"

        self._set(cache_key, df)
        return df

    # ------------------------------------------------------------------ #
    # Mempool.space
    # ------------------------------------------------------------------ #
    async def fetch_block_height(self) -> int:
        """Current tip block height (mempool.space)."""
        cache_key = ("mempool", "tip_height")
        cached = self._get(cache_key)
        if cached is not None:
            return cached

        url = f"{self.BASE_MEMPOOL}/api/blocks/tip/height"
        async with httpx.AsyncClient(timeout=15.0, headers={"User-Agent": "Mozilla/5.0"}) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            height = int(resp.text.strip())

        # 5-min cache — tip changes every ~10 min
        self._cache[cache_key] = (height, datetime.now() + timedelta(minutes=5))
        return height

    # ------------------------------------------------------------------ #
    # Alternative.me Fear & Greed Index
    # ------------------------------------------------------------------ #
    async def fetch_fear_and_greed(self, limit: int = 730) -> pd.DataFrame:
        """
        Fetch historical Fear & Greed values. Returns DataFrame with columns
        ['value', 'classification'] indexed by date (datetime). 'value' is int
        0..100 (0=Extreme Fear, 100=Extreme Greed).
        """
        cache_key = ("fng", limit)
        cached = self._get(cache_key)
        if cached is not None:
            return cached

        url = f"{self.BASE_FNG}/fng/?limit={limit}&format=json"
        async with httpx.AsyncClient(timeout=15.0, headers={"User-Agent": "Mozilla/5.0"}) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            payload = resp.json()

        items = payload.get("data") or []
        if not items:
            return pd.DataFrame(columns=["value", "classification"]).set_index(pd.Index([], name="date"))

        records = []
        for item in items:
            try:
                ts = int(item["timestamp"])
                val = int(item["value"])
                cls = item["value_classification"]
                records.append({
                    "date": pd.to_datetime(ts, unit="s"),
                    "value": val,
                    "classification": cls,
                })
            except (KeyError, ValueError, TypeError):
                continue

        df = pd.DataFrame(records).set_index("date").sort_index()
        df.index = df.index.tz_localize(None)
        df.index.name = "date"

        self._set(cache_key, df)
        return df

    # ------------------------------------------------------------------ #
    # Convenience helpers
    # ------------------------------------------------------------------ #
    async def fetch_full_snapshot(self, timespan: str = "5years") -> dict[str, pd.DataFrame]:
        """
        Fetch hash-rate + difficulty + miners-revenue together (most common
        trio for the Network Health UI). Returned as a dict keyed by metric.
        """
        results: dict[str, pd.DataFrame] = {}
        for metric in ("hash-rate", "difficulty", "miners-revenue"):
            try:
                results[metric] = await self.fetch_chain_chart(metric, timespan=timespan)
            except Exception as e:
                logger.error("Failed to fetch %s: %s", metric, e)
                results[metric] = pd.DataFrame(columns=["date", metric]).set_index("date")
        return results


_onchain: Optional[OnChainFetcher] = None


def get_onchain_fetcher() -> OnChainFetcher:
    """Get singleton OnChainFetcher instance."""
    global _onchain
    if _onchain is None:
        _onchain = OnChainFetcher()
    return _onchain
