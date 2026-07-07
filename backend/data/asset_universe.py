"""
Asset universe for the multi-asset Cycle Analyzer (Phase 10).

Each entry has:
  * ticker        — yfinance-compatible symbol
  * name          — display label
  * asset_class   — crypto | equity_etf | equity_index | commodity | bond_etf
  * sub_features  — list of which cycle sub-tabs make sense for this asset
                     (presidential and dominant_cycles are always available)

Pre-defined assets use long, reliable yfinance histories. Users can also
type a free-form ticker via the asset picker — yfinance validates it
on the fly. DXY is intentionally excluded: it has no long OHLC history
on yfinance (current ticker is `DX=F` but it returns <365d of daily data).
We get DXY from FRED `DTWEXBGS` for the macro overlay instead.
"""

from typing import TypedDict


class AssetDef(TypedDict):
    ticker: str
    name: str
    asset_class: str
    sub_features: list[str]


ASSET_UNIVERSE: list[AssetDef] = [
    # Crypto --------------------------------------------------------------
    {
        "ticker":   "BTC-USD",
        "name":     "Bitcoin",
        "asset_class": "crypto",
        "sub_features": ["presidential", "dominant_cycles", "macro"],
    },
    {
        "ticker":   "ETH-USD",
        "name":     "Ethereum",
        "asset_class": "crypto",
        "sub_features": ["dominant_cycles", "macro"],
    },
    # US equity indexes ----------------------------------------------------
    {
        "ticker":   "^GSPC",
        "name":     "S&P 500 Index",
        "asset_class": "equity_index",
        "sub_features": ["presidential", "dominant_cycles", "macro"],
    },
    {
        "ticker":   "SPY",
        "name":     "S&P 500 ETF",
        "asset_class": "equity_etf",
        "sub_features": ["presidential", "dominant_cycles", "macro"],
    },
    {
        "ticker":   "QQQ",
        "name":     "Nasdaq 100 ETF",
        "asset_class": "equity_etf",
        "sub_features": ["presidential", "dominant_cycles", "macro"],
    },
    {
        "ticker":   "IWM",
        "name":     "Russell 2000 ETF",
        "asset_class": "equity_etf",
        "sub_features": ["presidential", "dominant_cycles", "macro"],
    },
    # Commodities ----------------------------------------------------------
    {
        "ticker":   "GC=F",
        "name":     "Gold (COMEX Futures)",
        "asset_class": "commodity",
        "sub_features": ["dominant_cycles", "macro"],
    },
    # Bonds ----------------------------------------------------------------
    {
        "ticker":   "TLT",
        "name":     "20+ Year Treasury ETF",
        "asset_class": "bond_etf",
        "sub_features": ["dominant_cycles", "macro"],
    },
]


_BY_TICKER: dict[str, AssetDef] = {a["ticker"].upper(): a for a in ASSET_UNIVERSE}


def is_supported_ticker(ticker: str) -> bool:
    """Cheap check — does the ticker match a predefined universe entry?
    A free-form yfinance ticker is still allowed (returns False means
    'unknown — try yfinance directly')."""
    return ticker.upper() in _BY_TICKER


def lookup(ticker: str) -> AssetDef | None:
    """Return the AssetDef for a known ticker, or None if custom."""
    return _BY_TICKER.get(ticker.upper())


def normalize(ticker: str) -> str:
    """Map common user-friendly aliases to canonical yfinance tickers.

    Examples:
        'BTC'      -> 'BTC-USD'
        'BITCOIN'  -> 'BTC-USD'
        'SPX'      -> '^GSPC'
        'GOLD'     -> 'GC=F'
        'DXY'      -> 'DX=F'   (will fail at yfinance; user can try)
    """
    t = ticker.strip().upper()
    aliases = {
        "BTC":       "BTC-USD",
        "BITCOIN":   "BTC-USD",
        "XBT":       "BTC-USD",
        "ETH":       "ETH-USD",
        "ETHEREUM":  "ETH-USD",
        "SPX":       "^GSPC",
        "SP500":     "^GSPC",
        "S&P500":    "^GSPC",
        "S&P 500":   "^GSPC",
        "GOLD":      "GC=F",
        "XAU":       "GC=F",
        "GC":        "GC=F",
        "DXY":       "DX=F",
        "UST10Y":    "^TNX",
    }
    return aliases.get(t, t)


def list_assets() -> list[dict]:
    """Public payload — extra filtering so we don't leak the alias map."""
    return [
        {"ticker": a["ticker"], "name": a["name"],
         "asset_class": a["asset_class"], "sub_features": a["sub_features"]}
        for a in ASSET_UNIVERSE
    ]


# Friendly display for asset_class
ASSET_CLASS_LABEL = {
    "crypto":        "Crypto",
    "equity_index":  "Equity Index",
    "equity_etf":    "Equity ETF",
    "commodity":     "Commodity",
    "bond_etf":      "Bond ETF",
    "fx":            "FX",
}
