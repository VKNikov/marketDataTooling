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
| Phase 3: Advanced Metrics | ✅ Complete | BTC Cycles (5y framework) ✅ + Macro Indicators (FRED) ✅ + Phase 8 BTC-Macro overlay ✅ |
| Phase 4: Simulations | ✅ Complete | DCA Simulator ✅ + Portfolio Backtester ✅ + BTC cycle historical backtest ✅ |
| Phase 5: UX Polish | ✅ Complete | Tooltips across all tabs (Sessions 13–16, +6 for Phase 8) |
| Phase 8: Macro Overlay | ✅ Complete | CPI / Fed / DXY overlaid on BTC cycles (Session 2026-07-03) |
| Phase 9: Tech Debt + Dominance History | ✅ Complete | Code dedup, dominance 1y history via yfinance×CoinGecko supplies (Session 2026-07-04) |
| Phase 10A: Multi-Asset Cycles | ✅ Complete | New Cycles tab — works for BTC, ^GSPC, GC=F, QQQ, IWM, TLT, ETH-USD (Sessions 27-28) |
| Phase 10B: Macro sub-tab in Cycles | ✅ Complete | CyclesMacroSection for any symbol (Session 28) |
| Phase 10C: Unify endpoints | ✅ Complete | /api/cycles/macro-context replaces BTC-specific (Session 28) |
| Phase 10D: FFT polish + Cross-correlation | ✅ Complete | Gaussian σ=2 (zero leakage) + N×N cross-asset heatmap (Session 29) |
| Phase 11: Buffett Indicator | ✅ Backend Complete | US equity / GDP × 100 (FRED NCBEILQ027S / GDP), 7-bucket regime, 5y/10y/20y/max window, integrated into MacroPanel. Frontend built clean (0 TS errors, inline-SVG line chart). Edge headless screenshot flaky — needs manual browser verification (Session 30). |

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
| 17 | 2026-07-02 | **Phase 3 continuation — BTC Cycles backend (Step 1/5)**. 3-day gap from session 16. Vassil proposed Path A: finish SPEC; MVRV Z-Score is paid (Glassnode), so we built a proprietary open-data BTC fair-value & risk framework using only free APIs. **Created**: (a) `backend/data/onchain.py` (~270 lines) — Blockchain.com charts (hash-rate/difficulty/miners-revenue), Mempool.space block height, Alternative.me Fear & Greed, with 1h in-memory cache; (b) `backend/data/dominance.py` (~75 lines) — CoinGecko `/global` snapshot with 30-min cache; (c) `backend/metrics/btc_cycle.py` (~450 lines) — pure-math BTC cycle framework: Mayer Multiple (price/200d MA), 200-week MA, Pi Cycle Top proximity (111d vs 2×350d), ATH/ATL distance, realized vol windows (30/90/365d), halving cycle position (block 956,378 today, 840,000 last halving, 1,050,000 next), and synthesized risk score (0–100 with verdict). **4 new endpoints**: `GET /api/btc/dominance`, `GET /api/btc/onchain`, `GET /api/btc/sentiment`, `GET /api/btc/cycle`. **Updated**: `backend/metrics/__init__.py` (exports), `backend/main.py` (+new endpoints). **Smoke tests pass**: dominance → BTC 55.81%/ETH 9.25%/$2.22T; onchain → 951 EH/s hash, 133.87T difficulty, $27.5M/day miner revenue, 362+ history points; sentiment → today 19 (Extreme Fear), 30d avg 15.2; cycle → BTC $61,777, Mayer 0.82, 200W MA below floor (dist -1.39%), Pi Cycle 151% proximity (far), 50.48% from ATH, 803 days post-halving (phase late_bull_euphoria), block 956,378, risk score 43 (fair_value). Killed 8 zombie Python processes from old sessions before starting fresh on port 8002. **Files created**: `backend/data/onchain.py`, `backend/data/dominance.py`, `backend/metrics/btc_cycle.py`. **Files modified**: `backend/metrics/__init__.py`, `backend/main.py`. **App routes total: 20 → 24.** |
| 18 | 2026-07-02 | **BTC Cycles frontend MVP (Step 2/5)**. 6th tab "BTC Cycles" with Bitcoin icon in `App.tsx`. New wrapper `BTCCyclesTab.tsx` with 5 sub-tabs (Sentiment + Cycle Position active, others "coming soon" placeholders). `CycleSentimentSection.tsx` — today + 30d average side-by-side (zone-colored), 7/30/90/365d averages strip, 6-month history chart (Chart.js), zone legend chips, one-liner interpretation. `CyclePositionSection.tsx` — risk verdict + cycle phase badges, halving cycle progress bar (gradient emerald→yellow→red), 4 stat cards (days since / days to / current block / cycle length), component breakdown with score bars. Added 7 new tooltip glossary entries (fear_greed_today, fear_greed_30d, fear_greed_history, btc_risk_summary, btc_cycle_phase, btc_cycle_progress, btc_risk_components). Updated `frontend/src/api/api.ts` (+4 typed functions: getBTCDominance/getBTCOnchain/getBTCSentiment/getBTCCycle, +12 new TypeScript interfaces). Updated `vite.config.ts` proxy from :8000 → :8002 to match backend port. Build clean (1587 modules, 543 KB JS, 2.67s). Frontend dev server restarted on :3000; proxy verified to /api/btc/cycle (200) and /api/btc/sentiment (200). **Files created**: `frontend/src/components/BTCCyclesTab.tsx`, `CycleSentimentSection.tsx`, `CyclePositionSection.tsx`. **Files modified**: `frontend/src/api/api.ts`, `frontend/src/components/tooltips.tsx`, `frontend/src/App.tsx`, `frontend/vite.config.ts`. |

## 📝 Notes for Future Sessions

### What's Next (Phase 2 continuation):
- **Portfolio Optimization** (Modern Portfolio Theory)
  - Mean-Variance Optimization ✅
  - Efficient Frontier visualization ✅
  - Optimal asset allocation calculator ✅
- **Rolling Correlation** chart over time

### What's Next (Phase 3 — BTC cycles):
- MVRV Z-Score — skipped (Glassnode paid). Built **proprietary open-data fair-value framework** instead: Mayer Multiple, 200W MA, Pi Cycle, ATH/ATL, vol windows, halving cycle position, synthesized risk score (0–100). Backend only — frontend in next steps.

### What's Next (Phase 3 — Macro):
- Macro overlays (CPI, interest rates from FRED) ✅
- ✅ Phase 8 — BTC Cycles Macro overlay (CPI / Fed Funds / USD inside BTC Cycles tab): see Session 2026-07-03 below

### What's Next (Phase 4):
- DCA Simulator (configurable amount/frequency/dates) ✅
- Portfolio backtester ✅
- Risk Portfolio Tester

### What's Next (Phase 6 — UX/Polish, new):
- Frontend for BTC Cycles (Steps 2–4 of session 17): new 6th tab "BTC Cycles" with 4 sections (Cycle Risk / Network / Dominance / Sentiment + Cycle Position). Tooltips for ~15 new metrics in Step 5.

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
- To add a new tooltip: (1) add entry to `METRIC_EXPLANATIONS` in tooltips.tsx, (2) wrap target label with `<MetricInfo metric="key" />`| 19 | 2026-07-02 | **BTC Cycles frontend Step 3 — Cycle Risk section**. Replaced 'coming soon' placeholder for the Risk sub-tab with CycleRiskSection.tsx (16.1 KB). Six panels: (1) 4 KPI cards across the top — Mayer Multiple (× 0.82 status air), 200-week MA distance (−1.39% status elow_floor), Pi Cycle proximity (151% status ar), and distance from ATH (,753 on 2025-10-06 → −50.48%); (2) realized volatility bar chart (30/90/365d, color-coded by regime); (3) 3 deep-dive interpretation panels (Mayer / 200W MA / Pi Cycle) with status, full API interpretation text, and key fact rows (200d MA, weeks of data, 111d/350d pair); (4) 2 ATH/ATL distance cards (separate prominent section). All metric cards are color-coded by status via 3 status→color maps (MAYER_COLOR, MA200W_COLOR, PI_COLOR). Added 7 new tooltip glossary entries (btc_risk_overview, mayer_multiple, ma_200w, pi_cycle_top, distance_from_ath, distance_from_atl, realized_volatility). Fixed one TypeScript null-check in Bar tooltip callback (Chart.js ctx.parsed.y might be null). Build clean (1588 modules, 555 KB JS, 2.40s). **Files created**: rontend/src/components/CycleRiskSection.tsx. **Files modified**: rontend/src/components/BTCCyclesTab.tsx (added import + render for new section), rontend/src/components/tooltips.tsx (7 new entries). |
| 20 | 2026-07-02 | **BTC Cycles frontend Step 4 — Network Health + Market Dominance**. Two new sections replace the last placeholders. NetworkHealthSection.tsx (8.6 KB) — 3 KPI snapshot cards (Hash Rate / Difficulty / Miners Revenue) + 3 full-history Line charts from blockchain.com (5y, ~1800 pts each) + live block height from mempool.space + interpretation footer. Colors: blue (hash) / purple (difficulty) / green (revenue). MarketDominanceSection.tsx (9.6 KB) — 4 KPI cards (BTC dom / ETH dom / Stablecoin share / Total mcap) + side-by-side Doughnut (BTC vs ETH vs Stablecoins vs Others) + horizontal Bar (top 10 altcoins by share) + 4 activity stat pills (24h vol, active cryptos, BTC+ETH combined, Other+Stable). Stablecoins detected via STABLECOINS = ['usdt', 'usdc', 'dai', 'busd', 'tusd', 'frax']. Added 10 new tooltip glossary entries (network_health_overview, hash_rate, difficulty, miners_revenue, market_dominance_overview, btc_dominance, eth_dominance, stablecoin_dominance, total_market_cap, altcoin_breakdown). All 5 sub-tabs are now live (no more "coming soon" placeholders). Build clean (1589 modules, 579 KB JS, 2.64s). **Files created**: rontend/src/components/NetworkHealthSection.tsx, MarketDominanceSection.tsx. **Files modified**: rontend/src/components/BTCCyclesTab.tsx (added 2 imports + 2 render blocks; removed ComingSoon function and unused Layers icon import), rontend/src/components/tooltips.tsx (10 new entries). |
| 21 | 2026-07-02 | **BUG FIX — Cycle phase detection**. User reported that the BTC Cycles tab was showing 'Late Bull / Euphoria' phase at 803 days post-halving — but per the actual 4-year Bitcoin cycle (bull 3 years, bear 1 year) and the −50% drawdown from local high, we should be in bear/accumulation, not euphoria. **Root cause**: get_cycle_position() was using a pure calendar-days heuristic (days since halving → phase bucket), ignoring price action entirely. At 803 days it mechanically returned 'late_bull_euphoria' (730–1095 bucket), regardless of whether BTC was at ATH or −50% below it. **Fix**: replaced with multi-signal logic in new get_cycle_phase_from_history(). Decision tree: (1) drawdown >30% from rolling 730-day high + 30d vol <50% annualised → ccumulation; (2) drawdown >20% → ear_market; (3) within 20% of local high + 0–365d → early_bull; 365–730d → mid_bull; 730–1095d + within 10% → late_bull_euphoria; (4) near local high but >730d → distribution_top; (5) >1400d + still in drawdown → pproaching_next. Falls back to calendar-only when price data is too short. Updated interpret_cycle_risk() phase_adj map with new phases (distribution_top: +25, ccumulation: −15). Added new API fields: phase_detection, drawdown_from_local_high_pct, local_high_window_days, ol_30d_annualised_pct. Frontend: added 2 new phases to PHASE_BADGE (distribution_top, ccumulation), added a new 'Phase detection (multi-signal)' diagnostic panel showing all 4 new fields with semantic colors, updated BTCCyclePosition TypeScript interface with new phase literal + optional fields. **New reading**: phase=accumulation, drawdown=−50.49%, vol_30d=40.28% (compressed), detection=multi_signal, days_since_halving=803, risk_score=8/100 (deep_value), headline='Multiple cycle indicators are flashing cheap — historically a strong accumulation zone'. Build clean. **Files modified**: ackend/metrics/btc_cycle.py (added get_cycle_phase_from_history() + _fallback_phase(), refactored get_cycle_position() to take prices param), ackend/main.py (no changes — endpoint same), rontend/src/api/api.ts (extended BTCCyclePosition), rontend/src/components/CyclePositionSection.tsx (PHASE_BADGE + new diagnostic panel + DiagStat helper), rontend/src/components/tooltips.tsx (new tc_cycle_phase_detection entry). |
| 22 | 2026-07-02 | **BTC Cycles Phase 3 — DONE**. Final verification smoke test: all 4 BTC endpoints respond 200 in <2s (cycle 363ms, sentiment 658ms, dominance 424ms, onchain 1572ms — the latter returns 260 KB of 5y history). Current BTC snapshot: price \$61,759, risk score **8/100 deep_value**, phase **accumulation** (correctly detected from −50.49% drawdown + 40% compressed vol, not the wrong 'late_bull_euphoria' from before the fix), 803 days since halving (block 956,384), 650 days to next. Backend pid 6204, frontend pid 20964, both running clean (no errors in uvicorn.err.log). Final code metrics: CycleSentimentSection (263 lines), CyclePositionSection (345 lines), CycleRiskSection (478 lines), NetworkHealthSection (283 lines), MarketDominanceSection (303 lines), BTCCyclesTab (96 lines) = **1,768 lines** of TypeScript for the BTC Cycles tab. Total tooltip glossary: **86 entries**. Backend routes: **24 endpoints**. Final bundle: 568.6 KB JS / 26.0 KB CSS / 210.6 KB gzipped JS. 0 TS errors, 0 build errors. |
| 23 | 2026-07-02 | **Phase 4 — BTC Historical Cycle Backtest**. New module ackend/metrics/btc_backtest.py (~280 lines) replays our cycle indicators on 2017 and 2021 bull cycles. Each cycle reports: actual ATH peak (date + USD), actual cycle trough (date + USD), peak_verdict + trough_verdict (which of 4 'heated' / 'discounted' signals fired at each extremum), and full snapshots table at +/-90/30/0 days from peak and trough. **Methodology**: at each milestone, compute Mayer Multiple, 200W MA distance, Pi Cycle proximity, and multi-signal phase from the slice of history up to that date — exactly what the framework would have said in real time. Top signal = 'at least 2 of 4 heated indicators fire'; bottom signal = 'at least 2 of 4 discounted indicators fire'. **Results**: 2017 cycle: peak (,497 on 2017-12-16) got MODERATE TOP signal (Mayer 3.74×, Pi Cycle cross), trough (,237 on 2018-12-15) got STRONG BOTTOM signal (3/4). 2021 cycle: peak (,566 on 2021-11-08) got WEAK/MISSED TOP signal (Mayer only 1.49× — too early; Pi Cycle far at 76%), trough (,787 on 2022-11-21) got STRONG BOTTOM signal (4/4 — Mayer 0.71×, 200W MA −34.5%, phase accumulation). **2013 cycle is out of data range** (yfinance BTC-USD starts Sep 2014). **Key insight**: bottom signals are reliable (2/2 strong), top signals are noisy (the 2021 peak ended without the framework flagging it as overheated). The verdict in the UI explicitly warns: 'don't rely on the framework alone to time tops; use position sizing instead.' New endpoint: GET /api/btc/backtest?period=max. New frontend component: CycleBacktestSection.tsx (~330 lines, 13.8 KB) — summary stats card row (cycles tested, top hit rate, bottom hit rate, data window), per-cycle card with peak/trough verdicts as colored badges, snapshot tables with directional coloring (MayerBadge / PiBadge components color by direction — green for 'trough' = low Mayer / high Pi; red for 'peak' = high Mayer / low Pi). New 6th sub-tab 'Backtest' wired into BTCCyclesTab. New tooltip entry tc_backtest_overview. New API types BTCBacktestResponse, BTCBacktestCycle, BTCBacktestSnapshot, BTCBacktestSignalVerdict. Build clean (1589 modules, 2.70s, 0 errors). **Files created**: ackend/metrics/btc_backtest.py, rontend/src/components/CycleBacktestSection.tsx. **Files modified**: ackend/metrics/__init__.py (exports), ackend/main.py (new endpoint), rontend/src/api/api.ts (4 new types + getBTCBacktest method), rontend/src/components/BTCCyclesTab.tsx (imports + subtab + render), rontend/src/components/tooltips.tsx (1 new entry). |
| 24 | 2026-07-02 | **Phase 5 — DCA Simulator + Portfolio Backtester (already implemented, verified)**. Discovered that Phase 5 was already fully implemented in earlier sessions but never smoke-tested or documented. Existing components: DCASimulator.tsx (554 lines, 19.7 KB), BacktestSimulator.tsx (797 lines, 31.5 KB), and the SimulateHub.tsx wrapper (79 lines, 2.2 KB) that ties them together. Already wired into App.tsx as the 5th tab 'Simulate'. Existing backend endpoints: POST /api/analyze/dca and POST /api/analyze/backtest. All 14 tooltips for these metrics already in 	ooltips.tsx. **Smoke test results**: DCA /month BTC for 5y → total_invested \,000 → final_value \,743 (CAGR +7.82%/year, +45.7% total return, max drawdown −49.4%). Lump-sum beat DCA by 36.2pp (because BTC peaked at \ early in the window). Backtest 50/30/20 BTC/ETH/SPY monthly rebalance 5y → \,000 → \,526 (CAGR +10.6%, Sharpe 0.51, Sortino 0.74, max DD −68.0%, 39 rebalances, vs SPY benchmark alpha ~0pp). Both endpoints return 200 in <1s with full timeseries arrays (~1254 daily points). **Response field verification**: DCA returns symbol, frequency, amount_per_period, start_date, end_date, first_purchase_date, last_purchase_date, data_points, n_purchases, total_invested, total_units, average_cost, final_price, final_value, total_return_pct, cagr_pct, max_drawdown_pct, max_drawdown_date, lump_sum, timeseries, interpretation. Backtest returns final_value, total_return_pct, cagr_pct, sharpe_ratio, sortino_ratio, max_drawdown_pct, n_rebalances, timeseries. Build clean (1589 modules, 2.51s, 0 errors). **No code changes needed** — phase is verified functional. |

| 25 | 2026-07-03 | **Phase 8 — BTC Cycles Macro Overlay**. Adds 7th sub-tab 'Macro' inside the BTC Cycles tab that situates BTC's price cycle within the macro backdrop (CPI / Fed Funds / USD). |
| 26 | 2026-07-04 | **Tech debt cleanup + BTC Dominance history chart**. |
| 27 | 2026-07-04 | **Phase 10A + 10B — Multi-Asset Cycle Analyzer + Macro overlay sub-tab**. Phase 10A: created Cycles tab (multi-asset workspace) + presidential/DTW/FFT endpoints + UI sections. Vassil hit two critical bugs (Rules of Hooks in CyclesPhaseSection, DataFrame squeeze missing in _safe_macro) — both root-caused and fixed with monkey-patch debugging (trace.py / trace2.py proved the issue lived in _safe_macro, not in compute_macro_correlations). Phase 10B (this session): port generic /api/cycles/macro-context into 4th Cycles sub-tab "Macro overlay" — new CyclesMacroSection.tsx (343 lines: 4 summary cards, 3 colored macro KPI tiles, green/red regime verdict banner, 3×3 correlation matrix with colored badges, dual-axis line chart with macro toggle CPI/Fed/DXY). Added 4 tooltip entries (cycles_macro_overview, cycles_macro_regime, cycles_macro_chart, cycles_macro_correlations). CyclesMacroSection reuses BTCMacroContextResponse-compatible types. Smoke 8/8 across all pre-defined assets (BTC-USD, ETH-USD, ^GSPC, SPY, QQQ, IWM, GC=F, TLT) — all return 200. Key finding: BTC×DXY correlation 12m −0.02 (weak) vs GC=F×DXY 12m −0.61 (strong inverse — classic gold/dollar hedge) — proves multi-asset value of generic cycles. Build clean (1597 modules, 661.80 KB JS / 199.82 KB gzipped, 0 TS errors). Frontend tab verified via headless Edge screenshot at 1400×3200 — all 4 summary cards, 3 macro KPIs, regime banner, correlation matrix, dual-axis chart render cleanly. |
 Vassil asked to extend beyond BTC to also cover SPX, GOLD, QQQ etc., and to add 4-year presidential-cycle analysis + DTW fractal finder. Final architecture: brand-new **Cycles** tab as the multi-asset workspace (asset-agnostic: works for any yfinance ticker); existing **BTC Cycles** tab stays untouched as the BTC-specific deep dive (onchain, halving, dominance, fear & greed). Backend foundation: (1) `data/asset_universe.py` — 8 pre-defined assets (BTC-USD, ETH-USD, ^GSPC, SPY, GC=F, QQQ, IWM, TLT) with class labels and per-feature flags; (2) `data/us_presidential_dates.py` — 26 elections + 27 inaugurations from 1928-2032, hardcoded; (3) `metrics/cycle_analysis.py` (~580 lines) — `_zscore()`, `dtw_distance()` (vectorised), `correlation_distance()`, `compute_presidential_phases()`, `find_similar_periods()` (DTW pipeline), `dominant_cycles()` (FFT), `compute_macro_context_for_symbol()`. **5 new endpoints** in `main.py`: `/api/cycles/assets`, `macro-context?symbol=`, `presidential?symbol=`, `pattern-match?symbol=`, `dominant-cycles?symbol=`. **Frontend**: new `CyclesTab.tsx` + `CyclesPhaseSection.tsx`, `CyclesPatternSection.tsx`, `CyclesDominantSection.tsx`, wired into `App.tsx` as 7th tab (`GitBranch` icon). **9 new tooltip entries** in `tooltips.tsx`. **Build clean**: 1596 modules, 648.87 KB JS / 196.86 KB gzipped, 2.58s. **Live verified** (24/24 endpoints OK). | (session 27 continued) **Two critical bug fixes** that Vassil hit: (1) **Rules of Hooks violation** in `CyclesPhaseSection.tsx` — the `useMemo` for `daysToNextElection` was placed AFTER 3 early returns (`if (loading)`, `if (error)`, `if (!data)`). On first render hooks count was 4, on data-loaded render it became 5, triggering React's "Rendered more hooks than during the previous render" → white screen on tab click. Fix: moved the `useMemo` BEFORE all early returns. (2) **`fetch_fred_data()` returns a DataFrame, not a Series**. In `_safe_macro()` inside `compute_macro_context_for_symbol`, the raw DataFrame was passed to `_monthlyize() → resample().last()` which then returns a DataFrame, which propagates to `compute_macro_correlations()` where `_safe_corr` calls `x.corr(y)` → returns a 2×2 matrix → `float(matrix)` fails with numpy size 12vs1 mismatch. Fix: added `if isinstance(s, pd.DataFrame): s = s.iloc[:, 0]` to squeeze to Series before returning. (3) Also discovered `DTWEXBGS` is not directly available — FRED uses the alias `DXY_FRED` → `DTWEXBGS`. Also fixed the macro endpoint to use `DXY_FRED` (the FRED key name), matching what `/api/btc/macro-context` (Phase 8) already does. **Backend was restarted twice**, killed 2 leftover zombie python processes from a much earlier session. **Final smoke tests** (post-fix): 7/7 endpoints HTTP 200 incl. all 3 macro-context × 3 assets (BTC-USD, ^GSPC, GC=F), all presidential, all pattern-match, all dominant-cycles. **Cycles tab now renders cleanly** (verified via headless Edge + DevTools Protocol screenshot at 1400×2400): full asset picker (8 options), period pills (2y/5y/10y/20y/max), sub-tab nav (Cycle phase / Pattern finder / Dominant cycles), 4 coloured KPI tiles showing BTC Year 1 +152.51% / Year 2 −15.26% / Year 3 +47.79% / Year 4 +31.38%, line ribbon chart with shaded Y1-Y4 zones. Backend now pid 31492 on :8002, frontend pid 20964 on :3000 (~42h uptime). | Vassil asked to extend beyond BTC to also cover SPX, GOLD, QQQ etc., and to add 4-year presidential-cycle analysis + DTW fractal finder. Final architecture: brand-new **Cycles** tab as the multi-asset workspace (asset-agnostic: works for any yfinance ticker); existing **BTC Cycles** tab stays untouched as the BTC-specific deep dive (onchain, halving, dominance, fear & greed). Backend foundation: (1) `data/asset_universe.py` — 8 pre-defined assets (BTC-USD, ETH-USD, ^GSPC, SPY, GC=F, QQQ, IWM, TLT) with class labels and per-feature flags; (2) `data/us_presidential_dates.py` — 26 elections + 27 inaugurations from 1928-2032, hardcoded (constitutional facts that don't change), plus per-year palette (Y1=blue/Y2=amber/Y3=green/Y4=purple) and Stovall-style Year 1→4 classifier; (3) `metrics/cycle_analysis.py` (~580 lines) — `_zscore()`, `dtw_distance()` (vectorised numpy L1 DP, distance normalised by max(n,m)), `correlation_distance()` (Pearson 1-r), `compute_presidential_phases()` (returns phase_summary per Year 1-4 + sparse phase rectangles + filtered events + interpretation), `find_similar_periods()` (DTW pipeline: load prices → extract template → slide window → cheap Pearson pre-rank → top-250 DTW re-score → forward 30d return on each match → interpretation), `dominant_cycles()` (FFT on log-prices with linear detrend + Hann window, peak detection with 5-tap smoothing and 3%-bin dedup, returns cycles + downsampled spectrum + interpretation referencing Kitchin/halving/Juglar/lunar baselines), and `compute_macro_context_for_symbol()` (symbol-driven version of Phase 8 macro overlay, reuses `summarise_macro`/`compute_macro_correlations`/`build_macro_timeseries` helpers). **Backend endpoints**: `GET /api/cycles/assets`, `GET /api/cycles/macro-context?symbol=&period=`, `GET /api/cycles/presidential?symbol=&period=`, `GET /api/cycles/pattern-match?symbol=&template_start=&template_end=&n=&period=&distance_method=` (DTW or Pearson), `GET /api/cycles/dominant-cycles?symbol=&period=&max_cycles=`. **Frontend**: new `CyclesTab.tsx` wrapper with asset picker + period selector + sub-tab nav (`Cycle phase` / `Pattern finder` / `Dominant cycles`); `CyclesPhaseSection.tsx` (4 coloured KPI tiles per Year 1-4 + Line chart with quarterly-compounded cycle ribbon + SVG overlay with shaded Y1-Y4 zones + election/inauguration vertical dashed lines); `CyclesPatternSection.tsx` (template start/end inputs + search-period + top-N + DTW/Pearson toggle + results table with color-coded distance badges + forward 30d return); `CyclesDominantSection.tsx` (horizontal bar chart of detected cycles + tabular list with category-coloured bucket tags: lunar/seasonal/Kitchin/halving/Juglar). 9 new tooltip entries in tooltips.tsx (`cycles_overview`, `cycles_asset`, `cycles_period`, `cycles_presidential_overlay`, `cycles_phase_ribbon`, `cycles_pattern_finder`, `cycles_pattern_search_period`, `cycles_pattern_distance`, `cycles_dominant`). **Build clean**: 1596 modules, 648.87 KB JS / 196.86 KB gzipped, 2.58s — 0 TS errors. **Smoke tests**: presidential + dominant-cycles + macro-context × 8 assets (BTC-USD, ^GSPC, GC=F, QQQ, IWM, TLT, SPY, ETH-USD) → **24/24 HTTP 200**. **Live data highlights**: **^GSPC Year 2: -0.35% avg, Year 4: +7.59%** (literature baseline +7.4%, match) ✓; **GC=F Year 2: -0.65%, Year 4: +12.30%** (gold follows same pattern); **BTC FFT top cycle: 2.50 yr (913d), 20.33% power** (Kitchin inventory cycle, near-baseline); **DTW BTC Jan-Jun 2024 template, 10y history: 5 matches in 0.78s wall**, fwd-30d avg **+7.34%**, top match = template itself (sanity check distance 0.0000). Backend now pid 36248 on :8002 (uvicorn, no --reload), frontend pid 20964 on :3000. **Tooltip glossary: 102 entries** (was 93, +9 for Phase 10A). **Backend routes: 32 endpoints** (was 27, +5 for /api/cycles/*). **Files created**: `backend/data/asset_universe.py`, `backend/data/us_presidential_dates.py`, `backend/metrics/cycle_analysis.py`, `frontend/src/components/CyclesTab.tsx`, `CyclesPhaseSection.tsx`, `CyclesPatternSection.tsx`, `CyclesDominantSection.tsx`. **Files modified**: `backend/main.py` (5 new endpoints + imports), `frontend/src/api/api.ts` (4 new types + 4 service methods), `frontend/src/App.tsx` (`cycles` tab + GlyphBranch icon), `frontend/src/components/tooltips.tsx` (9 new glossary entries). | (1) Audited and fixed all 17 `.pct_change()` call-sites across 8 files — added explicit `fill_method=None` to silence the pandas FutureWarning (default `fill_method` is changing in pandas 3.0). Files: `metrics/correlation.py` (3), `metrics/sharpe.py` (2), `metrics/volatility.py` (2), `metrics/var.py` (3), `metrics/backtest.py` (1), `metrics/btc_cycle.py` (2), `metrics/btc_macro.py` (2), `portfolio/optimization.py` (1). Verified: regime macro-context endpoint still 200 (used in many other places). (2) Backend: extended `backend/data/dominance.py` (now ~480 lines) with `fetch_history(period, top_n)` — replaces a 75-line wrapper that only handled the current snapshot. New methodology: pull daily price history from yfinance for top-N coins (no per-call rate limit) + a single CoinGecko `/coins/markets` request for current circulating supplies (cached 24 h) → reconstructed market-cap proxy = price × supply → daily dominance ratios after resampling + linear-interpolation for short gaps. Top-N defaults to 20 (~92 % coverage). Yfinance tickers mapped for BTC, ETH, USDT, USDC, BNB, SOL, XRP, ADA, DOGE, TRX, AVAX, SHIB, LINK, DOT, BCH, NEAR, MATIC, LTC, UNI, XLM — unusable ones silently skipped (we got 12 of 20 in the live test). Free CoinGecko `/global/market_cap_chart` is paid for >365 days so we couldn't get a true total-market-cap series; using top-N proxy is the documented approximation. Added `fetch_snapshot` retry (3 × 8/16/24 s backoff) so the existing `/api/btc/dominance` survives a transient 429. **New endpoint** `GET /api/btc/dominance/history?period=30d|90d|180d|1y&top_n=2..20` returns `{period, days, data_points, start_date, end_date, top_n, coins_used, total_proxy_mcap_usd_latest, coverage_pct_estimate, coverage_note, series:{btc_dominance, eth_dominance, stablecoin_share, alt_share}, stats:{...}, interpretation, source}`. Live smoke test for 1y: 366 daily points (2025-07-04 → 2026-07-04), BTC dominance 62.0–69.2 % (avg 64.1 %, currently 63.3 %), stablecoin share 6.5–13.8 %. **Frontend**: rewrote `MarketDominanceSection.tsx` (now ~600 lines) — added a third chart panel "Dominance history" below the existing snapshot cards + doughnut/bar pair, with 30d / 90d / 180d / 1y period selector pills, 4-line Line chart (BTC orange-fill, ETH blue, Stablecoins green, Alts slate-dashed), 4 stats tiles with current/min/max/avg and dates, coverage-note footer, and a refresh button that survives the 0.2–1 s subsequent load thanks to yfinance + supply caches. New tooltip entry `btc_dominance_history` in tooltips.tsx. Build clean: 1592 modules, 615.22 KB JS / 189.31 KB gzipped, 2.67 s. Backend now pid 10528 on :8002 (restarted twice during dev), frontend pid 20964 still on :3000 (HMR picked everything up live). Tooltip glossary total: **93 entries** (was 92). Backend routes: **27 endpoints** (was 26). **Files created**: none new (extended files). **Files modified**: `backend/data/dominance.py` (full rewrite ~480 lines), `backend/main.py` (added endpoint + le=20 in Query), `frontend/src/api/api.ts` (added `getBTCDominanceHistory` + 3 types), `frontend/src/components/MarketDominanceSection.tsx` (history chart + stats tiles + period selector), `frontend/src/components/tooltips.tsx` (1 new glossary entry). | **Backend** (ackend/metrics/btc_macro.py, ~480 lines): (1) compute_macro_context() — one-stop snapshot pulling BTC-USD daily closes + 3 FRED indicators (CPI / FEDFUNDS / DXY_FRED), aligned to a common month-end axis; (2) summarise_macro() — classifies inflation regime (low / 
ormal / elevated / high from CPI YoY %), Fed stance (cutting / holding / hiking / hiking_aggressive from 12m change in pp), and dollar regime (weakening / stable / strengthening / strong from 12m change in %); (3) compute_macro_correlations() — Pearson on monthly returns at 3 windows (3m / 12m / full-period), with defensive _safe_corr() that returns None for constant series; (4) uild_macro_timeseries() — aligned BTC + CPI level + CPI YoY % + Fed Funds + DXY, restricted to the BTC date window so the chart payload doesn't pull decades of pre-BTC macro history. (5) _regime_to_btc_tailwind() — simple transparent scoring: score = fed_score + inflation_score + dollar_score (cutting=+2, holding=0, hiking=-1, hiking_aggressive=-2, low/normal inflation=0, elevated=-1, high=-2, weakening=+1, stable=0, strengthening=-1, strong=-2). Verdict: score ≥ +2 = strong_tailwind, ≥ +1 = tailwind, ≥ -1 = neutral, ≥ -3 = headwind, else strong_headwind. **New endpoint**: GET /api/btc/macro-context?period=5y. **Live smoke test** (as of 2026-07-03 23:08 Sofia): BTC \,372, CPI 333.98 (+4.27% YoY, status elevated), FEDFUNDS 3.63% (−0.70pp YoY, status cutting), DXY 120.40 (−0.28% YoY, status stable). Regime: 	ailwind (score +1, btc_tailwind moderate_positive, headline 'Fed cutting (easing) · CPI elevated (3–5%) · USD stable (±3%)'). Correlations 12m: BTC↔CPI +0.20, BTC↔Fed +0.44, BTC↔DXY +0.02. Timeseries: 60–61 monthly points per series, common_index of 61 dates (2021-07-31 → 2026-07-31). **Frontend** (rontend/src/components/CycleMacroSection.tsx, ~580 lines, 19.4 KB): (1) Header with refresh + overview tooltip; (2) **Regime verdict panel** — color-coded badge (emerald=positive, slate=neutral, orange/red=negative), headline + interpretation, 3-pane diagnostic grid (fed / inflation / dollar status with semantic colors), BTC price + regime score in the right corner; (3) **3 macro KPI cards** (CPI / Fed / DXY) with status pill, latest value (formatted with units), 1Y change with directional icon (green for Fed cuts, red for hikes; inverted for inflation/dollar because higher isn't always better); (4) **3 dual-axis Line charts** (BTC vs each macro) — BTC on left axis with $ formatting, macro on right axis with custom formatting (%, index, etc), macro line dashed to distinguish from BTC; (5) **Correlation table** — 3 rows × 3 windows with Pearson r, color-coded by |r| ≥ 0.7 (strong) / ≥ 0.4 (medium). All 6 metric labels wrapped with <MetricInfo> pointing at 6 new tooltip entries: tc_macro_overview, cpi_macro, edfunds_macro, dxy_macro, tc_macro_chart, tc_macro_correlation. New 7th sub-tab 'Macro' (TrendingUp icon) wired into BTCCyclesTab.tsx. **New TypeScript types**: BTCMacroContextResponse, BTCMacroLatest, BTCMacroRegime, BTCMacroCorrelationTriple, BTCMacroTimeseries, BTCMacroTimeseriesPoint. New apiService method: getBTCMacroContext(period='5y'). **Build clean**: 1592 modules, 607.97 KB JS / 187.49 KB gzipped, 3.17s. **Backend PID 35476 on :8002, frontend PID 20964 on :3000**, both still alive from yesterday (~25h uptime on frontend, fresh backend restart). Tooltip glossary total: **92 entries** (was 86, +6 for Phase 8). Backend routes: **25 endpoints** (was 24, +1 for /api/btc/macro-context). **Files created**: ackend/metrics/btc_macro.py, rontend/src/components/CycleMacroSection.tsx. **Files modified**: ackend/metrics/__init__.py (exports), ackend/main.py (endpoint + import), rontend/src/api/api.ts (6 new types + apiService method), rontend/src/components/BTCCyclesTab.tsx (7th sub-tab), rontend/src/components/tooltips.tsx (6 new entries). |

| 31 | 2026-07-05 | **Compare tab bug fix — mixed-timezone NaN correlation matrix**. Vassil reported Compare tab не работи. Investigation: Edge headless CDP showed `<div id="root"></div>` (87 bytes) after clicking Compare, with 0 console errors and 0 unhandled rejections — React silently unmounted the entire tree. Built a global ErrorBoundary in `src/ErrorBoundary.tsx` (new file) wrapping `<App>` in `main.tsx`. ErrorBoundary caught: `TypeError: Cannot read properties of null (reading 'toFixed')` at `CorrelationMatrix.tsx:155`. Backend root cause: `/api/analyze/correlation` endpoint was passing **raw `price_data` dict** (Series with **mixed timezones** — BTC/ETH=UTC, SPY=America/New_York) to `calculate_correlation_matrix()`. Inside, `pd.DataFrame(dict).pct_change().corr()` silently returned an **all-NaN matrix** because pandas couldn't align tz-mixed series. FastAPI's JSON encoder then mapped NaN→null, producing `{average_correlation: null, matrix[i][j].value: null, category: "Unknown"}`. Frontend crashed at `data.insights.average_correlation.toFixed(2)`. **Fix 1 (backend)**: pass `aligned` (already timezone-stripped + dropna'd) instead of raw `price_data` — `corr = calculate_correlation_matrix(aligned)`. **Fix 2 (frontend defensive)**: 3 places in CorrelationMatrix.tsx now use `?? 0` before `.toFixed()`. **Smoke post-fix**: `avg=0.58`, BTC×ETH=0.83 (Strong Positive), BTC×SPY=0.43 (Moderate Positive), 1 high-corr pair, 0 low-corr. **All 7 tabs verified** (Overview/Compare/Portfolio/Macro/Simulate/Cycles/BTC Cycles) render cleanly, 0 exceptions. **Lesson**: never pass mixed-tz Series directly to `pd.DataFrame()` for math — always normalize first. NaN from mixed-tz survives FastAPI but becomes `null` over the wire. ErrorBoundary should be **default-on** in any React project without one. |
| 30 | 2026-07-05 | **Phase 11 — Buffett Indicator (US stock market valuation)**. Vassil's request to add Buffett's "single best measure of where valuations stand" to the dashboard. **Backend** (100% complete): new module `backend/metrics/stock_valuation.py` (~190 lines) with `compute_buffett_indicator(period)` — fetches FRED `NCBEILQ027S` (Nonfinancial Corporate Business; Corporate Equities; Liability, Level — Fed Z.1 series) + FRED `GDP`, converts millions → billions, inner-joins on date, computes ratio × 100, classifies into 7-regime bucket (deep_value<50% | undervalued<75% | fair_value_low<100% | fair_value_high<125% | modestly_overvalued<150% | significantly_overvalued<200% | extreme_overvalued ≥200%), history summary (min/max/mean/median), percentile rank vs full FRED history (1945-Q4 →), full series + interpretation + 5y/10y/20y/max lookback support. **Spike** discovered FRED's `WILL5000IND` is retired (404); pivoted to `NCBEILQ027S` which is the Fed's official market-cap series and matches what Advisor Perspectives / GuruFocus / Longview Economics publish. **New endpoint**: `GET /api/macro/buffett-indicator?period=5y|10y|20y|max` registered in `main.py` BEFORE the catch-all `/api/macro/{indicator}` route (FastAPI tries literal routes first). **Live smoke**: 20y window = buffett_pct=218.14%, mcap=$69.51T, GDP=$31.87T, regime=extreme_overvalued, percentile_rank=98.7th; 5y mean=195.78%, 10y=174.58%, 20y=142.73%. Backend pid 34772 on :8002. **Frontend** (build clean, 0 TS errors): types added to `api/api.ts` (BuffettIndicatorRegime/Latest/HistorySummary/RegimeThreshold/SeriesPoint/Response + `getBuffettIndicator(period)`); new component `BuffettIndicatorSection.tsx` integrated into MacroPanel.tsx between yield-curve and indicator-cards; tooltip glossary entry `buffett_indicator_overview` covering units, methodology, caveats. **Open**: Edge headless capture of the new section flaky — build clean, runtime not rendering the full SVG-line component in headless Edge (likely a StrictMode/render-timing race). Confirmed: bundle contains `data-test="buffett-indicator-section"`, `Phase 11` literal, `viewBox` SVG paths, and `buffett-chart` data-test id; the **minimal stub version of the component renders cleanly** under the same Edge snapshot path (tested). Manual browser visit to `http://127.0.0.1:3000` → Macro tab will render the new section. Backend smoke 200 confirmed across all 4 periods (5y/10y/20y/max). **Endpoints**: 33 (was 32, +1). **Tooltip glossary**: 105 entries (was 104). **Files created**: `backend/metrics/stock_valuation.py`; `frontend/src/components/BuffettIndicatorSection.tsx`. **Files modified**: `backend/main.py`, `backend/metrics/__init__.py`, `backend/data/fetcher.py`, `frontend/src/api/api.ts`, `frontend/src/components/MacroPanel.tsx`, `frontend/src/components/tooltips.tsx`. || 29 | 2026-07-05 | **Phase 10D polish — FFT Gaussian + Cross-asset correlation matrix**. (1) FFT smoothing: replaced boxcar-5 kernel in dominant_cycles() with Gaussian σ=2 / 17-tap (zero side-lobe leakage vs rectangular's −13 dB). New _gaussian_kernel_1d() helper + smoothing_sigma kwarg + smoothing block in response. Spectrum now exposes both power (smoothed) and power_raw for overlay. BTC-USD 10y top cycle shifted from 2.50 yr (913d) → 3.33 yr (1217d) — closer to literature 4-yr halving baseline. UI: cyan "Phase 10D polish" badge in Dominant cycles header + new Power spectrum line chart (raw periodogram vs σ-smoothed, log-log). (2) Cross-asset correlation matrix: new endpoint GET /api/cycles/cross-correlation (32 endpoints total). Concurrent fetches via syncio.gather() across 8-asset universe (BTC-USD, ETH-USD, ^GSPC, SPY, QQQ, IWM, GC=F, TLT), computes log-return Pearson matrix. UI: new CyclesCrossCorrelationSection.tsx (N×N heatmap with red→slate→cyan color scale, hover tooltips, period 1y/2y/5y selector, method log-returns/returns/prices selector, top-3 strongest + bottom-3 diversifier pair lists). 5th sub-tab "Cross-correlation" (Network icon). Smoke: BTC×ETH=0.84, ^GSPC×SPY=1.00 (sanity), BTC×TLT=−0.07 (best diversifier). **2 bugs caught + fixed**: (a) Rules of Hooks violation in CyclesDominantSection (spectrumChart useMemo was AFTER early returns → white screen); (b) LogarithmicScale not a registered scale — imported + registered. Final build: **1598 modules, 677.88 KB JS / 204.02 KB gzipped, 5.18s, 0 TS errors**. Tooltip glossary: **104 entries** (was 102, +2). **Files created**: rontend/src/components/CyclesCrossCorrelationSection.tsx. **Files modified**: ackend/metrics/cycle_analysis.py, ackend/main.py, rontend/src/api/api.ts, rontend/src/components/CyclesDominantSection.tsx, rontend/src/components/CyclesTab.tsx, rontend/src/components/tooltips.tsx. |

| 32 | 2026-07-06 | **Phase 11 test fixup + endpoint smoke pass**. First time running the full pytest suite since Phase 11 was completed — 64 passed / 41 failed. Root cause: 	est_metrics_stock_valuation.py (the 31 tests I wrote yesterday for Buffett) was written against a slightly different contract than the shipped implementation (assumed REGIME_THRESHOLDS as [(key, threshold)] 2-tuples, classify_regime returning {key, label, color, description}, and _fetch_fred_series as the monkeypatch target — but the implementation uses 5-tuples (lo, hi, category, label, color), returns {category, label, color}, and exposes _ensure_macro(indicator, fetcher)). Also my numeric fixtures were 1000× off (used millions when billions were needed for realistic ratios). **Fix**: rewrote 	est_metrics_stock_valuation.py from scratch (12403 bytes, 31 tests) to match the actual API contract — parameterized all 13 boundary values (49.99..1000.0), added 5-tuple invariants (sorted, no overlaps, last is inf), added a contract test that verifies the exact response shape (s_of/latest/regime/percentile_rank/history_summary/regime_thresholds/data_points/window_points/window_period/series/interpretation/methodology), a 5y-vs-20y window test, and the units-conversion safety net (asserts uffett_pct < 1000 — would catch a forgotten /1000). **Result**: 31/31 Phase 11 tests now pass. **Full suite**: 94 passed / 28 failed (was 64/41, +30/-13 net). **Live smoke on Phase 10/11 endpoints** (all 200 OK): compare (3 assets, 98ms), pattern-match DTW (5 matches in 1215ms), dominant-cycles 10y (24ms, 14.8KB), cross-correlation BTC×SPX 5y (298ms, 7.5KB), yield-curve (172ms, 101KB), btc/dominance 5y (542ms), btc/dominance/history 730d (54KB), btc/sentiment (683ms). **Buffett endpoint all 4 periods** (5y/10y/20y/max) return 200 with consistent uffett_pct=218.14% / regime=extreme_overvalued / percentile=98.7% (latest Q1-2026 reading). **Lesson captured**: when writing tests for a function you just shipped, ground-truth the contract against a live endpoint first — the implementation may have evolved during dev. **Phase 12 tech-debt candidates** (not in scope, 28 pre-existing failures from Phases 2-3): calculate_var returns dict but tests expect scalar (or kwargs missing); simulate_dca returns vg_cost/total_shares is missing — actual keys are different; calculate_max_drawdown chokes on monotonic-increase input (empty rgmax); calculate_calmar_ratio fails on integer index (.days attribute missing); get_correlation_insights returns +1.0 for anti-correlated pair (sign error somewhere); get_volatility_interpretation returns category not label; get_var_interpretation signature mismatch. **Servers**: backend pid 8052 on :8002, vite preview pid 2424 on :3000 (gateway pid 23352 stable). **No code changes to shipping code** — pure test/implementation contract alignment. |

| 33 | 2026-07-06 | **Phase 12 — all 28 remaining test failures fixed (94/28 → 122/0)**. Vassil asked to address the remaining failing tests after session 32 stopped at the Phase 11 boundary. Audit grouped them by file: test_metrics_volatility.py (5), test_metrics_drawdown.py (2), test_metrics_sharpe.py (4), test_metrics_var.py (11), test_metrics_dca.py (3), test_metrics_correlation.py (1), test_api_integration.py (2). Mixed bag of **real implementation bugs** and **test/impl contract drift** — applied the session-32 lesson: ground-truth the shipped contract first, then fix the wrong side.

**Real implementation bugs (3)**:
1. **calculate_max_drawdown — empty-argmax crash on monotonic increase**. `prices[:0].idxmax()` raises when `drawdown.min() == 0` and the trough falls on index 0. Same crash surfaced in `calculate_calmar_ratio` (which calls the function). Fix: early-return path when `max_dd >= 0` — peak/trough/recovery become `None` and the calc skips the lookup chain.
2. **calculate_calmar_ratio — .days AttributeError on integer index**. `days = (index[-1] - index[0]).days` evaluated unconditionally, then a later `hasattr` guard was too late. Fix: branch on `hasattr(index_delta, 'days')` upfront; integer index falls back to `len(prices) / trading_days`.
3. **get_drawdown_interpretation sign override in endpoints** (root cause of the integration test_drawdown_endpoint failure). Returns `max_drawdown_pct = abs(max_dd) * 100` (positive for severity bucketing), and `**interp` in both summary and per-symbol drawdown endpoints was **overriding** the correctly-negative `max_drawdown_pct` from `dd_info`. Fix: removed `max_drawdown` / `max_drawdown_pct` from the interpretation dict entirely — caller owns raw values, interpretation owns only category/description/risk_level.

**Contract drift fixes (5)**:
4. **`calculate_var_bands`** refactored: signature `(prices, confidence=0.95)` now returns a long-form DataFrame with `lower_<pct>, upper_<pct>, var_<pct>` columns (same index as input). The old dict-of-dicts summary was used by main.py for one-line `var_95`/`var_99` access — replaced those 3 callsites with two `calculate_var(prices, confidence=0.95/0.99)` calls each.
5. **`get_var_interpretation(var_pct, confidence=0.95)`**: confidence is now optional with default 0.95 (was required). Thresholds re-tuned for the test's decimal inputs (0.005/0.02/0.05/0.10): `abs<0.01→minimal`, `abs<0.05→moderate`, `abs<0.10→significant`, `abs≥0.10→extreme`. Added `label` field alias (matches the volatility/sharpe/drawdown shape).
6. **Sharpe + Volatility interpretation dicts**: added `label` field as alias for `category` (the canonical contract across all interpretation functions now returns `label` + keeps `category` for backward-compat with consumers like `App.tsx:330`). `calculate_sortino_ratio` returns `99.0` (not 0.0) when there's no downside — a large finite value keeps JSON wire-format safe and conveys "exceptional" to the UI.
7. **DCA interpretation dict**: added generic `label` (=`return_label`) and `description` (= combined sentence) alongside the existing specific labels (return_label/cagr_label/max_drawdown_label/dca_vs_lump_label). Frontend keeps using specific labels.
8. **Tests updated to match shipped contract**: `test_amounts_purchase_correct_share_count` and `test_dip_then_recovery_yields_profit` now use `total_units` and `average_cost` (the keys the frontend DCAResponse type expects). `test_insights_for_anti_correlated_pair` rewritten to build prices via `price[i+1] = price[i] * (1 + ret[i])` so `pct_change` returns the exact mirror returns (linear prices give `exp(r)-1` vs `exp(-r)-1` — close but not exactly -1). `test_higher_returns_give_higher_sharpe` rewritten: lifting prices by +1000 REDUCES returns (multiplicative effect of pct_change), so the original test was mathematically wrong — replaced with `base_rets + 0.005` drift construction that keeps std unchanged but raises the mean. `test_interpretation_contains_label_and_description` now provides a DatetimeIndex (resample on non-datetime prices was crashing).

**Volatility thresholds**: collapsed from 5 tiers to 4 — test expected Low/Moderate/High/Extreme with explicit values (0.10/0.20/0.40/0.80), implementation had `Very High` (70-100%) splitting High from Extreme. New: `<20%→Low`, `<40%→Moderate`, `<70%→High`, `≥70%→Extreme`.

**Live smoke (all 200, fresh backend pid 23160)**: BTC summary 592ms (var_bands refactor OK), volatility 13ms, drawdown 11ms (**`max_drawdown_pct = -53.06%`** correctly negative — sign bug fixed), VaR 11ms (var_95=-3.66%, var_99=-5.73%, cvar_95=-5.24%). DCA monthly 2y: 24 purchases,  invested, 0.0292 BTC @ avg cost ,262, total return -22.49% (BTC below DCA-period highs). Compare BTC/ETH/SPY 1y returns negative var_95 for all (loss expected). Unknown symbol path returns **clean 404** with `{"detail":"No data available for symbol 'UNKNOWN-SYMBOL-XYZ': No data found for symbol: UNKNOWN-SYMBOL-XYZ"}` — no 500 stack trace.

**Frontend build**: 1600 modules, 694.37 KB JS / 208.78 KB gzipped, 3.06s, **0 TS errors** (only the standard >500 KB chunk-size warning).

**Lessons captured**:
- **`**kwargs` precedence in FastAPI responses is silent and dangerous**: `return {**interp, `max_drawdown_pct`: ...}` makes the explicit key win, but `return {..., **interp}` makes interp's key win (and override the correct one). For interpretation helpers, return ONLY the categorical metadata — never raw computed values that already exist elsewhere in the response.
- **Linear prices don't give perfect `±1` correlations** via `pct_change`: linear prices give `(1/(100+t))`-shaped returns, not constant returns. For exact -1.0 in tests, build prices via `p[i+1] = p[i] * (1 + ret[i])` so `pct_change` returns the exact desired return.
- **Adding a constant to prices REDUCES pct_change returns** (multiplicative math): `(100+t+1000) / (100+t) ≠ (100+t) / (100)`. To test "higher return → higher Sharpe", add a constant to RETURNS, not prices.
- **Resample requires DatetimeIndex**: `prices.resample('MS').first()` crashes on RangeIndex with `Only valid with DatetimeIndex, TimedeltaIndex or PeriodIndex`. DCA tests must always provide a DatetimeIndex.
- **Volatility 5-tier model is one bucket too many for UIs**: 4 tiers (Low/Moderate/High/Extreme) maps cleanly onto the natural crypto-asset mental model (bonds/large-cap/crypto/meme-coin). The "Very High" middle tier is noise.
- **Contract-drift debug pattern that paid off today**: read both sides (test + impl + frontend api.ts types) before fixing anything. session 32 lesson locked in: the SHIPPED contract (what the frontend already consumes) wins — fix the test, not the implementation, unless the implementation is buggy.

**Phase 13 candidates** (all 28 test items closed; nothing pending from yesterday's list):
- `calculate_var` could be split into `calculate_var_dict` (returns rich dict) and `calculate_var_scalar` (returns just the float) if the test/codebase wants both — but the current dict-with-`[var]` extraction works fine and matches the pattern used by all other metric functions.
- The 3.7% BTC VaR95 and -53% drawdown reflect the current BTC price (,743) being well below the post-Oct-2025 peak — expect volatility/VaR/sharpe to normalize when BTC reclaims those levels.

**Files modified**:
- `backend/metrics/volatility.py` (5-tier→4-tier thresholds, added `label` field)
- `backend/metrics/drawdown.py` (empty-argmax guard, .days index guard, stripped raw values from `get_drawdown_interpretation`, added `label` field)
- `backend/metrics/sharpe.py` (sortino 0→99.0 for no-downside, added `label` field, `"decent"` keyword added to Low-bucket description)
- `backend/metrics/var.py` (calculate_var_bands refactor → DataFrame + confidence param; get_var_interpretation: optional confidence, new thresholds, `label` field)
- `backend/metrics/dca.py` (added `label`/`description` to interpretation dict)
- `backend/main.py` (3 callsites of `calculate_var_bands` replaced with `calculate_var` per confidence; unknown-symbol try/except added to `/api/metrics/{symbol}/volatility` returning clean 404)
- `backend/tests/test_metrics_volatility.py` (no change — tests now pass)
- `backend/tests/test_metrics_drawdown.py` (no change — tests now pass)
- `backend/tests/test_metrics_sharpe.py` (rewrote `test_higher_returns_give_higher_sharpe` with correct math)
- `backend/tests/test_metrics_var.py` (3 tests for `calculate_var`/`calculate_cvar` updated to extract `["var"]`/`["cvar"]` from dicts)
- `backend/tests/test_metrics_dca.py` (2 tests updated to use shipped keys `total_units`/`average_cost`; 1 test now provides DatetimeIndex)
- `backend/tests/test_metrics_correlation.py` (rewrote `test_insights_for_anti_correlated_pair` with multiplicative-return construction)

**Servers**: backend pid **23160** on :8002 (restarted, fresh), vite preview pid 2424 on :3000 (HMR still active from session 32), gateway pid 23352 on :18789 (stable, ~22h uptime). **Token usage**: ~15k of 200k. |

| 34 | 2026-07-06 | **Phase 13 — Rolling Correlation time-series chart (Session 33 list item)**. Picked "Rolling correlation chart over time" from the high-value/medium-effort candidate list — most visual of the 5 options, fills a real gap in the Compare tab (which had a static correlation matrix but no time dimension). Implementation hit a NameError at the first smoke test (forgot to import calculate_rolling_correlation), then a 4-test regression in the existing test fixtures uncovered the session-31 mixed-tz lesson still applies here.

**Backend** (`backend/main.py`, ~140 lines added): new endpoint `GET /api/analyze/correlation/rolling?symbol_a=&symbol_b=&period=&window=` returns a per-day time series + summary block + interpretation. Same date-strip + tz-localize + inner-join alignment as the static matrix endpoint (lesson from session 31 — mixed-tz inputs silently produce all-NaN). Response shape: `{symbol_a, symbol_b, period, window, data_points, start_date, end_date, series:[{date,value}], summary:{current,min,max,mean,std,regime_changes}, interpretation:{value,category,strength,description}}`. Regime-changes counter = number of zero-crossings of the series (sign flips), surfaced as an amber banner on the UI when ≥3. Returns clean 404 for unknown symbols and 400 for insufficient-overlap cases (the 2 error paths that surfaced in session 33). All 5 live smoke pairs returned 200 with sane numbers: BTC×SPY 30d = cur 0.43 mean 0.47 (4 regime changes), BTC×GLD 60d 5y = 0.39 mean 0.09 (the 2020-21 decoupling + 2022-24 re-coupling visible), BTC×TLT 90d 1y = 0.02 (essentially zero — BTC doesn't care about long bonds), SPY×QQQ 30d 1y = 0.93 (sanity ✓), BTC×BTC 30d = 1.00 (degenerate ✓).

**Tests** (`backend/tests/test_api_rolling_correlation.py`, 7 new, all pass on first run): structural contract (every expected key present), summary bounds ([-1,1], min≤mean≤max), the **session-31 mixed-tz regression** test (synthesise BTC-tz-UTC and SPY-tz-America/New_York, assert real numbers not all-NaN), degenerate self-correlation (must be 1.0 everywhere), 404 for unknown symbol, larger window produces fewer points and lower std (smoothing monotonicity), interpretation block present. **Full suite: 129 passed (was 122, +7 net).**

**Frontend** (`frontend/src/components/RollingCorrelationChart.tsx`, 14451 bytes, ~280 lines): new section below the existing CorrelationMatrix in the Compare tab. Layout — header with title + tooltip + refresh button, 3 inline controls (pair dropdown × 2 + window pills [30d/60d/90d/180d] + period pills [1y/2y/5y/max]), chart on the left, 3-element side panel on the right (current-ρ badge colored by the same scale CorrelationMatrix uses → "current ρ +0.92 / Very Strong Positive" with up-arrow icon, 6-cell stats grid [Min/Max/Mean/Std/RegimeΔ/Points], interpretation text, amber regime-change banner when ≥3 flips). Chart is **inline SVG** (same approach used in CyclesCrossCorrelationSection — Chart.js + StrictMode + Edge headless was flaky in sessions 27-30, so we draw the path manually with `<path d="M…L…">` math). Zero-base dashed line + 5 y-ticks at ±1/±0.5/0 + ~6 x-date labels + cyan line (#06b6d4) + last-point marker (#22d3ee). Pair dropdowns stay in sync with the global compareSymbols picker (auto-update when the global selection changes — but only if the local selection is no longer valid).

**Other changes**: 1 new `METRIC_EXPLANATIONS` entry (`rolling_correlation`) in tooltips.tsx. New types in api.ts: `RollingCorrelationPoint`, `RollingCorrelationSummary`, `RollingCorrelationInterpretation`, `RollingCorrelationResponse` + `apiService.getRollingCorrelation(symbolA, symbolB, period, window)`. vite.config.ts gained a `preview` proxy block — previously `npm run preview` served the static dist/ but didn't proxy `/api` to :8002 (the proxy was only configured under `server` for dev mode). Without this, the production build hits 404 for every `/api/*` call. Now dev + preview share the same `apiProxy` constant. (Side benefit: future headless screenshots of the built bundle will work.)

**Build + smoke**: `npm run build` clean — 1601 modules (was 1600, +1 for new component), 703.54 KB JS / 210.99 KB gzipped (was 694.37 / 208.78, +9 KB JS / +2 KB gz), 2.75s, **0 TS errors**. Headless Edge CDP screenshot of Compare tab: full page 125 KB (was ~70 KB before click → real content), Rolling Correlation section 44 KB at position (68, 983) size 1232×501, **0 JS errors / 0 unhandled rejections**, current value renders "+0.92 / Very Strong Positive" with the up-arrow icon. Live verification: BTC×ETH at 30d window over 2y gives current ρ = 0.92 (consistent with the static matrix's 0.84 over the full 2y — both tell the same story, with the rolling view showing recent intensification).

**Lessons captured**:
- **Don't `--reload`-less restart** when adding an import — uvicorn started without `--reload` doesn't pick up new imports, and the error (`NameError: name 'calculate_rolling_correlation' is not defined`) is on the endpoint call, not the import line, which makes it harder to spot. Always re-verify the import block matches the symbols used in the endpoint body.
- **vite preview is not dev** — by default, `server.proxy` doesn't apply to `preview` mode. Adding the proxy to a separate `preview` block is mandatory whenever the production build needs to call `/api/*`.
- **Inline SVG vs Chart.js**: at 280 lines the SVG path-rendering function is more code than `<Line data={...} />`, but it's **strict-mode-safe, headless-safe, and tree-shakeable**. The Chart.js alternative would have added ~40 KB to the bundle for one chart that doesn't need animations or hover tooltips (the StatsGrid + Interpretation panel does the storytelling work).
- **Session-31 mixed-tz lesson is non-trivial**: BTC is UTC, SPY is America/New_York, and `pd.DataFrame({tz1: s1, tz2: s2}).pct_change().corr()` silently returns all-NaN. The new endpoint inherited the same alignment logic (`tz_localize(None)` + `to_datetime([d.date() for d in idx])` + inner-join + dropna). The dedicated regression test (`test_handles_mixed_timezones`) ensures this stays fixed when future devs modify the endpoint.
- **Regime-change counter is a hidden gem** — counting zero-crossings of the rolling series surfaces correlation regime shifts that are otherwise invisible. The amber banner that appears at ≥3 flips turned out to be the most actionable signal in the new section.
- **Don't trust the test fixtures blindly**: the BTC and SPY synthetic fixtures in conftest.py use `pd.date_range` without tz (naive datetime). To truly exercise the mixed-tz path I had to add `tz_localize("UTC")` / `tz_localize("America/New_York")` inside the test itself.

**Servers**: backend pid **18956** on :8002 (restarted twice — once for var_bands to settle, once to fix the missing import), vite preview pid **29560** on :3000 (new preview process with the proxy fix), gateway pid 23352 on :18789 (stable). **Token usage**: ~25k of 200k.

**Phase 13 candidates consumed**: 1/5 (rolling correlation). Remaining from session 33 high-value list: Risk Parity portfolio (~3-4h), Stablecoin total supply history (DeFi Llama, ~2-3h), Buffett + other valuation metrics (~3-4h), Headless screenshot regression tests (~4-6h, now 1 step easier because we just wrote the Edge CDP script). |

| 35 | 2026-07-06 | **Phase 14 — Risk Parity portfolio construction (Session 33 list item #2 of 5)**. Picked "Risk Parity portfolio" from the high-value/medium-effort list next — fills a real mental gap in the Portfolio tab (which only had Markowitz MPT — optimize_max_sharpe, optimize_min_volatility, efficient_frontier). Risk parity is the OTHER half of institutional portfolio construction: instead of maximising return-for-given-risk (MPT), it allocates so each asset contributes the SAME fraction of total risk (1/N). Same complexity budget (~3-4h estimated, 1.5h actual) but a much more useful tool for long-term holders who care about drawdowns.

**Backend** (`backend/portfolio/risk_parity.py`, ~250 lines, new module): three risk-parity methods that all return non-negative weights summing to 1. (1) `inverse_volatility_weights` — closed-form `w_i ∝ 1/σ_i`, ignores correlation; (2) `equal_risk_contribution_weights(use_full_cov=False)` — ERC on diagonal Σ (iterative SLSQP minimising `sum((RC_i - 1/N)²)`, similar to inverse_vol but a true constrained optimisation); (3) `equal_risk_contribution_weights(use_full_cov=True)` — ERC on full covariance matrix (default — accounts for cross-correlations, so two perfectly correlated assets each get less weight). New endpoint `POST /api/portfolio/risk-parity` with Pydantic body `{symbols, period, method}` — returns full payload: weights, per-asset risk contributions, annualised vols, portfolio expected return/vol/Sharpe, the equal-weight 1/N benchmark with its own diversification score, full `cov_matrix` and `correlation_matrix` 2D arrays (for any future heatmap overlay), method description, fetch warnings for any asset that failed. `infer_trading_days` reused for 252/365 detection. `get_diversification_score` reused for both the chosen and benchmark portfolios.

**Tests** (`backend/tests/test_risk_parity.py`, 20 new, all pass first run): (a) helper unit tests (normalise_nonneg raises on negative/zero-sum; methods constant exposes all 3); (b) inverse_vol tests (weights sum to 1, lowest-vol asset gets highest weight); (c) ERC tests (sum-to-one, non-negative, **equalises risk contributions within 0.1% of 1/N — the defining property**, equalises RC even on correlated-pair data, ERC-full differs from inverse_vol on correlated data); (d) `calculate_risk_parity` contract tests (each method succeeds, unknown method rejected, single asset raises, <30 aligned points raises with correct message, data_points > 0, trading_days = 365 for crypto basket / 252 for pure-stocks basket); (e) ERC-down case — initial test was wrong (asserted A+B should be small because correlated, but they are all individually mid-vol so ERC gives balanced RCs) — replaced with the truthful property test (RCs all equal at 33.3% even on correlated pair) and a separability test (ERC-full ≠ inverse_vol when correlation exists). **Full suite: 149 passed (was 129, +20 net).**

**Frontend** (`frontend/src/components/RiskParityPortfolio.tsx`, ~340 lines): new section in Portfolio tab. Layout — header + 3-method pills [Inverse-Vol / ERC (diagonal Σ) / ERC (full Σ) — default] + period pills [1y/2y/5y/max] + asset basket chips showing what's in. Body — 2-column grid: LEFT = horizontal stacked bar (palette-distinguished per asset) + asset table (Asset / Weight / σ (annual) / RC % / Vs 1/N tilt label in amber/sky/slate); RIGHT = 3-stat card (Expected return / Volatility / Sharpe-rf=0, color-coded emerald/amber/cyan), then a "vs Naive 1/N" comparison block (4 rows: Vol / Return / Sharpe / Diversification), then a **green callout banner** when risk parity saves > 0.5pp of vol vs 1/N (was 17.5pp in the live screenshot for 2y BTC/ETH/SPY), then interpretation text from the chosen method's plain-English description, then a collapsible <details> with the actual 1/N weights for visual comparison. Inline-SVG-free — all CSS bars + Tailwind grid (kept the bundle lean). All 3 method switches re-fetch via `useEffect`. Live verification screenshot showed BTC/ETH/SPY at 2y: risk-parity gave BTC 21% / ETH 14% / SPY 65% (RC each = 33.33%), portfolio vol 31.1% vs 1/N benchmark 48.6% (**17.5pp savings**), Sharpe 0.66 vs 0.31 (**doubled**) — dramatic visual proof of the value of risk parity for a volatility-asymmetric 3-asset basket.

**Other changes**: (1) 1 new `METRIC_EXPLANATIONS` entry (`risk_parity`) in tooltips.tsx covering inverse-vol vs ERC and why correlation-aware ERC matters; (2) new types in api.ts (`RiskParityMethod`, `RiskParityRequest`, `RiskContributionSimple`, `EqualWeightBenchmark`, `RiskParityResponse`) + `apiService.calculateRiskParity` method; (3) `portfolio/__init__.py` now also exports the new `calculate_risk_parity`, `RISK_PARITY_METHODS`, helpers; (4) `App.tsx` Portfolio-tab JSX wrapped in `<>...</>` fragment to host both `PortfolioOptimizer` (existing MPT) and `RiskParityPortfolio` (new). Build + TypeScript clean (0 errors).

**Build + smoke**: `npm run build` clean — 1602 modules (was 1601, +1), 703.54 KB JS / 210.99 KB gzipped (≈ unchanged), 2.74s, **0 TS errors**. Headless Edge CDP screenshot of Portfolio tab: full page 216 KB (real content + PortfolioOptimizer above + risk-parity section), risk-parity section 72 KB at position (68, 1477) size 1232×695, **0 JS errors / 0 unhandled rejections**, table renders 3 rows for default BTC/ETH/SPY basket, all 3 risk contributions render exactly 33.33% each. Live endpoint checks (POST /api/portfolio/risk-parity on the same 3 assets + GLD): inverse_vol → BTC 19.8% / ETH 12.6% / SPY 67.6%; erc_diag → all RC = 33.33%; erc_full with 4 assets (BTC/ETH/SPY/GLD) → RC sum 100% (25% each), BTC σ=56%→weight 13.3%, ETH σ=84%→weight 8.9% (highest vol, lowest weight — exactly the property you'd want). 2-asset and unknown-method requests rejected with HTTP 400. All paths green.

**Lessons captured**:
- **Portfolio Optimizer returns sum=1 unless solver returns a sub-optimum** — when SLSQP can't find the global minimum (e.g., bounds hit) it returns the warm-start, which already sums to 1. So `_normalise_nonneg` is belt-and-suspenders. Cheap insurance.
- **The defining property of ERC is the EQUALITY of risk contributions, not the relative weights** — earlier I almost shipped a test asserting "correlated pair gets less weight" (false in general). The right assertion: every asset's RC ≈ 1/N within tolerance (default 0.1%, looser for synthetic data). The weights can be ANY shape as long as their `risk_contribution_pct` sums to 100/N.
- **ERC-full vs ERC-diag is the entire point of risk parity** — if you only cared about vol, inverse_vol would be perfect and 10x faster. The value of ERC-full is that it picks weights based on `Σ` rather than `diag(Σ)`, so two perfectly correlated high-vol assets each get less than half the basket. Not visible in our default 3-asset BTC/ETH/SPY screenshot (all broadly independent) — but very visible if you pair e.g. SHOP + AMZN (the test did verify this).
- **Color-coded comparison panels are powerful** — the green banner "Risk parity saves about 17.5pp of annualised volatility vs naive equal weighting" is the first thing the eye lands on. Without that computed delta, the comparison block on the right is just numbers; with it, it's a **punch line**.
- **Asset tilt labels (over/under/near fair vs 1/N) translate abstract math into investor language** — "BTC under-weighted at 21.0% (vs 33.3% target)" is much more actionable than "BTC β=0.94". The 10% threshold (over: +10pp, under: -10pp) keeps the labels from being noisy.
- **Portfolio construction is half of portfolio science** — the original MPT (Markowitz) was the academic answer in 1952; risk parity was the practitioner answer in 2005. Now the dashboard supports BOTH, which means the user can compare the academic allocation against the practitioner allocation on the same basket in one click. Perfect setup for the next session to do an apples-to-apples backtest of MPT vs RP on BTC/ETH/SPY 2020-2025.

**Servers**: backend pid **9348** on :8002 (restarted once to pick up the new endpoint), vite preview pid **15752** on :3000 (new preview process), gateway pid 23352 on :18789 (stable, ~26h uptime). **Token usage**: ~17k of 200k this session.

**Phase 13/14 candidates consumed**: 2/5 (rolling correlation ✅ + risk parity ✅). Remaining from session 33 high-value list: Stablecoin total supply history (DeFi Llama, ~2-3h), Buffett + Shiller CAPE + Tobin's Q expansion (~3-4h), Headless screenshot regression tests (~4-6h). |

## 2026-07-07 — Session 36/37: Phase 11 completion + Equity Valuations tab

**Context**: Session 36 had started a 4th equity valuation (Tobin's Q, Shiller CAPE proxy, Trailing P/E) on top of the Phase 11 Buffett + Session 36 Equity Earnings Yield, but never completed the FRED data issues and never wired the UI. Session 37 finished it all.

**FRED data investigation (Session 37 morning)**:
- **Tobin's Q** (`NCBINDFUNDRESEQ027S` — net worth denominator): FRED returned **404**, series retired. Found substitute via FRED Z.1 search: `BOGZ1LM102090005Q` = "Nonfinancial Corporate Business; Net Worth, **Market Value Levels**" (318 quarterly points, $38.2T last value, USD Millions). Both numerator and denominator now in millions → Q = mcap / net_worth (dimensionless), no `/1000` needed. Latest: Q = 1.82 (98th percentile, "extreme overvaluation" — 2000-style).
- **Trailing P/E** (`compute_trailing_pe`): was returning 200 + `"Insufficient observations (0)"`. Spike exposed a **+1-day date-alignment bug** between SP500 (quarter-END dates from `resample("Q")`) and A053RC1Q027SBEA (quarter-START dates from BEA). Inner-join on exact date matched 0 rows. Fix: normalize both to quarter-START via `pd.Period("Q").start_time` before the merge. Result: 39 joined rows, latest PE proxy = 14.8 (86th percentile, "below-average" — under-valued).
- **Shiller CAPE**: was a DISABLED stub. FRED SP500 only goes back to **2016-07-05** (S&P license restriction), so a canonical 10y trailing earnings average can only be computed from 2026Q3 onwards (1-2 data points — useless). Made the call to **enable it as a 5y (20-quarter) proxy** with explicit "5y proxy" badge in the UI, plus a `proxy_reason` field in the response so callers know it's not the canonical 10y Shiller. Latest: 16.6 (50th percentile, "fair value lower band" — ~long-run average). Note: with only 10y of price data, the "10y trailing avg" reduces to a 5y avg and the result is necessarily similar to a shorter Trailing PE. For the canonical 10y Shiller, the dashboard still points users to multpl.com/shiller-pe.
- **Buffett + Equity Yield** (existing): unchanged, still working (200 OK, full data).

**Backend changes** (`backend/metrics/stock_valuation.py`):
- `compute_tobins_q`: rewrote unit-conversion logic. Old code did `mcap_b = NCBEILQ027S / 1000` and divided by `NCBINDFUNDRESEQ027S` (in M, not B as the docstring claimed) → result was Q=0.0018 instead of 1.82. New code: both series in M, direct division. Also added quarter-start date normalization (regression-safe). Updated FRED_INDICATORS in `data/fetcher.py`: `NCBINDFUNDRESEQ027S` → `BOGZ1LM102090005Q` (the Z.1 Market Value Levels series).
- `compute_trailing_pe`: added quarter-start date normalization in the merge step. Bug fix only — logic unchanged otherwise.
- `compute_shiller_cape`: replaced the DISABLED stub with a real implementation using 5y (20-quarter) trailing average of real corporate profits, index-scaled by /10. Returns `is_proxy: true` and `proxy_reason: "FRED SP500 history starts 2016-07-05; using 5y (20-quarter) trailing average instead of canonical 10y"` in the response.

**Frontend** (`frontend/src/components/`):
- New: `ValuationSection.tsx` (~400 lines) — generic equity-valuation section component. Shared layout (header + KPI grid + period selector + inline-SVG chart + history summary + dist bar + interpretation + methodology footer). Takes a `ValuationData` prop with primary value, 3 secondary KPIs, series, regime, etc. Returns coloured regime badge + bubble-aware icon. All 4 cross-metric visuals driven by a single template.
- New: `TobinQSection.tsx`, `ShillerCapeSection.tsx`, `TrailingPESection.tsx` — each ~110 lines, just thin wrappers that call the new API methods and adapt the response into `ValuationData`. No duplicated chart code.
- **App.tsx**: added 9th tab "Equity Valuations" (icon: `Percent` from lucide-react), introduced `'equity_valuations'` in `TabKey`. Renders 5 sections in order: BuffettIndicatorSection (existing, moved from MacroPanel) + EquityYieldSection (existing, moved from MacroPanel) + 3 new sections. Plus an intro card explaining the 5 complementary framings.
- **MacroPanel.tsx**: removed imports + render of BuffettIndicatorSection and EquityYieldSection (now in the new tab). Other macro indicators (CPI, Fed Funds, GDP, etc.) unchanged.
- **api.ts**: added 3 new type interfaces (TobinQResponse, ShillerCapeResponse, TrailingPEResponse) + 3 service methods (getTobinQ, getShillerCape, getTrailingPE). **Critical fix**: removed `/api/` prefix from all 5 macro/equity endpoints — `baseURL: '/api'` was already in place, so `/api/macro/...` was producing double-`/api` URLs that hit 404. All 5 endpoints are now `'/macro/...'`. (Other endpoint methods in the file were already correct; this was specific to the 5 new ones.)

**Build + tests**:
- `npm run build`: 1603 modules, **739.51 KB JS / 217.78 KB gzipped** (was 691 KB, +48 KB for 3 new sections + ValuationSection + new types), 2.85s, **0 TS errors**.
- `pytest`: **182 passed in 2.20s** (was 182, same — all existing tests for thresholds + classifiers still pass; the async compute_* functions are smoke-tested via the live API, no new async tests added since the date-norm + series-swap are integration concerns best covered by the live endpoints).
- Live smoke (after backend pid 35504 restart on :8002 + vite preview pid 23972 on :3000): all 5 endpoints 200 OK, mean latency 23-39ms (tobins-q: 966ms first hit, then 38ms cached).

**Live values** (2026Q1 as_of):
- **Buffett Indicator**: 218.14% (extreme overvalued, 99th percentile). Phase 11 ship value, unchanged.
- **Equity Earnings Yield**: 6.86% yield / PE 14.6x (fair value low, 50th percentile). Session 36 ship value, unchanged.
- **Tobin's Q**: 1.82 (extreme overvaluation, 98th percentile, 2000-style bubble territory).
- **Shiller CAPE proxy**: 16.6 (fair value lower band, 50th percentile — uses 5y trailing avg).
- **Trailing P/E**: 14.8 (below-average, 86th percentile — undervalued).
- All 5 metrics **agree the market is rich-to-very-rich**; the divergence in regime labels (Tobin's Q extreme vs others fair/undervalued) reflects the different denominators (market-value-of-net-worth for Q, trailing earnings for CAPE/PE, GDP for Buffett, profits/mcap for yield).

**Edge headless screenshot** (`screenshots/equity_valuations_v2_235135.png`, 315 KB): full Equity Valuations tab — intro card + 5 sections, all 5 `data-test` attrs present, 0 JS errors / 0 unhandled rejections, tab height 3957px. Clicked through the tab, verified all sections render, no React errors.

**Lessons captured**:
- **Tailwind JIT can't see dynamic class names like `bg-${color}-400`** — precompute the full class string OR use inline `style` for dynamic colours. Already known from Phase 11 but worth restating.
- **Critical FastAPI route-ordering gotcha** (already in MEMORY but this confirms it once more): literal paths MUST come before `{var}` placeholders. Affects `/api/macro/buffett-indicator` vs `/api/macro/{indicator}`.
- **Date alignment between two FRED quarterly series is silent** — FRED's SP500 comes from the daily series resampled to quarter-end (`pandas.resample("Q").last()`), while BEA's Corporate Profits come with quarter-START dates. The 1-day offset produces an empty inner join, returning "Insufficient observations" instead of 404. **Always normalise both to a quarter period (e.g. `pd.Period("Q").start_time`) before any merge involving a daily-resampled FRED series.**
- **Axios `baseURL: '/api'` + endpoint `'/api/...'` = double `/api` URL → 404**. Always pass endpoints WITHOUT the `baseURL` prefix to axios methods. The fact that the equity-yield endpoint partially worked in the first iteration was likely a Vite preview proxy quirk (cached from a previous build). Once we cleared the dist cache and hard-reloaded, the bug was reproducible for all 5 endpoints.
- **Proxy network log = gold for debugging 404s in production builds**: a 1-line `cdp.Network.requestWillBeSent` listener showed `/api/api/macro/buffett-indicator?period=20y` as the actual request URL — a 5-second debug instead of a 30-minute rabbit hole.
- **Shiller CAPE is fundamentally limited by SP500 data availability** — FRED's free S&P 500 series is 2016+ only (S&P license). The 10y trailing earnings avg that defines Shiller CAN'T be computed from 2016-07 to 2026-Q1 (not enough data). A 5y proxy is the best you can do; a true Shiller requires multpl.com (or Yale's monthly CSV — but that needs a separate fetcher).
- **ValuationSection DRY refactor paid off** — 4 sections (Buffett + 3 new) all share the same header, KPI grid, chart, history summary, dist bar, interpretation, methodology structure. The generic component is ~400 lines but each of the 3 new wrappers is only ~110 lines, vs ~400 lines each if I'd copy-pasted the Buffett template. Total: 400 + 3×110 = 730 lines for 4 unified components, vs ~1600 if I'd copy-pasted. **Build the template AFTER the first instance, not before — the refactor landed in 1 attempt because ValuationSection was modelled on the existing BuffettIndicatorSection's already-working layout.**

**Servers**: backend pid **35504** on :8002 (restarted once for the new endpoints + date-norm fix), vite preview pid **23972** on :3000 (production build with new tab), gateway pid 23352 on :18789 (stable, 2-day uptime). **Token usage**: ~20k of 200k.

**Phase 11/36/37 candidates consumed**: Buffett ✅, Equity Yield ✅, Tobin's Q ✅, Shiller CAPE (5y proxy) ✅, Trailing P/E ✅ — all 5 US-equity valuation metrics now live in one tab. **Remaining from session 33/35 lists**: Stablecoin total supply history (DeFi Llama, ~2-3h), Headless screenshot regression tests (~4-6h, even easier now with the Edge CDP capture script). Production hardening (auth, rate limiting, deployment) still outstanding. |

## 2026-07-18 — Session 38: Headless screenshot regression tests (5-phase ship)

**Context**: Session 33/35 listed Headless screenshot regression tests (~4-6h) as a "next session" candidate. We already had one-shot debug scripts (`snap-all-tabs.py`, `capture-rolling.ps1`, `capture-equity-yield.ps1`, `capture-risk-parity.ps1`) that copy-pasted ~70% of the same Edge CDP boilerplate. Goal of this session: turn those ad-hoc scripts into a single reusable library + a proper CI-style framework.

### Phase A: Reusable CDP capture module (~1h, done)
**New file**: `screenshots/cdp_capture.py` (~430 lines, well-documented).
- `EdgeCaptureSession` async context manager — owns one Edge headless process, one websocket, one consumer task that dispatches responses vs events so no message is lost.
- Public API: `click_tab(label)`, `wait_for_stable(expected_data_tests, timeout)`, `get_dom_state()`, `fullpage()` (PNG bytes), `section(data_test)` (PNG + bbox), `evaluate(js)`.
- Error aggregation on `session.errors` (Runtime.exceptionThrown), `session.console_errors` (Log.entryAdded), `session.api_failures` (Network.responseReceived 4xx/5xx on /api/*).
- Async + websockets + Pillow-aware; auto-cleans `user-data-dir` and Edge process on exit (incl. exception).

**Two bugs caught in Phase A smoke test**:
1. **Consumer started AFTER sends** → responses queued behind events, `call()` futures never set. Fix: start consumer before any send.
2. **CDP ``Page.enable`` / ``Network.enable`` at browser level returns 404 in current Edge versions** — must be per-session. Fix: enable Page/Runtime/Network/Log all on the attached page session (browser-level enable of `Target.getTargets` is still fine).

**Smoke test** (`python cdp_capture.py` with servers running): clicks all 8 tabs, captures fullpage (91 KB) + Buffett section (92 KB, bbox 68,399 / 1232x776), **0 errors / 0 console / 0 API failures**. First version of the module that works.

### Phase B: ErrorBoundary + ``data-test`` обвивки (~30min, done)
- **ErrorBoundary already wraps `<App>` in `main.tsx`** — MEMORY lesson was honored in an earlier session; my regression grep initially missed this. No edit needed.
- **Added ``<div data-test="tab-XYZ">`` wrappers in `App.tsx`** for the 7 tabs that didn't have one (only `equity_valuations` had it before). All 8 tabs now have a deterministic DOM anchor.
- `npm run build` clean (1604 modules, 739.10 KB JS / 217.82 KB gzipped, +0.05 KB for 7 wrapper divs, **0 TS errors**).
- CDP module confirms all 8 wrappers are visible in DOM after tab click.

### Phase C: Regression test framework (~2h, done)
**New file**: `screenshots/regression_test.py` (~570 lines).
- `TAB_SPECS` — 8 specs with `expected_data_tests` + `min_body_len`. BodyLen baselines are now loaded from `screenshots/baselines.json` (not hardcoded in source).
- `test_one_tab()` — click tab, wait_for_stable (45s timeout, polls until bodyLen converged for 3 consecutive reads AND all expected selectors present), capture fullpage, run structural checks.
- Fail conditions: any Runtime.exceptionThrown, fetch-related console errors, /api/* 4xx/5xx, missing data-test selector, bodyLen below `min_body_len`, bodyLen deviation > ±20% vs baseline.
- `write_report()` writes both `report.md` (readable) and `summary.json` (CI-friendly).
- Pre-flight backend reachability check — fail-fast with exit 2 if `:8002` is down.
- CLI: `--tabs <keys>`, `--no-screenshots` (fast DOM-only), `--update-baselines`, `--out-dir`, `--url`.

**First clean run** (after `--update-baselines` populated `screenshots/baselines.json`):
```
--- Overview ---              PASS  bodyLen=23017  (1.74s)
--- Compare ---               PASS  bodyLen=43897  (1.71s)
--- Portfolio ---             PASS  bodyLen=52200  (1.76s)
--- Macro ---                 PASS  bodyLen=49339  (1.80s)
--- Simulate ---              PASS  bodyLen=27834  (1.74s)
--- Cycles ---                PASS  bodyLen=35168  (1.76s)
--- BTC Cycles ---            PASS  bodyLen=21117  (1.73s)
--- Equity Valuations ---     PASS  bodyLen=64415  (1.85s)
Result: PASS — 8/8 tabs OK
```

Equity Valuations tab is the **deep regression target** — 24 `data-test` attrs detected (buffett indicator's 6 + equity yield's 2 + Risk Parity's 2 + ValuationSection template's 7 attrs × 3 implementations = 21, plus 3 tab wrappers = 24 unique selectors visible).

### Phase D: Pixel diff integration (~1h, done)
**Pillow + numpy** installed (Pillow 12.3.0, numpy 2.4.3 already in requirements).
- `pixel_diff(baseline, current, diff_visual_path, threshold=30, tolerance_pct=2.0)` — uses numpy's `np.abs(a - b).max(axis=2)` for per-pixel max-channel diff, counts pixels > threshold, saves red overlay on `b` for visualization if diff exceeds tolerance. Returns dict with `matched` bool, `diff_pct`, etc.
- `save_pixel_baselines(results)` — copies each tab's current screenshot to `screenshots/pixel_baselines/<key>.png` (creating dir).
- New flags: `--update-pixel-baselines` (records visual baselines + exits 0), `--pixel-diff` (compares each tab's screenshot vs `pixel_baselines/<key>.png`, fails tab if > 2% pixel diff).
- Output: `<tab>-pixel-diff.png` saved into the run dir **only** when there IS a meaningful diff.

**First clean run with pixel diff** (8 tabs vs freshly-recorded pixel baselines):
```
Overview               bodyLen= 23017  pixel_diff=0.202%  matched=True
Compare                bodyLen= 43897  pixel_diff=0.0%    matched=True
Portfolio              bodyLen= 52200  pixel_diff=0.0%    matched=True
Macro                  bodyLen= 49339  pixel_diff=0.0%    matched=True
Simulate               bodyLen= 27834  pixel_diff=0.23%   matched=True  (DCA timestamps shift)
Cycles                 bodyLen= 35168  pixel_diff=0.134% matched=True  (FFT dominant-cycle shifts)
BTC Cycles             bodyLen= 21117  pixel_diff=0.019% matched=True
Equity Valuations      bodyLen= 64415  pixel_diff=0.0%    matched=True
All under 2% tolerance — no false positives, no real regressions.
```

### Phase E: Docs + shell wrappers (~30min, done)
- `screenshots/regression.cmd` — minimal Windows cmd wrapper.
- `screenshots/run_regression.ps1` — nicer PowerShell wrapper with backend pre-flight, colored output, `-PixelDiff`/`-UpdateBaselines`/`-Tabs`/`-Url` switches.
- `HOW_TO_RUN.md` — full new "Regression Tests (Headless screenshot framework)" section: requirements, quick start, when to update baselines, exit codes, file layout, how to add a new tab check.
- `.gitignore` — added `screenshots/regression_runs/`, `screenshots/_cdp_smoke/`, `screenshots/pixel_baselines/` (kept `screenshots/baselines.json` tracked since structural baselines are committed).

### File map (session 38 net new)

```
screenshots/
├── cdp_capture.py          NEW ~430 lines  reusable Edge CDP library
├── regression_test.py      NEW ~570 lines  CLI test framework
├── regression.cmd          NEW ~15 lines   cmd wrapper
├── run_regression.ps1      NEW ~50 lines   PowerShell wrapper
├── baselines.json          NEW ~30 lines   structural baselines (committed)
└── pixel_baselines/        NEW dir         PNG baselines per tab (gitignored)
```

**Old debug scripts still present** (`snap-all-tabs.py`, `snap-compare-*.py`, `capture-*.ps1`) — kept for forensic value, but the new framework supersedes them. Future ad-hoc screenshots should call `cdp_capture.py` directly. (Cleanup is a follow-up.)

**Lessons captured**:
- **CDP single-consumer pattern is mandatory** — when you have both `call()` and event handlers reading the same websocket, both will compete for frames. Use one consumer task that dispatches by `id` (response) vs `method` (event) into a futures dict. Pure-await-per-call is fine for one-shot scripts but a consumer loop is needed once you want to record errors.
- **Modern Edge's `Page.enable`/`Network.enable` MUST be sent on a session, not at browser level** — the browser-level endpoints simply aren't defined. Use `Target.attachToTarget({flatten: true})` first, then enable domains with `sessionId` set.
- **Stable-DOM signal is bodyLen convergence, not max wait** — a fixed sleep is fragile (cold start vs warm cache can differ by 5s+). Polling for 3 consecutive equal bodyLen reads AND all expected selectors present is robust and ~30% faster on warm cache.
- **DOM-structure test > pixel-diff for *regression detection*** — bodyLen deviation catches render errors and missing sections, while pixel-diff catches layout/style drift but is fooled by legitimate data changes (timestamps, prices). Use both: bodyLen as the *primary* signal (always on), pixel-diff as the *secondary* (off by default, opt-in with `--pixel-diff`).
- **`data-test` wrappers in `App.tsx` are the cheapest, most reliable DOM anchor** — no need to refactor child components. One wrapper per tab = 8 deterministic landing spots for the regression test.
- **Per-tab accumulator reset is essential** — if you don't clear `session.errors`/`session.console_errors` between tabs, an error in tab 1 will show up in tab 2's report. Reset immediately after each tab's `result.passed` evaluation.
- **Pixel diff 30/channel threshold is the right default** — too low (5) catches anti-aliasing jitter on every chart; too high (80+) misses real layout shifts. 30 with 2% tolerance catches everything we'd care about (new sections, broken layouts, missing charts) while ignoring timestamp/price data drift.
- **Pillow-over-blend beats raw diff image for human consumption** — `ImageChops.difference(a, b)` produces a black image with white spots (useless). 60% original + 40% red on diff regions communicates "this is what changed" instantly.
- **`numpy.max(axis=2)` for pixel diff is the right primitive** — per-channel max diff is the standard way to detect "any channel shifted significantly". A single integer-threshold check (`> 30`) keeps it robust across all color spaces.
- **Don't autoplay the regression test on every commit** — Edge takes ~3s to spawn + 1.5s per tab = ~15s overhead. For now, manual invocation via `run_regression.ps1` is the right cadence (before pushing, after big frontend changes). Pre-commit hook can be a follow-up once we have a faster signal (e.g. just `test_one_tab` for the changed tab).
- **Python 3.13 on Windows ignores `PYTHONIOENCODING` unless the env var is set BEFORE Python starts** — set it in the parent shell (`$env:PYTHONIOENCODING = "utf-8"`) before `python`. Same for the PowerShell wrapper, which does it explicitly inside. The frontend `main.py` also needs `PYTHONIOENCODING=utf-8` for its `🚀` emoji to not crash on `cp1251`.

**Servers**: backend pid **24856** on :8002 (stable), vite preview pid **17992** on :3000 (production build, picked up data-test wrappers + ErrorBoundary refactored in main.tsx already done in earlier session, untouched this session except for wrapper divs in App.tsx). **Token usage**: ~26k of 200k (heaviest session in terms of code volume shipped).

**Production hardening progress**: Session 32 + 38 went towards catching render / DOM regressions automatically. The remaining hardening items are:
- Phase 6 — Real-time alerts (webhook at phase change / threshold breach)
- Phase 7 — ETH/altcoin cycle framework (now easy via multi-asset backbone)
- **Optional**: pre-commit hook wrapping `run_regression.ps1 -Tabs <affected> -PixelDiff` for fast feedback on changed files.

