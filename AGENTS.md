# AGENTS.md — Instructions for AI Agents Working on This Project

This file tells AI coding agents (and humans) the rules every change must follow.
Read it **before** writing any code. Update it if you discover a new project-wide
rule that future agents should know.

If a rule here conflicts with a request from the user, **ask first**. Otherwise
treat these as hard constraints.

---

## 1. Project at a Glance

Crypto Risk Dashboard — quantitative market analysis (volatility, Sharpe, drawdown,
VaR, correlation, DCA, Markowitz optimisation, multi-asset cycle analysis,
presidential-cycle overlay, FFT, cross-asset correlation, on-chain metrics,
Buffett Indicator).

- **Backend**: Python 3.13, FastAPI, pandas/numpy/scipy, SQLite cache, yfinance + FRED.
- **Frontend**: React 18 + TypeScript (strict), Vite, Chart.js + react-chartjs-2,
  react-tooltip, Tailwind CSS, lucide-react icons.
- **Repo**: `C:\Users\Vassil\.openclaw\workspace\projects\crypto-risk-dashboard`
- **Docs**: `README.md`, `SPEC.md`, `STATUS.md`, `PROGRESS.md`, `HOW_TO_RUN.md`,
  `ARCHITECTURE.md` (this repo), `STYLEGUIDE.md` (this repo).

> Read `ARCHITECTURE.md` first to understand modules and data flow.
> Read `STYLEGUIDE.md` before writing code for the first time.

---

## 2. Non-Negotiable Engineering Principles

These are the project's taste. They drive code review, refactor decisions, and
PR boundaries. Apply them always.

### DRY — Don't Repeat Yourself
- **Never copy-paste code across two functions**. If the same logic shows up twice,
  extract it into a named helper in the right module.
- If two metric modules compute "annualised daily-return stddev", share a helper.
- If two React sections render the same KPI tile, share a `<KpiTile />` component.
- **No shotgun-surgery changes**: a single domain concept (e.g. regime thresholds)
  must live in **one** place. If you change it, change it once.

### KISS — Keep It Simple, Stupid
- **Prefer the most boring solution that works.** No clever metaprogramming,
  no dynamic imports unless proven necessary, no premature abstractions.
- A function should do **one thing** and have a name that says what it does.
- If a function needs a comment explaining *what* it does, the function is named wrong.
- Comments explain *why* (intent, trade-off, non-obvious constraint), never *what*
  the code says.

### YAGNI — You Ain't Gonna Need It
- Don't add config knobs, optional params, or fallback paths "in case we need it".
- Don't write a `BaseMetric` abstract class for one concrete metric.
- Don't speculatively add features the user hasn't asked for. Wait for the request.

### SoC — Separation of Concerns
- One module = one responsibility. `volatility.py` knows nothing about HTTP or
  FastAPI; `main.py` knows nothing about how volatility is computed.
- One React component = one rendering responsibility. `<BuffettIndicatorSection />`
  doesn't fetch other indicators; it fetches its own and renders its own.
- Keep side-effects at the edges: HTTP, DB, filesystem. Pure logic stays pure.

### High Cohesion, Low Coupling
- **Cohesion**: every public symbol in a module belongs there. Don't mix
  cycle analysis and FRED parsing in the same file.
- **Coupling**: modules talk through narrow, typed interfaces (function signatures,
  Pydantic models, TS interfaces). Avoid god-objects or shared mutable state.
- If module A imports module B for one helper, that helper probably belongs in C
  (a small shared module) so A doesn't drag B's whole dependency surface in.

### Errors Are First-Class
- Never swallow an exception silently. `except: pass` is **forbidden** unless
  documented and commented.
- Raise `HTTPException(detail=...)` from FastAPI handlers; raise `ValueError`
  from pure functions; convert at the boundary.
- Frontend: every `await api.x()` either succeeds or sets an error state the
  user can see. No silent failures.

---

## 3. Module Boundaries (Backend)

```
backend/
├── main.py                ← FastAPI routes ONLY. No business logic, no math.
├── data/                  ← External I/O (yfinance, FRED, SQLite). Caching lives here.
│   ├── fetcher.py         ← DataFetcher singleton. The ONLY thing that calls yfinance/FRED.
│   ├── database.py        ← SQLite read/write. Schema in one place.
│   ├── asset_universe.py  ← Static symbol metadata + aliases.
│   ├── dominance.py       ← BTC dominance series reconstruction (yfinance + CoinGecko).
│   ├── onchain.py         ← Glassnode-style metrics (MVRV etc.) — currently stubbed.
│   └── us_presidential_dates.py  ← Static event table.
├── metrics/               ← Pure math. NO HTTP, NO filesystem, NO yfinance. Only pandas/numpy/scipy.
│   ├── volatility.py      ← Annualised stddev of returns.
│   ├── sharpe.py          ← Sharpe / Sortino.
│   ├── drawdown.py        ← Max drawdown, drawdown series, Calmar.
│   ├── var.py             ← VaR / CVaR.
│   ├── correlation.py     ← Pearson matrix, insights. **Timezone-safe**.
│   ├── dca.py             ← Dollar-cost averaging simulator.
│   ├── backtest.py        ← Generic portfolio backtest.
│   ├── btc_cycle.py       ← BTC-specific cycle/risk (Mayer, Pi cycle, 200w MA).
│   ├── btc_backtest.py    ← Historical cycle backtest (2013/2017/2021).
│   ├── btc_macro.py       ← BTC-vs-macro alignment + correlations.
│   ├── cycle_analysis.py  ← Multi-asset cycle phase / DTW / FFT / Gaussian / cross-correlation.
│   └── stock_valuation.py ← Buffett Indicator (Phase 11).
└── portfolio/             ← Markowitz mean-variance optimisation.
    └── optimization.py    ← Pure math (depends only on numpy/scipy).
```

### Rules
- `metrics/*.py` must be import-safe without any I/O. They take Series/DataFrames
  in, return numbers or DataFrames out. **No `fetcher` or `database` import**.
- `data/*.py` is the only place that talks to yfinance/FRED. Every external call
  goes through `DataFetcher` or `fetch_fred_data` — never `yf.Ticker(...)`
  scattered around.
- `main.py` is glue. It parses query params, calls one or two `data/*` + `metrics/*`
  functions, packages the response. **No business logic in route handlers.**
- `portfolio/` is its own layer because it has its own math (cvxpy/SLSQP) and
  its own dependencies.

### When Adding a New Metric
1. Create `metrics/<name>.py` with the pure function.
2. Export it from `metrics/__init__.py`'s `__all__`.
3. Add a route in `main.py` that calls it via the `data/` layer.
4. Add at least one unit test (Section 7).

---

## 4. Module Boundaries (Frontend)

```
frontend/src/
├── main.tsx               ← ReactDOM.createRoot + ErrorBoundary. ~10 lines.
├── ErrorBoundary.tsx      ← Class component, single responsibility: catch render errors.
├── App.tsx                ← Tabs (Overview/Compare/Portfolio/Macro/Simulate/Cycles/BTC Cycles)
│                            + global controls + global tooltip portal.
│                            Tab bodies are <XxxTab /> components in the same file.
│                            **Cap at 600 lines**; if it grows, extract tabs.
├── api/
│   └── api.ts             ← axios instance + every backend call. NO JSX, NO React.
├── components/            ← One file per section/component. PascalCase export default.
│   ├── <Domain>Section.tsx ← Visual section for a domain (Buffett, YieldCurve, ...).
│   ├── <Domain>Matrix.tsx  ← Visualisation component (CorrelationMatrix, PriceChart).
│   └── tooltips.tsx        ← Centralised glossary + <MetricInfo />.
└── index.css              ← Tailwind directives.
```

### Rules
- One component per file. Default export. PascalCase name.
- **No `useMemo`/`useEffect` after conditional early returns.** This has bitten
  us three times. Always:
  ```tsx
  function Comp({ x }: Props) {
    const memoA = useMemo(() => ..., [x]);   // ← hooks FIRST
    const memoB = useMemo(() => ..., [x]);
    if (!x) return <Empty />;                // ← THEN early returns
    return <Real />;
  }
  ```
- All axios calls live in `api/api.ts`. Components call `apiService.x()`.
  No `axios.get` inside a component.
- Defensive numerics: any value from the API that's `.toFixed()`'d or used in
  arithmetic must be guarded: `(value ?? 0)`, `value != null ? value : fallback`.
  NaN → JSON null → `.toFixed()` crash chain has bitten us. Don't repeat it.
- No `bg-${color}-400` dynamic Tailwind. Use a lookup map (`BAR_BG`) or
  `tailwind.config.js` `safelist`. Tailwind cannot generate classes that don't
  exist in source at build time.
- Chart.js: when using `Line`/`Bar`, give each a unique `id` prop (StrictMode
  double-mount in dev emits "Canvas is already in use" otherwise). Import and
  register any non-default scale (`LogarithmicScale`, `TimeScale`).
- Components fetch their own data. Don't lift state to App.tsx just because
  two sections share one fetch — call it twice if needed.

---

## 5. Testing — Every Feature Has a Test

### Backend (`backend/tests/`)
- **Framework**: `pytest` + `pytest-asyncio`. Already wired.
- **Rule**: every public function in `metrics/` and `portfolio/` MUST have at
  least one unit test. New endpoints in `main.py` MUST have at least one
  integration test (via `httpx.AsyncClient(app=app)`).
- **Mocking external services**: yfinance and FRED calls go through `DataFetcher`.
  Tests inject a `FakeDataFetcher` via monkeypatch so no test ever hits the
  network.
- **Regression tests for known bugs**: every time we fix a bug that "couldn't
  happen again", write a test that fails if the same regression reappears.
  Examples live in `backend/tests/test_regression_*.py`.
- **Run all tests**: `cd backend && pytest -q`. They must pass before declaring
  a phase done.

### Frontend
- Vitest is **not yet scaffolded** — that's intentional. Add it only when we
  write the first frontend test, not preemptively.
- When added: testing-library/react + jsdom. Place tests next to components
  (`<Component>.test.tsx`).

---

## 6. Gotchas — Things That Have Bitten Us

These are NOT general best-practices; they're project-specific landmines. If
you encounter one of these situations, take the safe path:

### Mixed-timezone Series
- Crypto (BTC-USD, ETH-USD) returns UTC timestamps; US equities (SPY, QQQ) return
  America/New_York. **Always** `tz_convert(None)` / `tz_localize(None)` BEFORE
  any cross-section math (`pct_change`, `corr`, `cov`).
- **Regression test**: `backend/tests/test_regression_correlation_timezone.py`.

### FRED units
- FRED metadata lies in CSV headers — **always verify** the `Units:` field on
  the FRED series page before computing ratios.
- `NCBEILQ027S` is **Millions of USD**, not Billions. Divide by 1000 for
  Billions. (Phase 11 lesson.)
- `WILL5000IND` and `WILL5000PR` are **retired** (404). Don't add them.

### FastAPI route ordering
- Starlette matches routes in **declaration order**, not lexically.
- **Literal routes MUST come BEFORE catch-all `{var}` routes**.
- Example: `/api/macro/buffett-indicator` must precede `/api/macro/{indicator}`.
- **Regression test**: `backend/tests/test_regression_route_ordering.py`.

### yfinance fragility
- Some valid-looking tickers return empty data (`XAU=X`, `DX=F`).
- Some return extra columns (`SPY` has `Capital Gains`).
- Always spike-verify a ticker before adding it to the universe.
- Always check `df.empty` and `len(df) < threshold` after `fetch_price_history`.

### NaN propagation chain
- pandas NaN → `json.dumps(..., allow_nan=True)` produces `NaN` literal which
  is **NOT valid JSON**. FastAPI serialiser maps NaN → `null` (correct for JSON).
- Frontend receives `null`. `null.toFixed()` crashes.
- **Always** guard numeric formatting with `?? 0` or `?? 'N/A'`.

### React rendering rules
- `useState`/`useMemo`/`useEffect` must be at the **top** of the function,
  before any conditional returns. Rules of Hooks — non-negotiable.
- Production builds silently unmount on render error with no console output.
  Always have `<ErrorBoundary>` wrapping `<App>` (already in place).

### Window/Edge process hygiene
- Never `Get-Process node | Stop-Process -Force` indiscriminately — kills the
  OpenClaw gateway (also node). Always target by PID or by Path filter.

---

## 7. Workflow — How a Phase Gets Done

A "phase" is a numbered unit of work documented in `PROGRESS.md`. The standard
loop is:

1. **Read** `STATUS.md` to find the next open phase.
2. **Spike** (if unknown territory): write a tiny throwaway script under
   `screenshots/` or as `backend/spike_<name>.py`. Confirm the API/data shape.
3. **Implement** in `backend/metrics/` (pure) → `backend/main.py` (route) →
   `frontend/src/api/api.ts` (TS type + service) → `frontend/src/components/`
   (component) → `frontend/src/App.tsx` (mount).
4. **Test**: write unit test for the new metric + integration test for the
   endpoint. Run `pytest -q`. Build: `npm run build` (must be 0 TS errors).
5. **Smoke**: `curl` the new endpoint. Check response shape.
6. **Visual verify**: take a screenshot (or visit manually). Verify in DOM.
7. **Docs**: append a row to `PROGRESS.md` (sessions table). Update
   `STATUS.md` phase list. Append a section to `memory/YYYY-MM-DD.md`.
8. **Commit**: write a short message in the project's English/Bulgarian style
   (see `MEMORY.md` for tone).

### Don't
- Skip a step "to save time" — every step catches a different class of bug.
- Push a phase without TS build + pytest + curl smoke + visual verify.
- Add features the user didn't ask for in the same commit.

---

## 8. Documentation Hygiene

The five project docs each have a single owner:

| File | Owns | When updated |
|------|------|--------------|
| `README.md` | What this is + how to start | When adding a runnable command |
| `SPEC.md` | Original vision + roadmap | When scope changes (rare) |
| `STATUS.md` | Phase list, what's done / pending | After every phase closes |
| `PROGRESS.md` | Session-by-session log (numbered) | After every session |
| `HOW_TO_RUN.md` | Concrete runbook for dev + prod | When run commands change |
| `ARCHITECTURE.md` | Module structure + data flow | When modules change |
| `STYLEGUIDE.md` | Code style + conventions | When style rules change |
| `AGENTS.md` | AI/human rules | When a new project-wide rule emerges |
| `MEMORY.md` (workspace root) | Long-term personal + project context | When persistent context emerges |
| `memory/YYYY-MM-DD.md` | Daily raw log | End of every session |

Do not duplicate content across them. Link instead.