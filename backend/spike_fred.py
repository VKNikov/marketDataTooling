"""Spike: probe FRED for WILL5000IND and related series."""
import asyncio
import sys

# Make sure backend package is importable
sys.path.insert(0, r"C:\Users\Vassil\.openclaw\workspace\projects\crypto-risk-dashboard\backend")

from data.fetcher import get_fetcher
from data import save_macro_data, get_macro_data


async def main():
    fetcher = get_fetcher()
    # Try multiple FRED series that could provide total US equity market cap
    for code in (
        "WILL5000IND",          # Wilshire 5000 Full Cap Index (likely retired)
        "WILL5000PR",           # Wilshire 5000 Price Index
        "WILL5000IND",          # alt
        "SP500",                # S&P 500 index
        "NCBEILQ027S",          # Nonfinancial corp equity market value
        "BOGZ1FL073260003Q",    # Wilshire 5000 market cap from Z.1
        "BOGZ1LM073260003Q",    # Same series, level, monthly (may not exist)
        "DDFNNUSQ027S",         # Total nonfarm nonfinancial corp equity market value
        "MKT_NYSE_MKTCAP",      # NYSE total mcap
        "WILL5000INDFC",        # Wilshire 5000 full cap (alternative)
        "SP500_MKTCAP",         # S&P 500 market cap (sometimes)
        "VIXCLS",               # sanity check VIX still works
    ):
        print(f"=== {code} ===")
        # Temporarily add to FRED_INDICATORS so the fetch works
        from data.fetcher import FRED_INDICATORS
        FRED_INDICATORS[code] = code
        try:
            df = await fetcher.fetch_fred_data(code)
            print(f"  rows={len(df)}, cols={list(df.columns)}")
            if len(df):
                print(f"  range={df.index[0]} .. {df.index[-1]}")
                last = df.iloc[-1].to_dict()
                print(f"  latest={last}")
                await save_macro_data(code, df)
                print(f"  saved {code} to DB")
        except Exception as e:
            print(f"  ERR: {type(e).__name__}: {str(e)[:120]}")
        print()

    g = await get_macro_data("GDP")
    if g is not None and len(g):
        print(f"GDP rows={len(g)}, latest={g.iloc[-1].to_dict()}")


asyncio.run(main())