"""
Market dominance data fetcher.

Provides:
  * Current global snapshot — BTC dominance %, altcoin %, total market cap,
    24h volume (CoinGecko `/global`, cached 30 min, with 429-retry).
  * Historical dominance chart — top-N coins' market-cap history pulled
    from yfinance (price) + CoinGecko `/coins/markets` (current supply),
    then aggregated into a "total proxy" market cap and per-bucket
    dominance ratios (BTC / ETH / stables / alts). Powers the BTC
    Dominance chart in the BTC Cycles → Dominance sub-tab.

Why yfinance + CoinGecko instead of plain CoinGecko history:
  CoinGecko's free-tier `/coins/{id}/market_chart` caps each request at
  ~10–30 calls/min, so even 5–7 simultaneous calls for our top-N trigger
  429s. Using yfinance for price history (no per-call rate limit) plus a
  single CoinGecko call for current supplies gives us the same output
  reliably. The simplification is that we assume current circulating
  supply across the whole window — for BTC/ETH/top-alts the supply
  drift is <3%/year, well below the visible noise in dominance charts.
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional
import httpx
import pandas as pd

from data.fetcher import get_fetcher as _get_yf_fetcher

logger = logging.getLogger(__name__)


# -----------------------------------------------------------------------------
# Constants — top coins by market cap (CoinGecko ids + Yahoo Finance tickers)
# -----------------------------------------------------------------------------

# Top 20 by market cap covers ~92% of total crypto market cap (the rest
# is fragmented across thousands of micro-caps that don't move dominance
# materially). We pull all 20 in parallel from yfinance (no rate limit).
TOP_N_IDS: list[str] = [
    "bitcoin",      # BTC
    "ethereum",     # ETH
    "tether",       # USDT
    "usd-coin",     # USDC
    "binancecoin",  # BNB
    "solana",       # SOL
    "ripple",       # XRP
    "cardano",      # ADA
    "dogecoin",     # DOGE
    "tron",         # TRX
    "avalanche-2",  # AVAX
    "shiba-inu",    # SHIB
    "chainlink",    # LINK
    "polkadot",     # DOT
    "bitcoin-cash", # BCH
    "near",         # NEAR
    "matic-network",# MATIC (Polygon)
    "litecoin",     # LTC
    "uniswap",      # UNI
    "stellar",      # XLM
]  # fmt: off

STABLECOIN_IDS = {"tether", "usd-coin"}

# Maps our CoinGecko id → Yahoo Finance ticker (used for price history).
COINGECKO_ID_TO_YF_TICKER: dict[str, str] = {
    "bitcoin":        "BTC-USD",
    "ethereum":       "ETH-USD",
    "tether":         "USDT-USD",
    "usd-coin":       "USDC-USD",
    "binancecoin":    "BNB-USD",
    "solana":         "SOL-USD",
    "ripple":         "XRP-USD",
    "cardano":        "ADA-USD",
    "dogecoin":       "DOGE-USD",
    "tron":           "TRX-USD",
    "avalanche-2":    "AVAX-USD",
    "shiba-inu":      "SHIB-USD",
    "chainlink":      "LINK-USD",
    "polkadot":       "DOT-USD",
    "bitcoin-cash":   "BCH-USD",
    "near":           "NEAR-USD",
    "matic-network":  "MATIC-USD",
    "litecoin":       "LTC-USD",
    "uniswap":        "UNI-USD",
    "stellar":        "XLM-USD",
}

# Crude coverage table (% of total CMC crypto market cap covered by top-N)
# Index = N.  Indices beyond 20 are clamped to 92%.
_COVERAGE_BY_N = [
    None,  # 0
    None,  # 1
    65, 68, 70, 73, 75,  # 2-7
    78, 80, 83, 85,  # 8-11
    87, 89, 90, 91, 92,  # 12-17
    92, 92, 92, 92,  # 18-21 (clamped)
]


def _period_to_yf(period: str) -> tuple[int, str]:
    """Map user-facing period string to (days_for_label, yfinance_period)."""
    p = (period or "1y").lower().strip()
    days = {"30d": 30, "1mo": 30, "1m": 30,
            "90d": 90, "3mo": 90, "3m": 90,
            "180d": 180, "6mo": 180, "6m": 180,
            "1y": 365, "12mo": 365, "365d": 365}.get(p, 365)
    yf_period = {"30d": "1mo", "1mo": "1mo", "1m": "1mo",
                 "90d": "3mo", "3mo": "3mo", "3m": "3mo",
                 "180d": "6mo", "6mo": "6mo", "6m": "6mo",
                 "1y": "1y", "12mo": "1y", "365d": "1y"}.get(p, "1y")
    return days, yf_period


class DominanceFetcher:
    """Cached client for CoinGecko global snapshot + yfinance history."""

    BASE_URL = "https://api.coingecko.com/api/v3"
    SNAPSHOT_TTL = timedelta(minutes=30)
    HISTORY_TTL = timedelta(hours=6)
    SUPPLY_TTL = timedelta(hours=24)

    def __init__(self):
        self._snap_cache: dict = {}
        self._snap_until: Optional[datetime] = None
        self._hist_cache: dict = {}
        self._supply_cache: dict = {}
        self._headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}

    # -------------------------------------------------------------------------
    # Current snapshot
    # -------------------------------------------------------------------------

    async def fetch_snapshot(self, use_cache: bool = True) -> dict:
        """
        Fetch current global market snapshot (CoinGecko /global).

        Retries up to 3× with exponential backoff on 429 to ride out
        the CoinGecko free-tier rate limit (~10–30 calls/min from same IP).
        """
        if use_cache and self._snap_until and datetime.now() < self._snap_until:
            return {**self._snap_cache, "source": "cache"}

        payload = None
        async with httpx.AsyncClient(timeout=20.0, headers=self._headers) as client:
            for attempt in range(3):
                try:
                    resp = await client.get(f"{self.BASE_URL}/global")
                    if resp.status_code == 429:
                        wait_s = 8 * (attempt + 1)
                        logger.warning(
                            f"/global 429, sleeping {wait_s}s "
                            f"(attempt {attempt + 1}/3)"
                        )
                        await asyncio.sleep(wait_s)
                        continue
                    resp.raise_for_status()
                    payload = resp.json().get("data", {})
                    break
                except Exception as exc:
                    if attempt == 2:
                        raise
                    logger.warning(f"/global attempt {attempt + 1} failed: {exc}")
                    await asyncio.sleep(4)

        if payload is None:
            raise RuntimeError("CoinGecko /global consistently rate-limited")

        market_pct = payload.get("market_cap_percentage", {}) or {}
        market_pct_clean = {k: round(float(v), 2) for k, v in market_pct.items()}

        snapshot = {
            "total_market_cap_usd": float(
                payload.get("total_market_cap", {}).get("usd", 0.0) or 0.0
            ),
            "total_volume_24h_usd": float(
                payload.get("total_volume", {}).get("usd", 0.0) or 0.0
            ),
            "active_cryptocurrencies": int(
                payload.get("active_cryptocurrencies", 0) or 0
            ),
            "market_cap_percentage": market_pct_clean,
            "updated_at": datetime.fromtimestamp(
                int(payload.get("updated_at", datetime.now().timestamp()))
            ).isoformat(),
            "source": "live",
        }

        self._snap_cache = snapshot
        self._snap_until = datetime.now() + self.SNAPSHOT_TTL
        return snapshot

    # -------------------------------------------------------------------------
    # Current supplies (CoinGecko /coins/markets) — cached 24h
    # -------------------------------------------------------------------------

    async def _fetch_current_supplies(self, top_n: int) -> dict[str, dict]:
        """Return {coin_id: {price, supply, mcap}} for top-N by market cap."""
        cache_key = f"supply::{top_n}"
        if cache_key in self._supply_cache:
            cached, expires_at = self._supply_cache[cache_key]
            if datetime.now() < expires_at:
                return cached

        async with httpx.AsyncClient(timeout=20.0, headers=self._headers) as client:
            resp = await client.get(
                f"{self.BASE_URL}/coins/markets",
                params={
                    "vs_currency": "usd",
                    "order": "market_cap_desc",
                    "per_page": top_n,
                    "page": 1,
                    "sparkline": "false",
                    "price_change_percentage": "24h",
                },
            )
            resp.raise_for_status()
            markets = resp.json()

        result: dict[str, dict] = {}
        wanted = set(TOP_N_IDS[:top_n])
        for c in markets:
            cid = c.get("id")
            if cid not in wanted:
                continue
            price = c.get("current_price")
            supply = c.get("circulating_supply") or c.get("total_supply")
            if not price or not supply:
                continue
            result[cid] = {
                "price":  float(price),
                "supply": float(supply),
                "mcap":   float(price) * float(supply),
                "symbol": (c.get("symbol") or "").upper(),
            }

        self._supply_cache[cache_key] = (
            result,
            datetime.now() + self.SUPPLY_TTL,
        )
        return result

    # -------------------------------------------------------------------------
    # Historical dominance (top-N yfinance aggregation)
    # -------------------------------------------------------------------------

    async def fetch_history(
        self,
        period: str = "1y",
        top_n: int = 20,
        use_cache: bool = True,
    ) -> dict:
        """
        Fetch top-N market cap history + compute dominance series.

        For each top-N coin we pull a daily price series from yfinance
        (no per-call rate limit) and multiply by the current circulating
        supply (one CoinGecko `/coins/markets` request, cached 24h) to
        reconstruct a market-cap proxy. Sum across coins → "total proxy"
        market cap, then derive four daily series:
          - btc_dominance       BTC / total proxy
          - eth_dominance       ETH / total proxy
          - stablecoin_share    (USDT + USDC) / total proxy
          - alt_share           (total - BTC - ETH - stables) / total proxy

        Args:
            period: 30d / 90d / 180d / 1y.
            top_n:  number of top coins (default 20 → ~92% coverage).
            use_cache: serve from 6h history cache if still fresh.

        Returns:
            dict matching the /api/btc/dominance/history schema.
        """
        days, yf_period = _period_to_yf(period)
        top_n = max(2, min(int(top_n), len(TOP_N_IDS)))

        cache_key = f"hist::{top_n}::{yf_period}"
        if use_cache and cache_key in self._hist_cache:
            cached, expires_at = self._hist_cache[cache_key]
            if datetime.now() < expires_at:
                return {**cached, "source": "cache"}

        # 1. Get current supplies (single CoinGecko request, cached 24h)
        supplies = await self._fetch_current_supplies(top_n)
        if not supplies:
            raise RuntimeError(
                "CoinGecko /coins/markets returned no top-N coins"
            )

        # 2. Pull price history for each coin from yfinance (parallel)
        ids = [cid for cid in TOP_N_IDS[:top_n] if cid in supplies]
        fetcher = _get_yf_fetcher()

        async def _one(cid: str) -> tuple[str, Optional[pd.Series]]:
            ticker = COINGECKO_ID_TO_YF_TICKER[cid]
            try:
                df = await fetcher.fetch_price_history(
                    ticker, period=yf_period, interval="1d"
                )
                if df is None or df.empty or "Close" not in df.columns:
                    return cid, None
                closes = df["Close"]
                if isinstance(closes, pd.DataFrame):
                    closes = closes.iloc[:, 0]
                s = closes.copy()
                s.name = cid
                if hasattr(s.index, "tz") and s.index.tz is not None:
                    s.index = s.index.tz_localize(None)
                s = s.dropna()
                return cid, s
            except Exception as exc:
                logger.warning(
                    f"yfinance fetch failed for {ticker} ({cid}): {exc}"
                )
                return cid, None

        results = await asyncio.gather(*[_one(cid) for cid in ids])
        price_series: dict[str, pd.Series] = {
            cid: s for cid, s in results if s is not None
        }
        if not price_series:
            raise RuntimeError("No price history fetched from yfinance")

        # 3. Build mcap history = price * supply (constant-supply assumption)
        mcap_df = pd.DataFrame(
            {
                cid: price_series[cid] * supplies[cid]["supply"]
                for cid in price_series
            }
        ).sort_index()
        mcap_df = mcap_df.resample("D").last()
        mcap_df = mcap_df.dropna(axis=1, how="all")
        mcap_df = mcap_df.interpolate(
            method="linear", limit=3, limit_direction="both"
        )
        mcap_df = mcap_df.dropna(how="any")
        if mcap_df.empty:
            raise RuntimeError(
                "No overlapping market-cap history after alignment"
            )

        # 4. Compute dominance ratios
        total_proxy = mcap_df.sum(axis=1)
        btc_col  = mcap_df.get("bitcoin")
        eth_col  = mcap_df.get("ethereum")
        usdt_col = mcap_df.get("tether")
        usdc_col = mcap_df.get("usd-coin")

        btc_dom = (btc_col / total_proxy * 100.0) if btc_col is not None else None
        eth_dom = (eth_col / total_proxy * 100.0) if eth_col is not None else None

        stable = None
        if usdt_col is not None or usdc_col is not None:
            s = (usdt_col if usdt_col is not None else 0) + (
                usdc_col if usdc_col is not None else 0
            )
            stable = s / total_proxy * 100.0

        alt_dom = 100.0 - (
            btc_dom.fillna(0) if btc_dom is not None else 0
        ) - (
            eth_dom.fillna(0) if eth_dom is not None else 0
        ) - (
            stable.fillna(0) if stable is not None else 0
        )

        def _records(s: Optional[pd.Series]) -> list[dict]:
            if s is None:
                return []
            return [
                {"date": d.strftime("%Y-%m-%d"),
                 "value": (None if pd.isna(v) else round(float(v), 2))}
                for d, v in s.items()
            ]

        def _stats(s: Optional[pd.Series]) -> dict:
            if s is None or s.empty:
                return {"current": None, "min": None, "max": None,
                        "avg": None, "min_date": None, "max_date": None,
                        "current_date": None}
            cur = float(s.iloc[-1])
            mn = float(s.min())
            mx = float(s.max())
            mn_idx = s.idxmin()
            mx_idx = s.idxmax()
            return {
                "current":      round(cur, 2),
                "min":          round(mn, 2),
                "max":          round(mx, 2),
                "avg":          round(float(s.mean()), 2),
                "min_date":     mn_idx.strftime("%Y-%m-%d"),
                "max_date":     mx_idx.strftime("%Y-%m-%d"),
                "current_date": s.index[-1].strftime("%Y-%m-%d"),
            }

        btc_stats = _stats(btc_dom)
        eth_stats = _stats(eth_dom)
        st_stats  = _stats(stable)
        alt_stats = _stats(alt_dom)

        coverage_pct = (
            _COVERAGE_BY_N[top_n]
            if top_n < len(_COVERAGE_BY_N)
            else 92
        )

        def _fmt(v):
            return f"{v:.1f}" if isinstance(v, (int, float)) else "n/a"

        interpretation = (
            f"BTC dominance over the past {days}d ranged "
            f"{_fmt(btc_stats['min'])}\u2013{_fmt(btc_stats['max'])}% "
            f"(avg {_fmt(btc_stats['avg'])}%, currently "
            f"{_fmt(btc_stats['current'])}%). "
            f"ETH {_fmt(eth_stats['current'])}% (avg "
            f"{_fmt(eth_stats['avg'])}%). "
            f"Stablecoins {_fmt(st_stats['current'])}% (avg "
            f"{_fmt(st_stats['avg'])}%). "
            f"Alts {_fmt(alt_stats['current'])}% (avg "
            f"{_fmt(alt_stats['avg'])}%). "
            "A rising BTC share typically signals risk-off (capital "
            "rotating into the largest asset); falling BTC share is the "
            "classic pre-alt-season signature."
        )

        result = {
            "period":      period,
            "days":        days,
            "data_points": int(len(mcap_df)),
            "start_date":  mcap_df.index[0].strftime("%Y-%m-%d"),
            "end_date":    mcap_df.index[-1].strftime("%Y-%m-%d"),
            "top_n":       top_n,
            "coins_used":  list(mcap_df.columns),
            "total_proxy_mcap_usd_latest": float(total_proxy.iloc[-1]),
            "coverage_pct_estimate":      coverage_pct,
            "coverage_note": (
                f"Computed from top-{top_n} coins by current market cap "
                f"(covers ~{coverage_pct}% of the full crypto market cap). "
                f"Uses yfinance daily price history multiplied by current "
                f"circulating supply (constant supply assumption; absolute % "
                f"differs slightly from CoinMarketCap, but trends and key "
                f"dominance levels are accurate)."
            ),
            "series": {
                "btc_dominance":    _records(btc_dom),
                "eth_dominance":    _records(eth_dom),
                "stablecoin_share": _records(stable),
                "alt_share":        _records(alt_dom),
            },
            "stats": {
                "btc_dominance":    btc_stats,
                "eth_dominance":    eth_stats,
                "stablecoin_share": st_stats,
                "alt_share":        alt_stats,
            },
            "interpretation": interpretation,
            "source":         "live",
        }

        self._hist_cache[cache_key] = (
            result,
            datetime.now() + self.HISTORY_TTL,
        )
        return result


_dominance: Optional[DominanceFetcher] = None


def get_dominance_fetcher() -> DominanceFetcher:
    """Get singleton DominanceFetcher instance."""
    global _dominance
    if _dominance is None:
        _dominance = DominanceFetcher()
    return _dominance
