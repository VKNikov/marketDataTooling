# STYLEGUIDE.md — Code Style and Conventions

The rules every PR must follow. Apply them to backend Python, frontend
TypeScript, and any future tests or scripts.

Read `ARCHITECTURE.md` first (where to put things). Read `AGENTS.md` for the
non-negotiable principles (DRY, KISS, YAGNI, SoC).

---

## 1. General Principles (both Python and TypeScript)

1. **Readability > cleverness.** If a junior can't understand it on first read,
   simplify.
2. **One responsibility per file.** If the file's purpose can be summarised in
   one sentence without "and", you're good.
3. **One responsibility per function.** 30 lines is a soft cap. 50 is a hard
   cap — extract.
4. **Name things for what they ARE, not what they DO at the call site.**
   - Good: `calculate_sharpe_ratio(prices, risk_free_rate)`
   - Bad: `helper(x)` or `do_stuff(prices)`
5. **Comments explain WHY, not WHAT.** If a comment explains *what* the next
   line does, delete it. If it explains *why this approach* (a trade-off, a
   constraint, a citation), keep it.
6. **No dead code.** Delete commented-out blocks, unused imports, unused
   variables. VCS remembers.
7. **No magic numbers.** Name them: `TRADING_DAYS_PER_YEAR = 252`,
   `FRED_CSV_TIMEOUT_SECONDS = 30`, etc. The name should explain the unit.

---

## 2. Backend — Python

### 2.1 Tooling
- **Python 3.13** (see `backend/requirements.txt`).
- **Linting / formatting**: black + flake8 (config in `pyproject.toml` —
  TODO: add). Until then, follow PEP 8.
- **Type hints everywhere** on public function signatures. Internal helpers
  get hints if they're non-trivial.
- **Tests**: `pytest` + `pytest-asyncio` (see `backend/tests/`).

### 2.2 File Structure
Every Python file in `backend/` opens with a module docstring:

```python
"""
Short one-liner describing what this module computes.

If the module is part of a phase (e.g. Phase 11 Buffett Indicator), reference
the phase in the docstring.
"""
from __future__ import annotations  # enables PEP 604 union syntax on 3.9+

import ...

# --- Constants (ALL_CAPS) -----------------------------------------------

DEFAULT_TRADING_DAYS = 252
CRYPTO_TRADING_DAYS = 365

# --- Pure functions -----------------------------------------------------

def calculate_something(prices: pd.Series, ...) -> float:
    """..."""
    ...
```

### 2.3 Function Signature Style
```python
def function_name(
    positional_required: pd.Series,
    optional_keyword: int = 252,
    *,
    flag: bool = False,
    return_interpretation: bool = True,
) -> tuple[float, dict] | float:
    """One-line summary.

    Longer description if needed.

    Args:
        positional_required: Description with type info implied by signature.
        optional_keyword: Description. Default 252 (US equity trading days).
        flag: Description.
        return_interpretation: If True, also return a human-readable dict.

    Returns:
        Either a float (when return_interpretation=False) or a (value, interp)
        tuple. Never both.

    Raises:
        ValueError: If prices has fewer than 30 points.
    """
```

- **No mutable default arguments** (`def f(x=[])`). Use `None` and check.
- **Args listed in docstring** in the same order as in the signature.
- **Returns** section explicitly typed and described.
- **Raises** section if the function may throw.

### 2.4 Naming
- **snake_case** for functions, variables, modules, packages.
- **PascalCase** for classes (we use very few — `DataFetcher` is one).
- **ALL_CAPS_SNAKE** for module-level constants.
- **Acronyms are 2 letters capped** (`Http`, `Id`), 3+ letters lowercase
  (`Url`, `Api`). PEP 8 rule.
- **Metric files** match the metric name: `volatility.py` exports
  `calculate_volatility(...)`. Don't add unrelated exports to a file.

### 2.5 Imports
```python
# 1. Standard library (alphabetical)
import asyncio
import logging
from typing import Optional

# 2. Third-party (alphabetical)
import numpy as np
import pandas as pd
from fastapi import HTTPException

# 3. Local (relative imports only)
from .volatility import calculate_volatility
from data.fetcher import get_fetcher
```

- No wildcard imports (`from x import *`) outside `__init__.py` `__all__`.
- No unused imports — linters catch them.
- `numpy` is imported as `np`, `pandas` as `pd`, `matplotlib.pyplot` as `plt`.

### 2.6 Error Handling
```python
# GOOD — catch specific, log, re-raise or convert
try:
    df = await fetcher.fetch_price_history(symbol)
except ConnectionError as exc:
    logger.warning("yfinance failed for %s: %s", symbol, exc)
    errors.append({"symbol": symbol, "error": "network"})
    continue

# BAD — bare except, silent swallow
try:
    do_thing()
except:
    pass

# BAD — too broad
try:
    do_thing()
except Exception:
    return None
```

- Catch the narrowest exception type you can.
- If you convert an exception to a return value, document that in the docstring.
- Never `except: pass`. Never `except Exception: pass`.

### 2.7 Logging
- Use the module-level logger: `logger = logging.getLogger(__name__)`.
- Log levels: `DEBUG` (diagnostic), `INFO` (lifecycle), `WARNING` (recoverable
  problem), `ERROR` (operation failed), `CRITICAL` (whole process in trouble).
- Never `print(...)` in production code. Use `logger.info(...)`.
- Format: `f"prefix: {value}"` (lazy interpolation is fine but readability wins
  here — keep it simple).

### 2.8 Pandas / NumPy Patterns
- **Always** `pct_change(fill_method=None)` — the default `fill_method` is
  deprecated in modern pandas.
- **Always** check `df.empty` and `len(df) < threshold` after fetches.
- **Always** normalise timezones before any cross-section math
  (`tz_convert(None)` or `tz_localize(None)`).
- **Always** `dropna()` after inner-joins before computing corr/cov.
- **Never** use `.iloc[i, j]` without first checking shape.
- **NaN sanitisation**: `main.py` has `sanitize_for_json()`. Call it on any
  response that contains pandas-derived numbers.

### 2.9 Pydantic Models for New Endpoints
When adding a complex endpoint, prefer a Pydantic response model over a bare
dict:
```python
class BuffettIndicatorResponse(BaseModel):
    latest: BuffettIndicatorLatest
    regime: BuffettIndicatorRegime
    percentile_rank: float
    # ...

@app.get("/api/macro/buffett-indicator", response_model=BuffettIndicatorResponse)
async def buffett_indicator(...): ...
```
This gives OpenAPI schema validation, automatic docs, and prevents typos in
the JSON shape.

### 2.10 Single Source of Truth
- **Default assets**: `backend/data/asset_universe.py:DEFAULT_ASSETS`. Not
  hardcoded anywhere else.
- **FRED indicators**: `backend/data/fetcher.py:FRED_INDICATORS`. Not in
  `main.py`.
- **Trading days**: 252 for equities, 365 for crypto. Pass as kwarg, don't
  hardcode.
- **Regime thresholds** (Buffett etc.): one named tuple per module that uses
  it. Update once.

---

## 3. Frontend — TypeScript / React

### 3.1 Tooling
- **TypeScript 5.5** (strict mode, see `frontend/tsconfig.json`).
- **Build**: `npm run build` runs `tsc && vite build`. **Both must succeed.**
- **Bundler**: Vite 5.
- **No ESLint / Prettier config yet** — TODO. Until then, follow the conventions
  below.

### 3.2 File Naming
- **Components**: `PascalCase.tsx` (e.g. `BuffettIndicatorSection.tsx`).
  Always default export.
- **Hooks**: `useCamelCase.ts` (e.g. `useDebouncedFetch.ts`).
- **API/types**: `camelCase.ts` (e.g. `api.ts`).
- **Tests** (when added): `ComponentName.test.tsx` colocated.

### 3.3 Component Template
```tsx
import { useState, useEffect, useMemo } from 'react';
import { apiService, MyResponse } from '../api/api';
import { MetricInfo } from './tooltips';

interface MySectionProps {
  period: string;
}

export default function MySection({ period }: MySectionProps) {
  // 1. State (all hooks at the top, BEFORE any conditional return)
  const [data, setData] = useState<MyResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const derivedThing = useMemo(() => {
    if (!data) return null;
    return data.values.map(v => v * 2);
  }, [data]);

  // 2. Effects
  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    apiService.getMyThing(period)
      .then(d => { if (!cancelled) setData(d); })
      .catch(e => { if (!cancelled) setError(e.message); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [period]);

  // 3. Conditional early returns (AFTER all hooks)
  if (loading) return <Skeleton />;
  if (error) return <ErrorBanner message={error} />;
  if (!data) return null;

  // 4. Render
  return (
    <div className="bg-slate-800 rounded-lg p-4">
      <h3 className="font-semibold inline-flex items-center gap-1">
        My Section <MetricInfo metric="my_thing" idSuffix="my-section" />
      </h3>
      {derivedThing && <p>{derivedThing.length} values</p>}
    </div>
  );
}
```

### 3.4 Hooks Order (the rule that bit us 3×)
```
useState declarations → useMemo declarations → useEffect declarations
                    ↓
          conditional early returns (loading / error / !data)
                    ↓
                    JSX render
```
**Never** place a `useMemo` or `useEffect` after a conditional `return`. The
linter would catch it in dev; in production it silently unmounts the tree.

### 3.5 Defensive Numerics
```tsx
// GOOD — guard against null/undefined from API
<span>{(value ?? 0).toFixed(2)}</span>
<span>{value != null ? value.toFixed(2) : 'N/A'}</span>
<span>{value?.toFixed(2) ?? 'N/A'}</span>  // also fine

// BAD — crashes if value is null (NaN → JSON null)
<span>{value.toFixed(2)}</span>
```
The chain `pandas NaN → json null → JS .toFixed()` has crashed this app
twice. Don't repeat it.

### 3.6 Naming
- **Components**: PascalCase (`BuffettIndicatorSection`).
- **Functions / variables**: camelCase (`loadCompareData`, `selectedPeriod`).
- **Constants**: UPPER_SNAKE_CASE (`DEFAULT_SYMBOLS`, `PERIODS`).
- **Type aliases**: PascalCase (`CompareResponse`, `BuffettIndicatorLatest`).
- **Boolean variables**: `is...`, `has...`, `should...`. Not `flag` or `active`.

### 3.7 Tailwind
- Prefer utility classes inline over custom CSS.
- Use the existing palette (`slate-`, `blue-`, `emerald-`, `red-`, `cyan-`,
  `yellow-`, `orange-`) consistently. Don't add a new colour without a reason.
- **No dynamic Tailwind class names** like `bg-${color}-400`. Tailwind can't
  see them at build time. Use a lookup map instead:
  ```tsx
  const BAR_BG: Record<string, string> = {
    slate: 'bg-slate-500',
    emerald: 'bg-emerald-500',
    // ...
  };
  const className = BAR_BG[color];
  ```
  Or add to `safelist` in `tailwind.config.js`.

### 3.8 Chart.js
- **Register scales explicitly** — `LinearScale` is default; `LogarithmicScale`
  and `TimeScale` are NOT. Import and `ChartJS.register(...)` them.
- **Unique `id` per chart** to avoid "Canvas is already in use" warnings in
  React StrictMode dev double-mount.
- Prefer inline SVG for single-line / small charts — Chart.js adds 200 KB
  to the bundle and the headless Edge render is unstable.

### 3.9 React-Tooltip
- One global `<ReactTooltip id="app-metric-tooltip" />` in App.tsx.
- Components just add `data-tooltip-id="app-metric-tooltip"` and
  `data-tooltip-content="..."` to any element.

### 3.10 Imports
```tsx
// 1. React
import { useState, useEffect } from 'react';

// 2. Third-party (alphabetical by package)
import { Activity } from 'lucide-react';
import { Bar } from 'react-chartjs-2';

// 3. Local (relative paths)
import { apiService } from '../api/api';
import { MetricInfo } from './tooltips';
```

---

## 4. Tests (backend for now)

### 4.1 Layout
```
backend/tests/
├── __init__.py
├── conftest.py                   ← shared fixtures
├── test_metrics_volatility.py
├── test_metrics_sharpe.py
├── test_metrics_drawdown.py
├── test_metrics_var.py
├── test_metrics_correlation.py
├── test_metrics_dca.py
├── test_metrics_backtest.py
├── test_metrics_stock_valuation.py
├── test_metrics_btc_cycle.py
├── test_metrics_cycle_analysis.py
├── test_data_fetcher.py          ← mock yfinance/FRED
├── test_data_database.py         ← in-memory SQLite
├── test_portfolio_optimization.py
├── test_regression_correlation_timezone.py
├── test_regression_route_ordering.py
├── test_regression_fred_units.py
└── test_api_integration.py       ← FastAPI endpoint smoke tests via httpx
```

### 4.2 Test Style
```python
import pytest
import pandas as pd
from metrics.volatility import calculate_volatility


class TestCalculateVolatility:
    """Tests for the calculate_volatility function."""

    def test_constant_prices_have_zero_volatility(self):
        """A constant price series should have volatility of exactly 0."""
        prices = pd.Series([100.0] * 100)
        assert calculate_volatility(prices) == pytest.approx(0.0)

    def test_known_input_matches_known_output(self):
        """A 1% daily return for 252 days → annualised vol of 1% (one period)."""
        prices = pd.Series([100.0 * (1.01 ** i) for i in range(252)])
        assert calculate_volatility(prices) == pytest.approx(0.01, abs=1e-6)

    def test_raises_on_empty_input(self):
        """Passing an empty Series should raise ValueError, not return NaN."""
        with pytest.raises(ValueError, match="Not enough data"):
            calculate_volatility(pd.Series([], dtype=float))

    @pytest.mark.parametrize("trading_days,expected_factor", [
        (252, 1.0),    # baseline: 1.0× scaling
        (365, 365**0.5 / 252**0.5),
    ])
    def test_annualisation_factor(self, trading_days, expected_factor):
        prices = pd.Series([100.0 * (1.01 ** i) for i in range(max(trading_days, 252))])
        baseline = calculate_volatility(prices, trading_days=252)
        scaled = calculate_volatility(prices, trading_days=trading_days)
        assert scaled == pytest.approx(baseline * expected_factor)
```

### 4.3 What Every Test File Gets
- **One test class per public function** (or grouping of related functions).
- **At least 3 tests** per function:
  1. A trivial/baseline input → known output.
  2. A representative realistic input → known output (computed by hand or
     documented).
  3. An error case (empty, NaN, mismatched shape, out-of-range) → specific
     exception or documented fallback.
- **One regression test per known bug** in `test_regression_*.py`.

### 4.4 Mocking I/O
```python
# conftest.py
@pytest.fixture
def fake_fetcher():
    """Returns a DataFetcher whose yfinance/FRED calls return canned data."""
    fetcher = DataFetcher()
    fetcher._cache["price_BTC-USD_2y_1d"] = make_synthetic_btc_df()
    # ...
    return fetcher

# In a test
def test_correlation_endpoint(monkeypatch, client, fake_fetcher):
    monkeypatch.setattr("main.get_fetcher", lambda: fake_fetcher)
    r = client.get("/api/analyze/correlation?symbols=BTC-USD,ETH-USD,SPY&period=2y")
    assert r.status_code == 200
    assert r.json()["insights"]["average_correlation"] is not None
```

---

## 5. Commit and PR Style

- **One phase per commit** (or one logical change). Don't bundle unrelated
  refactors with a feature.
- **Commit message format**:
  ```
  Phase <N>: <short title>

  - <bullet 1: what changed>
  - <bullet 2: what changed>
  - <bullet 3: tests added/updated>

  Smoke: <endpoint> → <expected value>
  ```
- **Before committing**:
  - `cd backend && pytest -q` (must pass).
  - `cd frontend && npm run build` (must show 0 TS errors).
  - `curl` the new/changed endpoints.
  - Update `PROGRESS.md` with the session row.

---

## 6. Things That Are NOT in Style (yet, by design)

We don't have these yet. Don't preemptively add them:

- ESLint / Prettier config
- Pre-commit hooks
- CI workflow (`.github/workflows/ci.yml`)
- Frontend test framework (Vitest)
- Storybook / component library
- DTO / OpenAPI codegen

Add each only when we actually need it.