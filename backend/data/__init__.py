"""
Data Package
"""
from .fetcher import DataFetcher, get_fetcher, DEFAULT_ASSETS, FRED_INDICATORS
from .database import (
    init_database,
    save_price_data,
    get_price_data,
    save_metric,
    get_cached_metric,
    save_macro_data,
    get_macro_data,
    register_asset,
    get_assets,
    DATABASE_PATH
)

__all__ = [
    "DataFetcher",
    "get_fetcher",
    "DEFAULT_ASSETS",
    "FRED_INDICATORS",
    "init_database",
    "save_price_data",
    "get_price_data",
    "save_metric",
    "get_cached_metric",
    "save_macro_data",
    "get_macro_data",
    "register_asset",
    "get_assets",
    "DATABASE_PATH",
]
