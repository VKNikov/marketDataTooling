# Crypto Risk Dashboard — Status Snapshot

> **TL;DR**: 32 endpoints · 102 tooltips · 8 tabs · 7 BTC sub-tabs · multi-asset Cycles analyzer live.
> Last updated: **2026-07-04 23:55 Sofia**.

## Quick state

| Item | Value |
|---|---|
| Backend port | `:8002` (pid 17816, restarted 3x in sessions 27+28) |
| Frontend port | `:3000` (pid 20964, ~50 h uptime, HMR-loaded all new code) |
| Backend endpoints | **33** (was 27 → +5 for /api/cycles/* +1 for /api/cycles/closes in 10D) |
| Tooltip glossary | **106 entries** (was 93 → +9 for 10A +4 for 10B/10C/10D) |
| TS errors | 0 |
| Build time | 2.62 s |
| Bundle size | 664.03 KB JS / 200.52 KB gzipped |
| Modules | 1597 |

## Phase completion

| # | Phase | Status | Notes |
|---|---|---|---|
| 1 | Foundation | ✅ | Backend + frontend + price chart |
| 2 | Portfolio | ✅ | Correlation + MPT optimization |
| 3 | Advanced Metrics | ✅ | BTC Cycles + Macro Indicators + Phase 8 overlay |
| 4 | Simulations | ✅ | DCA + Portfolio Backtest + BTC cycle historical backtest |
| 5 | UX Polish | ✅ | Tooltips across all tabs |
| 8 | Macro Overlay | ✅ | CPI/Fed/DXY overlay inside BTC Cycles tab |
| 9 | Tech Debt + Dominance History | ✅ | pct_change fix + BTC dominance history chart |
| 10A | Multi-Asset Cycles | ✅ | **Cycles tab** with presidential cycle / DTW / FFT — works for any yfinance ticker |
| 10B | Macro Overlay sub-tab | ✅ | Cycles tab 4th sub-tab "Macro overlay" — 8/8 assets OK (BTC-USD, ETH-USD, ^GSPC, SPY, QQQ, IWM, GC=F, TLT) |
| 10C | Macro endpoint unify | ✅ | /api/btc/macro-context now delegates to generic /api/cycles/macro-context (alias btc_price_latest_usd kept for backward compat) |
| 10D | Real closes on ribbon | ✅ | /api/cycles/closes?freq=W endpoint + dual-axis chart: cyan synthetic ribbon yLeft + amber dashed weekly closes yRight, toggle button |

**Note**: Phase 6 (real-time alerts) and Phase 7 (ETH/altcoin cycle framework) remain.

## Main tabs (8)

| # | Tab | Purpose | Endpoint base |
|---|---|---|---|
| 1 | Overview | Headline metrics + price chart | `/api/metrics/{symbol}/summary` |
| 2 | Compare | Multi-asset side-by-side | `/api/analyze/compare` |
| 3 | Portfolio | Correlation + MPT optimizer + backtest | `/api/analyze/correlation`, `/api/portfolio/optimize` |
| 4 | Macro | FRED indicators + yield curve | `/api/macro/indicators`, `/api/macro/{ind}` |
| 5 | Simulate | DCA + portfolio backtest UI | `/api/analyze/dca`, `/api/analyze/backtest` |
| 6 | **Cycles** (Phase 10) | Multi-asset cycle analyzer | `/api/cycles/*` (presidential / pattern-match / dominant-cycles / macro-context) |
| 7 | BTC Cycles | BTC-specific deep dive (7 sub-tabs) | `/api/btc/*` |

## Asset universe (Cycles tab)

Pre-defined yfinance-supported tickers:

| Ticker | Name | Class |
|---|---|---|
| **BTC-USD** | Bitcoin | Crypto |
| **ETH-USD** | Ethereum | Crypto |
| **^GSPC** | S&P 500 Index | Equity Index |
| **SPY** | S&P 500 ETF | Equity ETF |
| **QQQ** | Nasdaq 100 ETF | Equity ETF |
| **IWM** | Russell 2000 ETF | Equity ETF |
| **GC=F** | Gold (COMEX Futures) | Commodity |
| **TLT** | 20+ yr Treasury ETF | Bond ETF |

User-friendly aliases (`BTC`→`BTC-USD`, `SPX`→`^GSPC`, `GOLD`→`GC=F`) supported. Custom yfinance tickers also work (e.g. XLE, DX=F, ^DJI).

**Spike verdict**: 8/10 tickers OK in yfinance. `XAU=X` (spot gold) delisted → use `GC=F`. `DX=F` (DXY futures) empty → DXY comes from FRED `DTWEXBGS` via the macro overlay.

## Cycles sub-tabs (5, multi-asset — Cycles tab)

| # | Sub-tab | Component | Endpoint |
|---|---|---|---|
| 1 | Cycle phase | CyclesPhaseSection | `/api/cycles/presidential` |
| 2 | Pattern finder | CyclesPatternSection | `/api/cycles/pattern-match` |
| 3 | Dominant cycles | CyclesDominantSection | `/api/cycles/dominant-cycles` |
| 4 | Cross-correlation | CyclesCrossCorrelationSection | `/api/cycles/cross-correlation` |
| 5 | Macro overlay | CyclesMacroSection | `/api/cycles/macro-context` |

## BTC Cycles sub-tabs (7, unchanged from Phase 10A)

| Sub-tab | Component | Endpoint |
|---|---|---|
| Sentiment | CycleSentimentSection | `/api/btc/sentiment` |
| Cycle Position | CyclePositionSection | `/api/btc/cycle` |
| Cycle Risk | CycleRiskSection | `/api/btc/cycle` (Mayer/200W/Pi/ATH/vol) |
| Network | NetworkHealthSection | `/api/btc/onchain` |
| Dominance | MarketDominanceSection (+ history chart) | `/api/btc/dominance` + `/api/btc/dominance/history` |
| Macro | CycleMacroSection (Phase 8) | `/api/btc/macro-context` |
| Backtest | CycleBacktestSection | `/api/btc/backtest` |

## Cycles tab sub-tabs (4, Phase 10A + 10B)

| Sub-tab | Component | Endpoint |
|---|---|---|
| Cycle phase | CyclesPhaseSection | `/api/cycles/presidential?symbol=` |
| Pattern finder | CyclesPatternSection | `/api/cycles/pattern-match?symbol=` |
| Dominant cycles | CyclesDominantSection | `/api/cycles/dominant-cycles?symbol=` |
| Macro overlay | **CyclesMacroSection** (10B) | `/api/cycles/macro-context?symbol=` |

## Live data — Presidential cycle stats across assets (session 27)

Currently in **Year 2 (mid-term)** — historically the weakest cycle year.

| Asset | Y1 avg% | Y2 avg% | Y3 avg% | Y4 avg% | n cycles |
|---|---|---|---|---|---|
| ^GSPC | +12.05 | **-0.35** | +7.09 | **+7.59** | 4-6 each |
| GC=F (gold) | +6.03 | **-0.65** | +9.65 | **+12.30** | 4-6 each |
| BTC-USD | (crypto — phase overlay only) | | | | |

**Key insight**: S&P 500 Year 2 +7.59% vs literature +7.4% (Hirsch/Stovall) **match within 0.2pp**. Year 2 trough (-0.35) is consistent with mid-term volatility.

## Live data — DTW pattern finder (session 27)

- **Template**: BTC Jan-Jun 2024 (+41.91% in 182 days)
- **Search**: 10y BTC history, 3470 candidates Pearson-ranked, top 250 DTW-rescored
- **Wall time**: 0.78s
- **Top match**: same window (distance 0.0000, sanity ✓)
- **Forward 30d return avg**: **+7.34%** (all 5 matches positive)

## What's next

### Phase 10 follow-ups (next session priorities, ranked)
- [x] **Phase 10B** ✅ DONE — Cycles tab "Macro overlay" sub-tab live; 8/8 assets OK
- [x] **Visual nit** ✅ DONE — election/inauguration lines + 🗳 / 🏛 pill badges visible above ribbon shading
- [x] **Phase 10C** ✅ DONE — /api/btc/macro-context unified with /api/cycles/macro-context (alias kept)
- [x] **Phase 10D** ✅ DONE — /api/cycles/closes endpoint + dual-axis chart (real closes layered on synthetic ribbon)
- [ ] **Phase 10D optional polish** (~1-2h) — FFT convolution for lower spectral leakage + cross-cycle correlation matrix

### Stretch
- [ ] **Phase 6** — Real-time alerts (webhook on cycle-phase change / threshold breach)
- [ ] **Phase 7** — ETH/altcoin cycle framework (now easy with multi-asset backbone)
- [ ] **Production hardening** — auth, rate limiting, deployment
- [ ] **OPTIONAL** — 2y/5y dominance history via yfinance + constant-supply extension

## Bugs fixed this session (Phase 10A ship)

1. **Rules of Hooks** violation in `CyclesPhaseSection.tsx` — `useMemo(daysToNextElection)` was AFTER 3 early-return guards → hook count 4→5 between renders → React "Rendered more hooks" → white screen on tab click. **Fix**: moved `useMemo` before early returns.
2. **DataFrame squeeze missing** in `_safe_macro()` (`compute_macro_context_for_symbol`) — `fetch_fred_data()` returns 1-col DataFrame, `.resample().last().corr()` ends in `x.corr(y)` returning 2×2 matrix → numpy concat fails "size 12 vs size 1". **Fix**: `if isinstance(s, pd.DataFrame): s = s.iloc[:, 0]`.
3. **FRED alias**: `DTWEXBGS` → `DXY_FRED` (matches Phase 8 BTC macro wiring).

Verified post-fix: 7/7 `/api/cycles/*` endpoints HTTP 200 incl. macro-context for BTC-USD, ^GSPC, GC=F. Headless Edge screenshot at 1400×2400 confirms Cycles tab renders cleanly. 2 zombie python procs killed.

## File map

```
backend/
  main.py                              ← FastAPI app + 32 endpoints (was 27)
  data/
    asset_universe.py                  ← NEW, 8 supported tickers + aliases
    us_presidential_dates.py           ← NEW, 50+ events 1928-2032
    dominance.py                       ← snapshot + history (top-N aggregated) — 480 lines
    onchain.py, fetcher.py, database.py, market_data.db
  metrics/
    cycle_analysis.py                  ← NEW, Phase 10: presidential + DTW + FFT + symbol-macro
    btc_cycle.py, btc_backtest.py, btc_macro.py
    correlation.py, dca.py, backtest.py, sharpe.py, var.py, volatility.py
    portfolio/optimization.py, portfolio/__init__.py
frontend/src/
  App.tsx                              ← 8 tabs (Cycles added)
  api/api.ts                           ← + getCycleAssets + getCyclePresidential + getCyclePatternMatch + getCycleDominantCycles
  components/
    CyclesTab.tsx                      ← NEW, asset picker + period selector + 3 sub-tab nav
    CyclesPhaseSection.tsx             ← NEW, presidential cycle 4-year ribbon
    CyclesPatternSection.tsx           ← NEW, DTW pattern finder UI
    CyclesDominantSection.tsx          ← NEW, FFT dominant cycles
    BTCCyclesTab.tsx                   ← 7 BTC sub-tabs wrapper
    Cycle{Sentiment,Position,Risk,Backtest,Macro}Section.tsx (BTC-deep-dive, unchanged)
    NetworkHealthSection.tsx, MarketDominanceSection.tsx (unchanged)
    DCA/BacktestSimulator.tsx, PortfolioOptimizer.tsx, ...
    tooltips.tsx                       ← 102 entries (was 93, +9 for Phase 10A)
docs/
  SPEC.md, PROGRESS.md (now 27 sessions), STATUS.md, README.md, HOW_TO_RUN.md
```

## How to resume after a restart

1. **Start backend**: `cd backend && python -m uvicorn main:app --host 127.0.0.1 --port 8002`
2. **Start frontend**: `cd frontend && npm run dev` (Vite on :3000, proxies /api to :8002)
3. **Verify**:
   ```bash
   curl http://127.0.0.1:8002/api/cycles/assets
   curl 'http://127.0.0.1:8002/api/cycles/presidential?symbol=^GSPC&period=10y'
   curl 'http://127.0.0.1:8002/api/cycles/pattern-match?symbol=BTC-USD&template_start=2024-01-01&template_end=2024-06-30&n=5'
   curl 'http://127.0.0.1:8002/api/cycles/dominant-cycles?symbol=BTC-USD&period=10y'
   curl http://localhost:3000/
   ```
4. **Pick up next phase**: see "What's next" above
