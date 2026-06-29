# Crypto Risk Dashboard

Quantitative market analysis platform with risk metrics — built with FastAPI + React.

## 🚀 Quick Start

### Backend

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv
.\venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### API Docs

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 📡 API Endpoints

### Assets
- `GET /api/assets` — List all tracked assets

### Prices
- `GET /api/prices/{symbol}?period=2y` — Get price history
  - Symbols: BTC-USD, ETH-USD, SPY, QQQ, DXY, GLD, TLT, EURUSD=X
  - Periods: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, max

### Risk Metrics
- `GET /api/metrics/{symbol}/summary` — Complete metric summary
- `GET /api/metrics/{symbol}/volatility` — Annualized volatility
- `GET /api/metrics/{symbol}/sharpe` — Sharpe ratio
- `GET /api/metrics/{symbol}/drawdown` — Maximum drawdown
- `GET /api/metrics/{symbol}/var` — Value at Risk (VaR, CVaR)

### Analysis
- `GET /api/analyze/compare?symbols=BTC-USD,ETH-USD,SPY&period=2y` — Compare assets

## 📊 Included Metrics

| Metric | Description |
|--------|-------------|
| **Volatility** | Annualized standard deviation of returns |
| **Sharpe Ratio** | Risk-adjusted return (return / volatility) |
| **Sortino Ratio** | Similar to Sharpe but only downside deviation |
| **Calmar Ratio** | Return / Maximum Drawdown |
| **Max Drawdown** | Largest peak-to-trough decline |
| **VaR (95%, 99%)** | Maximum expected daily loss |
| **CVaR** | Expected loss in worst-case scenarios |

## 🛠️ Tech Stack

- **Backend**: FastAPI (Python)
- **Data**: yfinance, pandas, numpy, scipy
- **Database**: SQLite
- **Frontend**: React + TypeScript (coming next)

## 📁 Project Structure

```
crypto-risk-dashboard/
├── SPEC.md                 # Full specification
├── PROGRESS.md             # Development tracking
├── README.md               # This file
└── backend/
    ├── main.py             # FastAPI application
    ├── requirements.txt    # Python dependencies
    ├── data/
    │   ├── fetcher.py       # yfinance + FRED data fetching
    │   └── database.py      # SQLite operations
    └── metrics/
        ├── volatility.py    # Volatility calculations
        ├── sharpe.py        # Sharpe & Sortino ratios
        ├── drawdown.py      # Drawdown metrics
        └── var.py           # Value at Risk
```

## 🔧 Environment

- Python 3.10+
- Windows/Linux/Mac compatible
- No API keys required for basic usage (yfinance is free)

## 📅 Milestones

- [x] Phase 1: Foundation (MVP) — Backend + Core metrics
- [ ] Phase 2: Portfolio & Correlations
- [ ] Phase 3: Advanced Metrics (MVRV, on-chain)
- [ ] Phase 4: DCA & Backtesting
