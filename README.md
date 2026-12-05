# NEXTRA AI Trading Lab

Starter MVP: Next.js frontend + FastAPI backend for Forex charting, candle replay,
native indicator scripts, a deliberately limited Pine-compatible subset, and a basic
bar-by-bar backtest engine.

## Requirements
- Node.js 20+
- Python 3.11+

## Run backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Run frontend
In another terminal:
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:3000. The frontend expects the API at http://localhost:8000.

## Data notes
The app starts with clearly-labelled DEMO candles so the UI works immediately.
They are synthetic and MUST NOT be treated as tradable market data. For actual Forex
live and historical data, configure a provider in `backend/app/providers.py`.
Do not put provider API keys in frontend code. Use environment variables on the backend.

## Script support
This is not a complete TradingView Pine Script runtime. Pine v5/v6 has a large language
surface and TradingView's execution model is proprietary. This MVP accepts a small,
explicitly documented Pine-compatible subset:
- `//@version=5` or `//@version=6`
- `indicator(...)` or `strategy(...)`
- `plot(close)`, `plot(open)`, `plot(high)`, `plot(low)`
- `plot(ta.sma(close, N))`
- `plot(ta.ema(close, N))`
- `plot(ta.rsi(close, N))`
- `plot(ta.atr(N))`
- `plotshape(condition)` is not implemented yet
- Native script syntax: `sma(close, 20)`, `ema(close, 20)`, `rsi(close, 14)`,
  `atr(14)`, `buy_when(rsi(close, 14) < 30)`, `sell_when(rsi(close, 14) > 70)`

Unsupported Pine statements are rejected with an explanatory error rather than silently
producing misleading output. The Pine parser is intentionally conservative.

## MVP limitations
- Replay is client-controlled and uses the loaded candle series.
- Live mode currently polls the backend provider adapter; demo provider returns demo data.
- Backtest fills at the next bar open after a signal, with no spread, slippage, swap,
  commissions, partial fills, or broker execution.
- This is an educational research tool, not investment advice or an execution platform.
