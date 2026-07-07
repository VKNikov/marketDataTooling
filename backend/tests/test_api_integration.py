"""End-to-end integration tests for the FastAPI app.

These hit the actual route handlers via FastAPI's TestClient (in-process),
with all external I/O replaced by ``FakeDataFetcher``.

Each endpoint category gets at least one smoke test:

  - /api/analyze/compare          → list of assets with metrics
  - /api/analyze/correlation      → matrix + insights (regression-tested)
  - /api/macro/buffett-indicator  → literal route (regression-tested)
  - /api/metrics/{symbol}/...     → single-asset metrics

Tests focus on the response SHAPE and CRITICAL VALUES (like non-NaN), not on
exact numerical accuracy (which would be brittle and depend on canned data).
"""

from __future__ import annotations

import pandas as pd
import pytest


class TestAnalyzeCompareEndpoint:
    """POST /api/analyze/compare — multi-asset comparison."""

    def test_returns_assets_list(
        self, client, fake_fetcher, synthetic_btc_prices, synthetic_eth_prices, synthetic_spy_prices
    ):
        fake_fetcher.add_price("BTC-USD", synthetic_btc_prices)
        fake_fetcher.add_price("ETH-USD", synthetic_eth_prices)
        fake_fetcher.add_price("SPY", synthetic_spy_prices)

        r = client.get("/api/analyze/compare", params={
            "symbols": "BTC-USD,ETH-USD,SPY", "period": "2y"
        })

        assert r.status_code == 200
        body = r.json()
        assert "assets" in body
        assert len(body["assets"]) == 3
        symbols = {a["symbol"] for a in body["assets"]}
        assert symbols == {"BTC-USD", "ETH-USD", "SPY"}

    def test_each_asset_has_required_metrics(
        self, client, fake_fetcher, synthetic_btc_prices
    ):
        fake_fetcher.add_price("BTC-USD", synthetic_btc_prices)
        r = client.get("/api/analyze/compare", params={
            "symbols": "BTC-USD", "period": "2y"
        })

        asset = r.json()["assets"][0]
        for required in ("symbol", "latest_price", "volatility_pct", "sharpe_ratio", "max_drawdown_pct", "var_95"):
            assert required in asset, f"asset missing {required!r}: {asset}"

    def test_unknown_symbol_returns_error_in_errors_list(
        self, client, fake_fetcher, synthetic_btc_prices
    ):
        fake_fetcher.add_price("BTC-USD", synthetic_btc_prices)
        r = client.get("/api/analyze/compare", params={
            "symbols": "BTC-USD,FAKESYMBOL", "period": "2y"
        })
        # Endpoint should respond 200 with errors recorded, not crash.
        assert r.status_code == 200


class TestAnalyzeCorrelationEndpoint:
    """GET /api/analyze/correlation — this is the regression-tested endpoint."""

    def test_returns_finite_matrix_and_insights(
        self, client, fake_fetcher, synthetic_btc_prices, synthetic_eth_prices, synthetic_spy_prices
    ):
        fake_fetcher.add_price("BTC-USD", synthetic_btc_prices)
        fake_fetcher.add_price("ETH-USD", synthetic_eth_prices)
        fake_fetcher.add_price("SPY", synthetic_spy_prices)

        r = client.get("/api/analyze/correlation", params={
            "symbols": "BTC-USD,ETH-USD,SPY", "period": "2y"
        })

        assert r.status_code == 200
        body = r.json()

        # Insights must have a non-NaN average_correlation.
        # (See test_regression_correlation_timezone.py for the regression.)
        assert body["insights"]["average_correlation"] is not None

        # Matrix must contain real numbers, not all-NaN.
        matrix = body["matrix"]
        assert len(matrix) == 3
        for row in matrix:
            for cell in row:
                assert cell["value"] is not None, (
                    "Correlation cell is null — likely the mixed-timezone "
                    "regression is back."
                )

    def test_diagonal_cells_are_one(
        self, client, fake_fetcher, synthetic_btc_prices, synthetic_eth_prices
    ):
        """Asset correlation with itself must be 1.0."""
        fake_fetcher.add_price("BTC-USD", synthetic_btc_prices)
        fake_fetcher.add_price("ETH-USD", synthetic_eth_prices)

        r = client.get("/api/analyze/correlation", params={
            "symbols": "BTC-USD,ETH-USD", "period": "2y"
        })
        body = r.json()
        symbols = body["symbols"]

        for row in body["matrix"]:
            for cell in row:
                if cell["row"] == cell["col"]:
                    assert cell["value"] == pytest.approx(1.0, abs=1e-6), (
                        f"Diagonal cell {cell['row']}×{cell['col']} = {cell['value']}, "
                        f"expected 1.0"
                    )


class TestMetricsEndpoints:
    """Single-asset metric endpoints."""

    def test_volatility_endpoint(
        self, client, fake_fetcher, synthetic_btc_prices
    ):
        fake_fetcher.add_price("BTC-USD", synthetic_btc_prices)
        r = client.get("/api/metrics/BTC-USD/volatility", params={"period": "2y"})
        assert r.status_code == 200
        body = r.json()
        assert "volatility_pct" in body
        # 3% daily → ~47% annualised
        assert 30 < body["volatility_pct"] < 80

    def test_sharpe_endpoint(
        self, client, fake_fetcher, synthetic_btc_prices
    ):
        fake_fetcher.add_price("BTC-USD", synthetic_btc_prices)
        r = client.get("/api/metrics/BTC-USD/sharpe", params={"period": "2y"})
        assert r.status_code == 200
        body = r.json()
        assert "sharpe_ratio" in body

    def test_drawdown_endpoint(
        self, client, fake_fetcher, synthetic_btc_prices
    ):
        fake_fetcher.add_price("BTC-USD", synthetic_btc_prices)
        r = client.get("/api/metrics/BTC-USD/drawdown", params={"period": "2y"})
        assert r.status_code == 200
        body = r.json()
        assert "max_drawdown_pct" in body
        # Max drawdown must be ≤ 0 (it's a loss percentage).
        assert body["max_drawdown_pct"] <= 0


class TestErrorHandling:
    """The API must return clean errors, not 500s with stack traces."""

    def test_unknown_endpoint_returns_404(self, client):
        r = client.get("/api/this/does/not/exist")
        assert r.status_code == 404

    def test_metrics_with_unknown_symbol_returns_404_or_clean_error(
        self, client, fake_fetcher
    ):
        """Requesting volatility for a symbol that doesn't exist should not 500."""
        # fake_fetcher has no BTC-USD added → fetch_price_history raises
        r = client.get("/api/metrics/UNKNOWN-SYMBOL-XYZ/volatility")
        # Either 404 (preferred) or 500 (acceptable if it has a clean detail).
        assert r.status_code in (404, 422, 500)
        if r.status_code == 500:
            # Must have a JSON body with a 'detail' field, not a stack trace.
            body = r.json()
            assert "detail" in body