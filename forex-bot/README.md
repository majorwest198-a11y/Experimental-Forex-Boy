# Forex Trading Bot

A comprehensive forex trading bot with real-time signal generation, backtesting, and a modern React dashboard.

## Features

- **Real-time Market Analysis**: Connects to MetaTrader 5 for live forex data
- **Technical Indicators**: RSI, MACD, Moving Averages, Bollinger Bands, ATR, ADX, Stochastic RSI
- **Signal Generation**: Multi-confluence scoring system with configurable conditions
- **Risk Management**: Position sizing based on account risk %, ATR-based SL/TP
- **Backtesting Engine**: Historical strategy validation with detailed metrics
- **Modern Dashboard**: Real-time charts, signals, positions, and account monitoring
- **WebSocket Updates**: Live signal and account updates without polling

## Architecture

```
forex-bot/
├── backend/                 # FastAPI Python backend
│   ├── main.py             # API server & WebSocket
│   ├── config.py           # Configuration management
│   ├── mt5_client.py       # MetaTrader 5 integration
│   ├── indicators.py       # Technical indicators
│   ├── signals.py          # Signal generation engine
│   └── backtest.py         # Backtesting engine
├── frontend/               # React + TypeScript dashboard
│   ├── src/
│   │   ├── components/     # Reusable UI components
│   │   ├── pages/          # Page components
│   │   ├── hooks/          # Custom React hooks
│   │   ├── api.ts          # API client
│   │   ├── store.ts        # Zustand state management
│   │   └── types.ts        # TypeScript types
│   └── ...
└── config/                 # Configuration files
    ├── settings.yaml       # Main configuration
    └── .env.example        # Environment variables template
```

## Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **MetaTrader 5** installed and configured
- **MetaTrader 5 Python package** (included in requirements)

## Quick Start

### 1. Clone and Setup Backend

```bash
cd forex-bot/backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp ../config/.env.example .env
# Edit .env with your MT5 credentials
```

### 2. Configure MetaTrader 5

Edit `.env` with your MT5 credentials:
```env
MT5_LOGIN=12345678
MT5_PASSWORD=your_password
MT5_SERVER=YourBroker-Server
MT5_PATH=C:\Program Files\MetaTrader 5\terminal64.exe
```

### 3. Start Backend Server

```bash
# From backend directory
python main.py
```

Server runs at `http://localhost:8000` with WebSocket at `ws://localhost:8000/ws`

### 4. Setup Frontend

```bash
cd forex-bot/frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Frontend runs at `http://localhost:3000` (proxies API to backend)

## Configuration

### Main Settings (`config/settings.yaml`)

Key configuration sections:

- **mt5**: Connection credentials
- **trading**: Symbols, timeframes, spread limits
- **risk**: Position sizing, max drawdown, risk:reward ratios
- **indicators**: Technical indicator parameters
- **signals**: Confluence scoring, cooldowns, trend filters
- **backtest**: Historical test parameters
- **dashboard**: Server ports, update intervals

### Symbol Configuration

Default symbols (major pairs):
- EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD, NZDUSD, EURGBP, EURJPY

Timeframes: M15, H1, H4 (primary: H1)

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /health` | Health check |
| `GET /api/account` | Account info |
| `GET /api/signals` | All latest signals |
| `GET /api/signals/{symbol}/{timeframe}` | Specific signal |
| `GET /api/market-data/{symbol}/{timeframe}` | OHLCV + indicators |
| `GET /api/positions` | Open positions |
| `GET /api/orders` | Pending orders |
| `POST /api/backtest` | Run backtest |
| `GET /api/settings` | Get configuration |
| `POST /api/settings` | Update configuration |
| `POST /api/connect` | Reconnect MT5 |
| `POST /api/disconnect` | Disconnect MT5 |
| `WS /ws` | Real-time updates |

## Signal Generation Logic

The bot uses a **confluence scoring system** (0-7 points):

### Buy Conditions (each adds points):
- Trend Up (MA alignment): +2
- MACD Bullish Cross: +2
- MA Bullish Cross: +1
- RSI Oversold (<30): +1
- RSI Bullish Divergence: +2
- Price Near Support: +1
- MACD Histogram Increasing: +1
- BB Squeeze Breakout Up: +2
- Strong Trend (ADX > 25): +1

### Sell Conditions (mirrored):
- Trend Down: +2
- MACD Bearish Cross: +2
- MA Bearish Cross: +1
- RSI Overbought (>70): +1
- RSI Bearish Divergence: +2
- Price Near Resistance: +1
- BB Squeeze Breakout Down: +2
- Strong Trend: +1

**Minimum score for signal**: 3 (configurable)

### Risk Management
- **Position Size**: Fixed % of account per trade (default 2%)
- **Stop Loss**: ATR × 1.5 (configurable)
- **Take Profit**: ATR × 3.0 (configurable)
- **Min Risk:Reward**: 1:2 (configurable)
- **Max Open Trades**: 5 (configurable)
- **Signal Cooldown**: 60 minutes per symbol (configurable)

## Backtesting

Run backtests via API or CLI:

```bash
# CLI
cd backend
python backtest.py --symbol EURUSD --timeframe H1 --start 2024-01-01 --end 2024-12-31

# API
POST /api/backtest
{
  "symbol": "EURUSD",
  "timeframe": "H1",
  "start_date": "2024-01-01",
  "end_date": "2024-12-31",
  "initial_balance": 10000
}
```

### Backtest Metrics
- Win Rate, Profit Factor, Sharpe Ratio
- Max Drawdown (absolute & %)
- Average Win/Loss, Avg Risk:Reward
- Equity curve, Trade list

## Dashboard Features

- **Real-time Charts**: Candlesticks with MA, Bollinger Bands overlays
- **Signal Cards**: Detailed entry/SL/TP with conditions met
- **Account Panel**: Balance, equity, margin, P&L
- **Positions Table**: Live P&L for open trades
- **Orders Table**: Pending orders
- **Risk Indicators**: Visual risk bars for daily risk, margin usage
- **Multi-symbol/Timeframe**: Quick switching in header
- **WebSocket Live Updates**: No manual refresh needed

## Development

### Backend Development
```bash
cd backend
# Run with auto-reload
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development
```bash
cd frontend
npm run dev
```

### Type Checking
```bash
cd frontend
npx tsc --noEmit
```

### Linting
```bash
cd frontend
npm run lint
```

## Production Deployment

### Backend
```bash
# Using gunicorn
pip install gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Frontend
```bash
cd frontend
npm run build
# Serve dist/ with nginx or any static server
```

### Docker (Optional)
```dockerfile
# Backend
FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install -r requirements.txt
COPY backend/ .
CMD ["gunicorn", "main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]

# Frontend
FROM node:18-alpine AS builder
WORKDIR /app
COPY frontend/package*.json .
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
```

## Important Disclaimers

⚠️ **This is educational software. Not financial advice.**

- **Test thoroughly** on demo accounts before live trading
- **Past performance ≠ future results**
- **Forex trading involves substantial risk of loss**
- **Never risk more than you can afford to lose**
- **The bot has no guarantee of profitability**

## License

MIT License - Feel free to modify and use for your own trading.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

## Support

For issues and questions, please open a GitHub issue.