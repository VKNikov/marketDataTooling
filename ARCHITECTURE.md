# ARCHITECTURE.md — Module Structure and Data Flow

This is the human-readable tour of how the project is organised. Read it once
when you join the project, then come back when you need to add a feature and
want to know which file owns what.

For AI agents: see `AGENTS.md` for rules. For style: see `STYLEGUIDE.md`.

---

## 1. High-Level Architecture

```
                         ┌──────────────────────────────┐
                         │   Browser (React SPA)        │
                         │   port 3000 (vite preview)   │
                         └──────────────┬───────────────┘
                                        │ JSON over HTTP
                                        ▼
                         ┌──────────────────────────────┐
                         │   FastAPI Backend (uvicorn)  │
                         │   port 8002                  │
                         │   34 endpoints (REST)        │
                         └──┬──────────┬─────────────┬──┘
                            │          │             │
                  ┌─────────▼──┐ ┌─────▼──────┐ ┌────▼────────────┐
                  │  yfinance   │ │ FRED API    │ │ SQLite cache    │
                  │  (prices)   │ │ (macro)     │ │ market_data.db  │
                  └────────────┘ └────────────┘ └─────────────────┘
```

**One-way data flow**: Browser → Backend → External sources.
**No WebSocket, no auth, no streaming** — pure REST. (Phase 6 will add alerts
via webhook — see `STATUS.md`.)

---

## 2. Backend Modules

### `backend/main.py` — The Glue
- 34 FastAPI routes. One `@app.get(...)` per endpoint.
- Each handler does three things:
  1. Parse query params via FastAPI's `Query(...)`.
  2. Call one or two `data/*` + `metrics/*` functions.
  3. Package the response (Pydantic models or plain dicts).
- `sanitize_for_json()` strips NaN/Inf from responses (mandatory; pandas loves NaN).
- Route declaration **order matters**: literal routes before `{var}` catch-alls.

### `backend/data/` — External I/O
The only layer that touches yfinance, FRED, or SQLite.

| File | Responsibility |
|------|---------------|
| `fetcher.py` | `DataFetcher` singleton. yfinance calls (cached 15 min) + FRED CSV downloads. **The only place that does network I/O for prices/macro.** |
| `database.py` | SQLite read/write. Schema in one place. CRUD for `prices`, `macro_indicators`, `metrics_cache`, `assets`. |
| `asset_universe.py` | Static symbol catalogue (8 default assets + aliases like `BTC`, `XBT` → `BTC-USD`). |
| `dominance.py` | BTC dominance history reconstructed from yfinance prices + cached CoinGecko supplies. Has internal retry/backoff. |
| `onchain.py` | Glassnode-style metrics (MVRV, NVT). Currently stubbed — paid API. |
| `us_presidential_dates.py` | Static event table (50+ events). Used by `cycle_analysis.py` for presidential-cycle phase analysis. |

### `backend/metrics/` — Pure Math
**No I/O, no HTTP, no filesystem, no yfinance.** Pure functions on pandas/numpy/scipy.

| File | Exports | What it computes |
|------|---------|------------------|
| `volatility.py` | `calculate_volatility`, `calculate_rolling_volatility`, `get_volatility_interpretation` | Annualised std-dev of returns. |
| `sharpe.py` | `calculate_sharpe_ratio`, `calculate_sortino_ratio`, `get_sharpe_interpretation` | Risk-adjusted return. |
| `drawdown.py` | `calculate_max_drawdown`, `calculate_drawdown_series`, `calculate_calmar_ratio`, `get_drawdown_interpretation` | Peak-to-trough decline. |
| `var.py` | `calculate_var`, `calculate_cvar`, `calculate_var_bands`, `get_var_interpretation` | Value-at-Risk + Conditional VaR. |
| `correlation.py` | `calculate_returns`, `calculate_correlation_matrix`, `interpret_correlation`, `get_correlation_insights` | Pearson matrix, NaN-safe. |
| `dca.py` | `simulate_dca`, `interpret_dca_result` | Dollar-cost averaging simulator. |
| `backtest.py` | `backtest_portfolio`, `interpret_backtest_result` | Generic portfolio backtest. |
| `btc_cycle.py` | `get_mayer_multiple`, `get_200w_ma`, `get_pi_cycle_signals`, `compute_full_btc_cycle_snapshot`, `interpret_cycle_risk`, `HALVINGS` | BTC-specific cycle/risk framework. |
| `btc_backtest.py` | `backtest_one_cycle`, `backtest_all_cycles`, `CYCLES` | Validates the indicators on 2013/2017/2021. |
| `btc_macro.py` | `compute_macro_context`, `summarise_macro`, `compute_macro_correlations`, `build_macro_timeseries`, `DEFAULT_MACROS` | BTC-vs-macro overlay. |
| `cycle_analysis.py` | `compute_phase`, `find_pattern`, `compute_dominant_cycles`, `cross_correlation`, ... | Multi-asset cycle phase / DTW / FFT / Gaussian / cross-correlation. Largest module (~900 LOC). |
| `stock_valuation.py` | `compute_buffett_indicator`, `classify_regime` | Buffett Indicator (Phase 11). 7-bucket regime. |

### `backend/portfolio/` — Markowitz Optimisation
- `optimization.py` — SLSQP mean-variance (max Sharpe, min vol, target return,
  target risk, efficient frontier, risk contributions, diversification score).
- Pure math, depends only on numpy/scipy. Could move into `metrics/` but kept
  separate because it has its own dependencies and a different optimisation
  mindset.

### `backend/tests/` — pytest Suite
- `conftest.py` — shared fixtures (synthetic price series, mock fetcher).
- `test_metrics_*.py` — one file per metric module.
- `test_regression_*.py` — pinned tests for known-bug scenarios.
- Run: `cd backend && pytest -q`.

---

## 3. Frontend Modules

### `frontend/src/main.tsx`
React entry. 10 lines: mount `<ErrorBoundary><App /></ErrorBoundary>` in
StrictMode. Nothing else.

### `frontend/src/ErrorBoundary.tsx`
Class component. Catches render errors anywhere in the tree and renders a red
error card with stack trace. **Mandatory in production** — without it,
unmount-on-error is invisible.

### `frontend/src/App.tsx`
Top-level UI: header, global controls (asset/period/compare-universe), global
tooltip portal, tab nav, conditional tab body. ~530 lines.

Tab bodies are inline `function XxxTab() { ... }` declarations in the same file.
**Cap at 600 lines.** If we go over, extract tabs into `frontend/src/components/`.

### `frontend/src/api/api.ts`
- One axios instance with `baseURL: '/api'` and `timeout: 30000`.
- One TypeScript interface per response shape (e.g. `CompareResponse`,
  `BuffettIndicatorResponse`).
- One method per endpoint (e.g. `apiService.compareAssets(symbols, period)`).
- **No JSX, no React**. Components import this file and call methods.

### `frontend/src/components/`
One file per visual unit. Naming convention:

- `*Section.tsx` — A logical section of a tab (e.g. `BuffettIndicatorSection`,
  `YieldCurveSection`). Owns its own data fetch + state.
- `*Matrix.tsx` / `*Chart.tsx` — Reusable visualisation (e.g. `CorrelationMatrix`,
  `PriceChart`).
- `tooltips.tsx` — `<MetricInfo />` plus the centralised `METRIC_EXPLANATIONS`
  glossary (105+ entries).

Each tab composes 2–6 sections.

---

## 4. Data Flow — Worked Examples

### Example A: Compare Tab
```
User clicks Compare tab in App.tsx
  → activeTab state = 'compare'
  → renders <CompareTab compareData={compareData} compareSymbols={...} />
  → useEffect on App level already triggered loadCompareData() on mount
    → apiService.compareAssets(['BTC-USD', 'ETH-USD', 'SPY'], '2y')
      → axios GET /api/analyze/compare?symbols=...&period=2y
        → FastAPI handler in main.py:
            fetcher.fetch_price_history(sym)            ← data layer
            metrics.calculate_volatility(prices)        ← pure math
            metrics.calculate_sharpe_ratio(prices)
            ...
            → returns JSON { assets: [...] }
      → setCompareData(data)
  → <CompareTab> re-renders with the data
    → <table> + <CorrelationMatrix symbols={...} />
      → useEffect: apiService.getCorrelation(symbols, period)
        → similar flow → returns { matrix, insights, errors }
      → renders N×N grid + insights
```

### Example B: Buffett Indicator (Macro tab sub-section)
```
User opens Macro tab → <MacroPanel />
  → <BuffettIndicatorSection /> (own useState for period: 5y/10y/20y/max)
  → useEffect on mount + period change:
      apiService.getBuffettIndicator('20y')
        → axios GET /api/macro/buffett-indicator?period=20y
          → FastAPI handler (literal route, before /api/macro/{indicator}):
              FRED fetch NCBEILQ027S (Millions of USD) and GDP (Billions)
              Convert millions → billions: NCBEILQ027S / 1000
              Inner-join on date → ratio × 100
              classify_regime(percentile)
              → returns { latest, regime, percentile_rank, history_summary, ... }
        → setData(response)
  → renders KPI tiles + inline SVG line chart + regime-threshold distribution bar
```

### Example C: Cycles — Cross-correlation
```
User opens Cycles tab → <CyclesTab />
  → clicks "Cross-correlation" sub-tab → <CyclesCrossCorrelationSection />
  → useEffect on mount:
      apiService.getCycleCrossCorrelation(['BTC-USD','ETH-USD',...], '2y', 'log_returns')
        → axios GET /api/cycles/cross-correlation?...
          → FastAPI:
              asyncio.gather over 8 symbols (concurrent fetches)
              metrics.calculate_returns (price→returns)
              pd.DataFrame(returns).corr()  ← TZ-NORMALISED FIRST
              metrics.get_correlation_insights(matrix)
              → returns { symbols, matrix, avg_correlation, strongest_pairs, ... }
  → renders N×N CSS-grid heatmap + insights list
```

---

## 5. Dependency Graph (who imports whom)

### Backend
```
main.py
  ├─ data.fetcher        (yfinance + FRED + SQLite)
  │    └─ data.database
  ├─ metrics.*           (pure math, no I/O imports)
  │    ├─ volatility, sharpe, drawdown, var, correlation, dca
  │    ├─ backtest, btc_cycle, btc_backtest, btc_macro
  │    ├─ cycle_analysis
  │    └─ stock_valuation
  └─ portfolio.optimization

metrics/__init__.py → re-exports every public function (single import surface)
data/__init__.py    → re-exports DataFetcher + DB CRUD + DEFAULT_ASSETS
portfolio/__init__.py → re-exports Markowitz helpers
```

**No circular imports.** `metrics` never imports `data`. `main.py` is the only
file allowed to import both.

### Frontend
```
main.tsx
  └─ ErrorBoundary
       └─ App
            ├─ api/api (axios + service methods)
            ├─ components/<Every*Section + Every*Tab inline>
            │    ├─ components/tooltips (glossary + MetricInfo)
            │    └─ api/api
            └─ components/ErrorBoundary (re-renders on unhandled errors)
```

**Components own their own data fetch** — no central store, no Redux, no
context. State stays local unless two siblings need the same value, in which
case it's lifted to App.tsx (or to a small custom hook).

---

## 6. Where to Add Things

| If you want to... | Add it in... |
|---|---|
| Add a new risk metric | `backend/metrics/<name>.py`, export from `__init__.py`, route in `main.py`, test in `backend/tests/test_metrics_<name>.py`. |
| Add a new yfinance field | Extend `DataFetcher.fetch_price_history` + add field to schema in `data/database.py`. |
| Add a new macro indicator | Add to `FRED_INDICATORS` dict in `data/fetcher.py`. |
| Add a new tab | New `function XxxTab() {...}` in `App.tsx` (under the existing tab bodies). Update `TABS` array. Update `TabKey` union. |
| Add a new section to a tab | New file `components/<Domain>Section.tsx`. Mount in the corresponding tab body. |
| Add a new tooltip | Add entry to `METRIC_EXPLANATIONS` in `components/tooltips.tsx`. |
| Add a new endpoint | New `@app.get(...)` in `main.py` BEFORE any catch-all `{var}` route. |
| Add a new asset to the universe | Add to `DEFAULT_ASSETS` in `data/asset_universe.py` + `data/fetcher.py`. Verify with a spike. |

---

## 7. Performance and Cost Notes

- **yfinance**: free, no API key, but rate-limited and occasionally flaky.
  Cache in-process for 15 minutes (`DataFetcher._cache`).
- **FRED**: free public CSV endpoint (no key needed for the indicators we use).
  We hit it once per macro-indicator fetch; cache via SQLite.
- **CoinGecko** (dominance only): free tier is ~10-30 calls/min/IP, `market_chart`
  limited to 365 days. `dominance.py` retries with backoff.
- **No CDN**, no SSR, no service worker. Bundle is ~700 KB ungzipped / 210 KB
  gzipped — acceptable for an internal tool. Don't add a charting library
  without checking first; Chart.js is already loaded.
- **No background workers**. Every endpoint computes on demand. Acceptable for
  internal use; if we ever expose this publicly, we need caching + a worker.