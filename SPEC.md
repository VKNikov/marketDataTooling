# Crypto Risk Dashboard — SPEC.md

## 🎯 Vision

A quantitative market analysis platform inspired by IntoTheCryptoverse.com, providing:
- Risk metrics for crypto and traditional assets
- Portfolio analysis tools
- DCA and backtesting simulations
- Modern Portfolio Theory optimization
- Visual charts and indicators

**Goal:** Build a personal/internal tool with similar capabilities — no subscription, no limits.

---

## 🏗️ Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   yfinance      │────▶│   FastAPI       │────▶│   React UI      │
│   (Python)      │     │   Backend       │     │   (TypeScript)  │
├─────────────────┤     ├─────────────────┤     ├─────────────────┤
│   FRED API      │     │   SQLite        │     │   Chart.js      │
│   (Macro data)  │     │   Database      │     │   TradingView   │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

---

## 📊 Data Sources

| Source | Data | Cost |
|--------|------|------|
| yfinance | Historical prices, OHLCV | Free |
| FRED (Federal Reserve) | Inflation, interest rates, GDP, DXY | Free |
| Yahoo Finance | Real-time delayed quotes | Free |
| Glassnode (optional) | On-chain metrics (MVRV, NVT, etc.) | Freemium |

---

## 📋 Feature Roadmap

### Phase 1: Foundation (MVP)
- [ ] **Data Pipeline**
  - [ ] yfinance integration for BTC, ETH, SPY, QQQ, DXY, GOLD
  - [ ] FRED API for macro indicators
  - [ ] SQLite database schema
  - [ ] Daily data fetch cron job

- [ ] **Core Risk Metrics**
  - [ ] Daily returns calculation
  - [ ] Volatility (annualized std dev)
  - [ ] Sharpe Ratio
  - [ ] Sortino Ratio
  - [ ] Maximum Drawdown
  - [ ] Value at Risk (VaR) — 95%, 99%

- [ ] **Basic Dashboard UI**
  - [ ] Asset selector (BTC, ETH, SPY, etc.)
  - [ ] Time range selector (1M, 3M, 6M, 1Y, 3Y, ALL)
  - [ ] Summary cards with key metrics
  - [ ] Price chart (Chart.js)

### Phase 2: Portfolio & Correlations
- [ ] **Correlation Analysis**
  - [ ] Correlation matrix (all assets vs all)
  - [ ] Rolling correlation (30d, 90d)
  - [ ] Visual heatmap

- [ ] **Portfolio Metrics**
  - [ ] Portfolio volatility
  - [ ] Portfolio Sharpe ratio
  - [ ] Asset allocation visualization (pie chart)

### Phase 3: Advanced Metrics (IntoTheCryptoverse style)
- [ ] **On-Chain Metrics**
  - [ ] MVRV Z-Score
  - [ ] Stock-to-Flow (optional)
  - [ ] Bitcoin Dominance chart

- [ ] **Macro Indicators**
  - [ ] US Inflation overlay
  - [ ] Interest Rates overlay
  - [ ] Recession probability indicator

### Phase 4: Simulations
- [ ] **DCA Simulator**
  - [ ] Configure amount, frequency, dates
  - [ ] Calculate avg cost, total return
  - [ ] Visualize DCA performance

- [ ] **Portfolio Backtester**
  - [ ] Mean-Variance Optimization
  - [ ] Efficient frontier visualization
  - [ ] Optimal allocation calculator

---

## 🗄️ Database Schema

### Table: prices
```sql
CREATE TABLE prices (
  id INTEGER PRIMARY KEY,
  symbol TEXT NOT NULL,        -- 'BTC-USD', 'ETH-USD', etc.
  date DATE NOT NULL,
  open REAL,
  high REAL,
  low REAL,
  close REAL,
  volume REAL,
  adjusted_close REAL,
  UNIQUE(symbol, date)
);
```

### Table: macro_indicators
```sql
CREATE TABLE macro_indicators (
  id INTEGER PRIMARY KEY,
  indicator TEXT NOT NULL,     -- 'CPI', 'FEDFUNDS', 'DXY', etc.
  date DATE NOT NULL,
  value REAL NOT NULL,
  UNIQUE(indicator, date)
);
```

### Table: metrics_cache
```sql
CREATE TABLE metrics_cache (
  id INTEGER PRIMARY KEY,
  symbol TEXT NOT NULL,
  metric_name TEXT NOT NULL,   -- 'sharpe_ratio', 'volatility', etc.
  period_days INTEGER,
  value REAL NOT NULL,
  calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(symbol, metric_name, period_days)
);
```

---

## 🔧 API Endpoints (FastAPI)

### Data
- `GET /api/assets` — List available assets
- `GET /api/prices/{symbol}` — Get price history
- `GET /api/macro/{indicator}` — Get macro indicator history

### Metrics
- `GET /api/metrics/{symbol}/volatility` — Annualized volatility
- `GET /api/metrics/{symbol}/sharpe` — Sharpe ratio
- `GET /api/metrics/{symbol}/drawdown` — Max drawdown
- `GET /api/metrics/{symbol}/var` — Value at Risk

### Portfolio
- `GET /api/portfolio/correlation` — Correlation matrix
- `POST /api/portfolio/optimize` — Mean-variance optimization

### Analysis
- `POST /api/analyze/dca` — DCA simulation
- `GET /api/analyze/mvrv` — MVRV Z-Score

---

## 📁 Project Structure

```
crypto-risk-dashboard/
├── SPEC.md                 # This file
├── PROGRESS.md             # Tracking milestones
├── backend/
│   ├── requirements.txt
│   ├── main.py             # FastAPI app
│   ├── data/
│   │   ├── fetcher.py      # yfinance + FRED
│   │   └── database.py     # SQLite operations
│   ├── metrics/
│   │   ├── volatility.py
│   │   ├── sharpe.py
│   │   ├── drawdown.py
│   │   └── var.py
│   └── api/
│       └── routes.py
├── frontend/
│   ├── package.json
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   └── api/
│   └── public/
└── docker-compose.yml      # Optional
```

---

## 🚀 Quick Start Commands

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend
cd frontend
npm install
npm start
```

---

## 📅 Created

Date: 2026-06-27
Author: Zeus (AI Assistant)
