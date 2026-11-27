"""Main FastAPI application for the Forex Trading Bot."""
import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from config import get_settings, reload_settings
from mt5_client import get_mt5_client
from signals import get_signal_generator, TradingSignal, SignalType
from backtest import BacktestEngine, run_backtest_cli

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Global state
active_connections: list[WebSocket] = []
analysis_task: Optional[asyncio.Task] = None
latest_signals: dict[str, TradingSignal] = {}
account_info: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global analysis_task

    # Startup
    logger.info("Starting Forex Trading Bot...")
    settings = get_settings()

    # Initialize MT5 client
    client = get_mt5_client()
    if not client.connect():
        logger.error("Failed to connect to MT5 on startup")
    else:
        logger.info("MT5 connected successfully")

    # Start background analysis task
    analysis_task = asyncio.create_task(run_analysis_loop())
    logger.info("Analysis loop started")

    yield

    # Shutdown
    logger.info("Shutting down...")
    if analysis_task:
        analysis_task.cancel()
        try:
            await analysis_task
        except asyncio.CancelledError:
            pass
    client.disconnect()
    logger.info("Shutdown complete")


app = FastAPI(
    title="Forex Trading Bot API",
    description="Real-time forex signal generation and backtesting",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SignalResponse(BaseModel):
    symbol: str
    timeframe: str
    type: str
    strength: str
    entry: float
    sl: float
    tp: float
    risk_reward: float
    confluence_score: int
    conditions: list[str]
    timestamp: str
    atr: float
    risk_pct: float
    position_size: float


class AccountResponse(BaseModel):
    login: int
    balance: float
    equity: float
    margin: float
    free_margin: float
    margin_level: float
    profit: float
    currency: str
    leverage: int


class BacktestRequest(BaseModel):
    symbol: str
    timeframe: str
    start_date: str
    end_date: str
    initial_balance: Optional[float] = None


class SettingsUpdate(BaseModel):
    mt5: Optional[dict] = None
    trading: Optional[dict] = None
    risk: Optional[dict] = None
    indicators: Optional[dict] = None
    signals: Optional[dict] = None


async def run_analysis_loop():
    """Background task that continuously analyzes markets and generates signals."""
    settings = get_settings()
    client = get_mt5_client()
    generator = get_signal_generator()

    while True:
        try:
            # Update account info
            global account_info
            account_info = client.get_account_info() or {}

            # Analyze each symbol
            for symbol in settings.trading.symbols:
                for timeframe in settings.trading.timeframes:
                    try:
                        df = client.get_rates(symbol, timeframe, count=500)
                        if df is not None:
                            signal = generator.analyze(
                                symbol, timeframe, df, account_info.get("balance", 10000)
                            )
                            if signal:
                                key = f"{symbol}_{timeframe}"
                                latest_signals[key] = signal
                                # Broadcast to WebSocket clients
                                await broadcast_signal(signal)
                    except Exception as e:
                        logger.error(f"Error analyzing {symbol} {timeframe}: {e}")

            # Wait before next iteration
            await asyncio.sleep(settings.dashboard.update_interval_seconds)

        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Analysis loop error: {e}")
            await asyncio.sleep(5)


async def broadcast_signal(signal: TradingSignal):
    """Broadcast signal to all connected WebSocket clients."""
    if not active_connections:
        return

    message = {
        "type": "signal",
        "data": signal.to_dict(),
    }

    disconnected = []
    for ws in active_connections:
        try:
            await ws.send_json(message)
        except Exception:
            disconnected.append(ws)

    # Clean up disconnected clients
    for ws in disconnected:
        active_connections.remove(ws)


async def broadcast_account_update():
    """Broadcast account info to all connected WebSocket clients."""
    if not active_connections:
        return

    message = {
        "type": "account",
        "data": account_info,
    }

    disconnected = []
    for ws in active_connections:
        try:
            await ws.send_json(message)
        except Exception:
            disconnected.append(ws)

    for ws in disconnected:
        active_connections.remove(ws)


# REST Endpoints
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


@app.get("/api/account", response_model=AccountResponse)
async def get_account():
    """Get current account information."""
    client = get_mt5_client()
    info = client.get_account_info()
    if info is None:
        raise HTTPException(status_code=503, detail="MT5 not connected")
    return info


@app.get("/api/signals", response_model=list[SignalResponse])
async def get_signals(symbol: Optional[str] = None, timeframe: Optional[str] = None):
    """Get latest signals, optionally filtered."""
    signals = []
    for key, signal in latest_signals.items():
        if symbol and not key.startswith(symbol):
            continue
        if timeframe and not key.endswith(timeframe):
            continue
        signals.append(signal.to_dict())
    return signals


@app.get("/api/signals/{symbol}/{timeframe}", response_model=SignalResponse)
async def get_signal(symbol: str, timeframe: str):
    """Get latest signal for specific symbol/timeframe."""
    key = f"{symbol}_{timeframe}"
    if key not in latest_signals:
        raise HTTPException(status_code=404, detail="No signal available")
    return latest_signals[key].to_dict()


@app.get("/api/market-data/{symbol}/{timeframe}")
async def get_market_data(symbol: str, timeframe: str, count: int = 200):
    """Get recent market data with indicators."""
    client = get_mt5_client()
    df = client.get_rates(symbol, timeframe, count=count)
    if df is None:
        raise HTTPException(status_code=404, detail="No data available")

    from indicators import calculate_all_indicators
    df = calculate_all_indicators(df)

    # Return last N candles as JSON
    data = df.tail(count).reset_index().to_dict(orient="records")
    return {"symbol": symbol, "timeframe": timeframe, "data": data}


@app.get("/api/positions")
async def get_positions(symbol: Optional[str] = None):
    """Get open positions."""
    client = get_mt5_client()
    return client.get_positions(symbol)


@app.get("/api/orders")
async def get_orders(symbol: Optional[str] = None):
    """Get pending orders."""
    client = get_mt5_client()
    return client.get_orders(symbol)


@app.post("/api/backtest")
async def run_backtest(request: BacktestRequest):
    """Run a backtest."""
    from datetime import datetime

    engine = BacktestEngine()
    try:
        result = engine.run(
            symbol=request.symbol,
            timeframe=request.timeframe,
            start_date=datetime.fromisoformat(request.start_date),
            end_date=datetime.fromisoformat(request.end_date),
            initial_balance=request.initial_balance,
        )
        return result.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/settings")
async def get_settings_endpoint():
    """Get current settings."""
    settings = get_settings()
    return {
        "mt5": {"login": settings.mt5.login, "server": settings.mt5.server},
        "trading": settings.trading.model_dump(),
        "risk": settings.risk.model_dump(),
        "indicators": settings.indicators.model_dump(),
        "signals": settings.signals.model_dump(),
        "backtest": settings.backtest.model_dump(),
        "dashboard": settings.dashboard.model_dump(),
    }


@app.post("/api/settings")
async def update_settings(update: SettingsUpdate):
    """Update settings (requires restart for MT5 changes)."""
    # This would update the YAML file
    # For now, just reload
    reload_settings()
    return {"status": "reloaded", "message": "Some changes require restart"}


@app.post("/api/connect")
async def connect_mt5():
    """Reconnect to MT5."""
    client = get_mt5_client()
    client.disconnect()
    success = client.connect()
    return {"connected": success}


@app.post("/api/disconnect")
async def disconnect_mt5():
    """Disconnect from MT5."""
    client = get_mt5_client()
    client.disconnect()
    return {"disconnected": True}


# WebSocket Endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket for real-time updates."""
    await websocket.accept()
    active_connections.append(websocket)
    logger.info(f"WebSocket connected. Total: {len(active_connections)}")

    # Send initial data
    await websocket.send_json({"type": "init", "data": {"account": account_info, "signals": {k: v.to_dict() for k, v in latest_signals.items()}}})

    try:
        while True:
            # Keep connection alive, handle incoming messages
            data = await websocket.receive_json()
            if data.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
            elif data.get("type") == "subscribe":
                # Could implement symbol-specific subscriptions
                pass
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        if websocket in active_connections:
            active_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Total: {len(active_connections)}")


if __name__ == "__main__":
    import uvicorn
    settings = get_settings()
    uvicorn.run(
        "main:app",
        host=settings.dashboard.host,
        port=settings.dashboard.port,
        reload=True,
    )