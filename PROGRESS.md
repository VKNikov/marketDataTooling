# PROGRESS.md — Tracking

## 📅 Updates

### 2026-06-27 — Session 1

**Status:** ✅ Plan created

### 2026-06-27 — Session 2

**Status:** ✅ Phase 1 Backend Complete

**Completed:**
- [x] Backend project structure created
- [x] `requirements.txt` with dependencies (yfinance, pandas, fastapi, etc.)
- [x] Data fetcher (`data/fetcher.py`) — yfinance integration for: BTC-USD, ETH-USD, SPY, QQQ, DXY, GLD, TLT, EURUSD=X
- [x] FRED API integration for macro indicators (inflation, interest rates, GDP, etc.)
- [x] SQLite database (`data/database.py`) with tables: prices, macro_indicators, metrics_cache, assets
- [x] Risk metrics implemented:
  - [x] Volatility (annualized std dev) + interpretation
  - [x] Sharpe Ratio + Sortino Ratio
  - [x] Maximum Drawdown + Calmar Ratio
  - [x] Value at Risk (VaR 95%, 99%) + CVaR
- [x] FastAPI backend (`main.py`) with endpoints:
  - `GET /api/assets` — List assets
  - `GET /api/prices/{symbol}` — Price history summary
  - `GET /api/prices/{symbol}/history` — Full OHLCV history for charts
  - `GET /api/metrics/{symbol}/summary` — Complete metric summary
  - `GET /api/metrics/{symbol}/volatility|sharpe|drawdown|var`
  - `GET /api/analyze/compare` — Compare multiple assets
- [x] README.md with setup instructions
- [x] Python syntax verified (no errors)

### 2026-06-27 — Session 3

**Status:** ✅ Frontend Phase 1 Complete

**Completed:**
- [x] React + TypeScript frontend scaffold (Vite)
- [x] TailwindCSS for styling
- [x] Dashboard UI with:
  - Asset selector dropdown
  - Period selector (1mo, 3mo, 6mo, 1y, 2y, 5y)
  - Compare multi-select (BTC, ETH, SPY, QQQ)
  - 4 main metric cards (Volatility, Sharpe, Max Drawdown, VaR)
  - 4 secondary metric cards (Sortino, Calmar, CVaR, VaR 99%)
  - Asset comparison table
- [x] API integration with axios

### 2026-06-27 — Session 4

**Status:** ✅ Price Chart Added

**Completed:**
- [x] `PriceChart.tsx` component with Chart.js:
  - Line/Area chart with toggle
  - Color-coded (green = up, red = down)
  - Smart date axis labels
  - Hover tooltips with formatted dates and prices
  - Footer stats (period start/end, change, data points)
  - Period-based price change percentage
- [x] Integrated PriceChart into App.tsx

### 2026-06-27 — Session 5

**Status:** ✅ Bug Fixes (numpy types + NaN/inf handling)

**Completed:**
- [x] Fixed `numpy.bool` → `bool` (JSON serialization)
- [x] Fixed `numpy.float` → `float` (JSON serialization)
- [x] `SafeJSONResponse` class with auto-sanitization of NaN/inf → None
- [x] Fixed Calmar Ratio (`inf` → `0` when no drawdown)
- [x] Fixed Sortino Ratio (`inf` → `0` when no downside)
- [x] All endpoints now work for SPY, QQQ with longer periods (5y)

### 2026-06-27 — Session 6

**Status:** ✅ Phase 2 — Correlation Matrix Complete

**Completed:**
- [x] `metrics/correlation.py` — correlation matrix, rolling correlation, interpretation
- [x] Backend endpoint `GET /api/analyze/correlation?symbols=...&period=...`
- [x] Date normalization fix for mixed crypto/stocks (different timezones + weekends):
  - Strip timezone (`tz_localize(None)`)
  - Convert to date-only (`d.date()`)
  - Remove duplicates
- [x] Frontend `CorrelationMatrix.tsx` — heatmap with color coding (-1 to +1)
- [x] Diversification insights — high/low correlation pairs
- [x] Color legend + hover tooltips
- [x] Integrated into App.tsx (shows when 2+ symbols selected)

### 2026-06-28 — Session 7

**Status:** ✅ Phase 2 Backend — Portfolio Optimization Complete

**Completed:**
- [x] `portfolio/optimization.py` — Markowitz Mean-Variance:
  - `prepare_returns_matrix()` — date alignment + returns cleaning
  - `infer_trading_days()` — 365 for crypto, 252 for stocks
  - `calculate_portfolio_stats()` — w^T μ, w^T Σ w, Sharpe
  - `optimize_max_sharpe()` — tangent portfolio
  - `optimize_min_volatility()` — global min-var portfolio
  - `optimize_target_return()` — min-vol for given target return
  - `optimize_target_risk()` — max-return for given target vol
  - `efficient_frontier()` — sweeps target returns, generates frontier
  - `calculate_risk_contributions()` — marginal + total risk decomposition
  - `get_diversification_score()` — HHI-based scoring
- [x] `portfolio/__init__.py` — clean public API
- [x] 3 backend endpoints:
  - `POST /api/portfolio/optimize` — 4 modes (max_sharpe / min_volatility / target_return / target_risk)
  - `POST /api/portfolio/efficient-frontier` — frontier + highlights (max_sharpe, min_vol, equal_weight)
  - `POST /api/portfolio/stats` — evaluate user-supplied weights
- [x] All endpoints return: weights, expected_return, volatility, sharpe_ratio, risk_contributions, diversification
- [x] Tested with real data (BTC-USD, ETH-USD, SPY, QQQ) — math verified (risk contributions sum to 100%)

**Tech choices:**
- `scipy.optimize.minimize` with SLSQP (supports equality + inequality constraints)
- Long-only + fully-invested constraints (`0 ≤ w ≤ 1`, `Σw = 1`)
- Closed-form helpers for marginal contribution: `Σw / σ_p`
- NaN/inf sanitization inherited from `SafeJSONResponse`
- `numpy` added to main.py imports

### 2026-06-28 — Session 9

**Status:** ✅ Phase 3 (partial) — Macro Indicators (FRED)

**Completed:**
- [x] Backend macro endpoints (FRED integration in `data/fetcher.py`):
  - 7 indicators: CPI, FEDFUNDS, GDP, DXY_FRED, 10Y_YIELD, 2Y_YIELD, UNEMPLOYMENT
  - `fetch_fred_data()` — public FRED endpoint (CSV, no API key)
- [x] 4 new endpoints in `main.py`:
  - `GET /api/macro/indicators` — list with metadata, grouped by category
  - `GET /api/macro/{indicator}` — full time series (with date range + limit)
  - `GET /api/macro/{indicator}/summary` — current value, 1M/3M/6M/1Y/5Y changes, 52w high/low
  - `GET /api/macro/yield-curve` — 2Y/10Y + spread + inversion days (recession indicator)
- [x] Database: `macro_indicators` table (already in schema from earlier session)
- [x] Frontend `MacroPanel.tsx` (~16.7 KB):
  - Indicator cards grid (color-coded by category: Inflation / Rates / Growth / FX / Labour)
  - Change pills (1M / 3M / 1Y)
  - Yield curve section with inversion warning
  - Time-series chart for selected indicator
  - Loading states + error handling
- [x] App.tsx — added 4th tab `Macro` with `Globe` icon
- [x] All macro types in `api/api.ts` (MacroIndicatorsResponse, MacroSeriesResponse, MacroSummaryResponse, YieldCurveResponse)
- [x] Build passes clean (1572 modules, 423 KB JS, 2.47s)
- [x] Backend compiles cleanly (22 routes total, 4 macro)

**Categories:**
- Inflation: CPI (orange)
- Rates: FEDFUNDS, 10Y_YIELD, 2Y_YIELD (blue)
- Growth: GDP (green)
- FX: DXY_FRED (purple)
- Labour: UNEMPLOYMENT (pink)

**Not tested in browser yet** — backend may need FRED_API_KEY for full access; public endpoint works but is rate-limited.

### 2026-06-28 — Session 8

**Status:** ✅ Phase 2 Frontend — Portfolio Optimizer UI + Tabbed Layout

**Completed:**
- [x] Extended `api/api.ts` with Portfolio types + 3 service methods:
  - `OptimizeRequest/Response`, `EfficientFrontierResponse`, `PortfolioStatsRequest/Response`
  - `RiskContribution`, `DiversificationScore` types
- [x] `components/PortfolioOptimizer.tsx` (~28 KB):
  - Multi-select asset universe (8 assets with color-coded borders)
  - Period selector (3mo / 6mo / 1y / 2y / 5y)
  - 4 mode tabs: Max Sharpe | Min Volatility | Target Return | Target Risk
  - Conditional input fields for target modes
  - Collapsible risk-free rate settings
  - Stats cards: Expected Return, Volatility, Sharpe, Diversification
  - Horizontal bar chart for optimal weights (color-coded per asset)
  - Risk contributions table (weight, marginal, risk %)
  - Scatter plot: efficient frontier with 4 highlighted portfolios (max sharpe / min vol / equal weight / current)
  - Highlights strip: 4 cards comparing key portfolios side-by-side
- [x] Integrated into App.tsx (auto-runs on multi-asset selection)
- [x] `npm run build` passes (1571 modules, 409 KB JS, 2.48s)
- [x] TS check passes (`tsc --noEmit` clean)

**Color palette:**
- Bitcoin orange, Ethereum blue, SPY green, QQQ purple, DXY red, GLD gold, TLT sky, EURUSD teal
- Consistent across weights bar, scatter highlights, multi-select borders

**UX details:**
- Auto-runs on asset/period change (no manual optimize needed unless changing mode)
- Error handling with clear messages (target infeasible, etc.)
- Responsive grid layout (mobile → desktop)
- All Chart.js components reuse existing setup

**Tabbed layout refactor** (App.tsx):
- 3 tabs: Overview | Compare | Portfolio
- Overview: Price chart + main 4 + secondary 4 metric cards + data info
- Compare: Asset comparison table + Correlation matrix
- Portfolio: PortfolioOptimizer component
- Global controls (asset selector, period, compare universe) stay at top — shared across tabs
- Active asset info badge in controls bar
- Tab badges use lucide icons (LayoutDashboard / GitCompare / Sparkles)
- Empty states with helpful messages (e.g. "Need 2+ assets for Portfolio tab")
- TS check + build clean (1571 modules, 412 KB JS, 2.08s)

---

## 📊 Final Status

| Component | Status |
|-----------|--------|
| Backend API | ✅ Working |
| Database | ✅ Working |
| Frontend | ✅ Working |
| Price Chart | ✅ Working |
| Correlation Matrix | ✅ Working |
| Portfolio Optimizer | ✅ Working (4 modes + efficient frontier) |
| Macro Indicators (FRED) | ✅ Working (7 indicators + yield curve) |
| DCA Simulator | ✅ Working (5 frequencies, lump-sum comparison) |
| Portfolio Backtester | ✅ Working (multi-asset, rebalancing, benchmark) |
| UX: Inline Tooltips | ✅ Complete (single global portal, ~60+ glossary entries covering every tab) |

## 📊 Phase Completion

| Phase | Status | Notes |
|-------|--------|-------|
| Phase 1: Foundation | ✅ Complete | Backend + frontend + price chart |
| Phase 2: Portfolio | ✅ Complete | Correlation matrix ✅ + Portfolio Optimization (backend + frontend) ✅ |
| Phase 3: Advanced Metrics | 🟡 In Progress | Macro Indicators (FRED) ✅ + tooltips ✅ — still missing: MVRV Z-Score, BTC Dominance |
| Phase 4: Simulations | ✅ Complete | DCA Simulator ✅ + Portfolio Backtester ✅ |
| Phase 5: UX Polish | ✅ Complete | Tooltips across all tabs (Sessions 13–16) |

## 🗒️ Session Log

| Session | Date | Summary |
|---------|------|---------|
| 1 | 2026-06-27 | Plan created, SPEC written, stack decided |
| 2 | 2026-06-27 | Phase 1 backend complete — data fetcher, SQLite, all risk metrics, FastAPI running |
| 3 | 2026-06-27 | Phase 1 frontend complete — React/Vite scaffold, metric cards, comparison table |
| 4 | 2026-06-27 | Price chart added — Chart.js line/area chart with full price history endpoint |
| 5 | 2026-06-27 | Bug fixes — numpy.bool/numpy.float → Python native types, NaN/inf → None via SafeJSONResponse |
| 6 | 2026-06-27 | Phase 2 — Correlation Matrix with heatmap and diversification insights, date alignment fix |
| 7 | 2026-06-28 | Phase 2 backend — Portfolio Optimization (MPT): max_sharpe / min_vol / target_return / target_risk, efficient frontier, risk contributions, diversification score. Also: fixed Memory Search (Gemini provider). |
| 8 | 2026-06-28 | Phase 2 frontend — Portfolio Optimizer UI (multi-select, 4 modes, weights bar chart, risk contributions table, efficient frontier scatter with highlights) + tabbed layout refactor (Overview/Compare/Portfolio). Build passes clean. |
| 9 | 2026-06-28 | Phase 3 (partial) — Macro Indicators (FRED): 7 indicators (CPI, FEDFUNDS, GDP, DXY_FRED, 10Y/2Y Yields, Unemployment), yield curve inversion detector, MacroPanel.tsx UI with cards grid + change pills + time-series chart, integrated as 4th tab. Build passes clean. |
| 10 | 2026-06-29 | **Bug fix** — All 7 `/api/macro/{ind}/summary` endpoints returning 500 because `get_macro_data()` returned a DataFrame with `date` as a column instead of DatetimeIndex. Fixed `get_macro_data()` to parse date and set as index (consistent with FRED fetcher output). Added defensive `date`→index coercion in `get_macro_summary`. Restarted uvicorn with `--reload`. All 7 indicators now return 200 with latest value, 1M/3M/6M/1Y/5Y changes, 52w high/low. |
| 11 | 2026-06-29 | **Phase 4 part 1 — DCA Simulator**. Backend: `metrics/dca.py` with `simulate_dca()` (handles 5 frequencies, custom date ranges, fractional units, lump-sum comparison, max drawdown, CAGR). Pydantic `DCARequest` model + `POST /api/analyze/dca` endpoint. Frontend: `DCASimulator.tsx` (config form: asset/amount/frequency/period or custom dates, headline result card, 4 stat cards, 3 secondary stats, dual-axis chart with portfolio value vs cumulative invested vs average cost). New "Simulate" tab with Wallet icon. Build passes clean (1573 modules). Tested 5 freqs + 5 assets + 5 validation errors + custom date range — all pass. |
| 12 | 2026-06-29 | **Phase 4 part 2 — Portfolio Backtester**. Backend: `metrics/backtest.py` with `backtest_portfolio()` (multi-asset, optional rebalancing — none/monthly/quarterly, transaction costs, benchmark comparison, Sharpe/Sortino/CAGR/max DD/volatility). Pydantic `BacktestRequest` model + `POST /api/analyze/backtest` endpoint. Frontend: `BacktestSimulator.tsx` (asset multi-select with weight sliders, equal/normalize buttons, rebalance frequency, period, initial capital, tx cost, benchmark selector, 4 stat cards + secondary metrics + benchmark comparison panel + portfolio value chart + weights-drift chart) + `SimulateHub.tsx` wrapper (sub-tabs DCA | Backtest inside Simulate tab). Build clean (1575 modules, 456 KB JS). Two bugs caught and fixed during testing: (a) `_stats_block` was multiplying `dd_info["max_drawdown_pct"]` by 100 again — already returns percentage; (b) `pd.DataFrame(dict_of_tz_aware_series)` does a tz-converted UNION instead of intersection, causing 0-row alignment for assets in different timezones (e.g. BTC in UTC vs SPY in America/New_York). Fix: normalize Series to naive dates BEFORE building the DataFrame. Tested 5 scenarios + 5 validation errors — all pass. Realistic numbers: 60/40 BTC/SPY 3y buy-hold → +85.75% vs SPY +67.15% (alpha +18.60pp); 4-asset BTC/ETH/SPY/GLD equal weight quarterly → -30% DD vs BTC -52% DD (diversification win). |
| 13 | 2026-06-29 | **UX polish — Tooltips & metric glossary**. Installed `react-tooltip@5`. Created centralised `tooltips.tsx` module with `METRIC_EXPLANATIONS` glossary (~30 entries covering backtest + DCA metrics + rebalance options + period/benchmark/tx-cost/risk-free explanations) + `<MetricInfo>` JSX component that renders an info icon with a single shared `<ReactTooltip id="app-metric-tooltip" />` portal (one instance handles every tooltip across both simulators). Tooltips added to: (a) BacktestSimulator config labels — weights, initial capital, rebalance frequency (context-sensitive: changes per selected option), period, tx cost, risk-free rate, benchmark; (b) BacktestSimulator stat cards — final value, CAGR, Sharpe, max DD; (c) BacktestSimulator secondary stats — volatility, Sortino, n_rebalances, tx cost; (d) BacktestSimulator benchmark panel — alpha return, alpha Sharpe, lower DD; (e) DCASimulator stat cards — total invested, final value, average cost, CAGR; (f) DCASimulator secondary metrics — total units, max drawdown. Updated `StatCard.title` and `SimpleStat.label` types from `string` to `React.ReactNode` to inline icons + tooltip markers. Build clean (1584 modules, 503 KB JS, +47 KB from react-tooltip). Vite hot-reload picks up immediately. |
| 14 | 2026-06-29 | **UX polish part 2 — Overview + Macro tooltips**. Extended `tooltips.tsx` with ~15 new entries: (a) Overview risk metrics — volatility, calmar_ratio, var_95/99_pct, cvar_95; (b) Yield curve — yield_2y, yield_10y, yield_spread, yield_curve_inversion (with recession signal context), inversion_days, recession_signal; (c) Macro indicators — fed_funds_rate, cpi, pce, gdp, unemployment, m2_money_supply, dxy_usd_index; (d) macro_indicator_summary explaining percentile. Tooltips added to: (a) OverviewTab 4 main metric cards (Volatility, Sharpe, Max DD, VaR 95) + 4 secondary cards (Sortino, Calmar, CVaR 95, VaR 99); (b) MacroPanel yield curve section — title + all 4 stats (2Y, 10Y, spread, inversion days); (c) MacroPanel indicator cards via `INDICATOR_TOOLTIPS` mapping (backend keys like CPI/FEDFUNDS/UNEMPLOYMENT → tooltip glossary keys). Updated `MetricCard.title`, `SimpleCard.title`, and `Stat.label` types from `string` to `React.ReactNode`. Added shared `<ReactTooltip id="app-metric-tooltip" />` portal to MacroPanel too. Build clean (1584 modules, 510.72 KB JS, +7 KB from new tooltip strings). |
| 15 | 2026-06-29 | **Tooltip fix + Portfolio tab tooltips**. **Bug fix**: Vassil reported Overview tab tooltips didn't work. Root cause: `MetricInfo` was imported in App.tsx but no `<ReactTooltip>` portal was instantiated anywhere in App.tsx — the anchors had no tooltip to attach to. **Fix**: Moved `<ReactTooltip id="app-metric-tooltip" />` to the root `App` component (single global instance for the entire app), removed duplicate portals from MacroPanel/BacktestSimulator/DCASimulator. Removed now-unused `react-tooltip` imports from those components. **New entries in tooltips.tsx**: `expected_return`, `diversification`, `risk_contribution`, `marginal_contribution`, `efficient_frontier`, `max_sharpe_portfolio`, `min_volatility_portfolio`, `equal_weight_portfolio`, `current_selection_portfolio`, `risk_free_rate_portfolio`, plus context-sensitive `optimize_mode` object with explanations for each mode (max_sharpe/min_volatility/target_return/target_risk). **Tooltips added to PortfolioOptimizer**: (a) 4 stat cards — Expected Return, Volatility, Sharpe, Diversification; (b) Efficient Frontier chart title; (c) 4 HighlightCards — Max Sharpe, Min Volatility, Equal Weight, Current Selection; (d) Optimize Mode label with context-sensitive tooltip (changes per selected mode); (e) Risk-free rate input label (in settings panel); (f) Optimal Weights chart title; (g) Risk Contributions table title. Updated `StatCard.title` and `HighlightCard.label` types from `string` to `React.ReactNode`. Build clean (1584 modules, 515.81 KB JS, +5 KB from new tooltip strings). |
| 16 | 2026-06-29 | **Compare tab + global control tooltips**. New glossary entries: `latest_price`, `var_95_daily`, `correlation_coefficient`, `correlation_matrix`, `high_correlation_pair`, `low_correlation_pair`, `average_correlation`, `macro_change_pill`, `global_asset_selector`, and context-sensitive `global_period_selector` object with per-period explanations. **Tooltips added to**: (a) Compare table — 5 column headers (Price, Volatility, Sharpe, Max DD, VaR 95%) reusing existing metric tooltips with new `compare-table` idSuffix; (b) CorrelationMatrix — title (explains heatmap logic), Avg correlation number (average_correlation), High Correlation insight header (high_correlation_pair), Low Correlation insight header (low_correlation_pair); (c) Global Asset selector label (top-left, controls Overview tab); (d) Global Period selector label with context-sensitive tooltip (1mo/3mo/6mo/1y/2y/5y each get different text explaining reliability vs recency tradeoff). Build clean (1584 modules, 521.30 KB JS, +5 KB from new tooltip strings). Backend correlation API verified: 3-symbol matrix returns avg=0.28 with 1 high-corr pair + 2 low-corr pairs. |

## 📝 Notes for Future Sessions

### What's Next (Phase 2 continuation):
- **Portfolio Optimization** (Modern Portfolio Theory)
  - Mean-Variance Optimization ✅
  - Efficient Frontier visualization ✅
  - Optimal asset allocation calculator ✅
- **Rolling Correlation** chart over time

### What's Next (Phase 3):
- On-chain metrics (MVRV Z-Score, requires Glassnode or alternative API)
- Macro overlays (CPI, interest rates from FRED) ✅
- Bitcoin Dominance chart

### What's Next (Phase 4):
- DCA Simulator (configurable amount/frequency/dates) ✅
- Portfolio backtester ✅
- Risk Portfolio Tester

### Known Issues / Tech Debt:
- Vite has esbuild vulnerability (dev-only, not critical)
- FutureWarning about `pct_change()` default `fill_method` — needs update to `fill_method=None`
- `npm audit` shows 2 vulnerabilities (dev-only)
- Consider upgrading to Vite 7+ or 8+ when stable
- Vite warns about JS chunk size >500 KB (just a recommendation; could split with `React.lazy()` per tab if it bothers anyone)
- Multiple orphaned uvicorn processes from earlier sessions still bound to port 8000 — use 8002 (and probably 8003+ for future sessions)
- Tooltip glossary is in TypeScript so adding a new entry is just one line in `frontend/src/components/tooltips.tsx` (METRIC_EXPLANATIONS object)

### File Locations:
- Project: `C:\Users\Vassil\.openclaw\workspace\projects\crypto-risk-dashboard`
- Backend: `backend/main.py`, `backend/data/`, `backend/metrics/`
- Frontend: `frontend/src/App.tsx`, `frontend/src/components/`
- Docs: `SPEC.md`, `README.md`, `HOW_TO_RUN.md`

### Servers running as of end of session 16:
- **Backend**: `http://localhost:8002` (uvicorn with --reload; was on :8000/:8001 in earlier sessions but those have zombie PIDs)
- **Frontend dev**: `http://localhost:3000` (Vite dev with HMR)
- **Production build**: `frontend/dist/` (ready to serve; 1584 modules, 521 KB JS)

### Key tooltip files:
- `frontend/src/components/tooltips.tsx` — METRIC_EXPLANATIONS glossary (~60+ entries) + `<MetricInfo>` JSX component
- Global `<ReactTooltip id="app-metric-tooltip" />` lives in root `App` component (single instance for entire app)
- To add a new tooltip: (1) add entry to `METRIC_EXPLANATIONS` in tooltips.tsx, (2) wrap target label with `<MetricInfo metric="key" />`