"""MetaTrader 5 data client for fetching market data."""
import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional
from contextlib import contextmanager
import logging

from config import get_settings

logger = logging.getLogger(__name__)

TIMEFRAME_MAP = {
    "M1": mt5.TIMEFRAME_M1,
    "M5": mt5.TIMEFRAME_M5,
    "M15": mt5.TIMEFRAME_M15,
    "M30": mt5.TIMEFRAME_M30,
    "H1": mt5.TIMEFRAME_H1,
    "H4": mt5.TIMEFRAME_H4,
    "D1": mt5.TIMEFRAME_D1,
    "W1": mt5.TIMEFRAME_W1,
    "MN1": mt5.TIMEFRAME_MN1,
}


class MT5Client:
    """Wrapper for MetaTrader 5 connection and data retrieval."""

    def __init__(self):
        self.settings = get_settings()
        self._connected = False

    def connect(self) -> bool:
        """Initialize connection to MT5 terminal."""
        if self._connected:
            return True

        kwargs = {
            "login": self.settings.mt5.login,
            "password": self.settings.mt5.password,
            "server": self.settings.mt5.server,
        }
        if self.settings.mt5.path:
            kwargs["path"] = self.settings.mt5.path

        if not mt5.initialize(**kwargs):
            error = mt5.last_error()
            logger.error(f"MT5 initialization failed: {error}")
            return False

        account_info = mt5.account_info()
        if account_info is None:
            logger.error("Failed to get account info")
            return False

        logger.info(f"Connected to MT5: {account_info.login} on {account_info.server}")
        self._connected = True
        return True

    def disconnect(self):
        """Shutdown MT5 connection."""
        if self._connected:
            mt5.shutdown()
            self._connected = False

    @contextmanager
    def connection(self):
        """Context manager for MT5 connection."""
        try:
            if not self.connect():
                raise RuntimeError("Failed to connect to MT5")
            yield self
        finally:
            self.disconnect()

    def get_symbol_info(self, symbol: str) -> Optional[dict]:
        """Get current symbol information (spread, bid, ask, etc.)."""
        info = mt5.symbol_info(symbol)
        if info is None:
            return None
        return {
            "symbol": symbol,
            "bid": info.bid,
            "ask": info.ask,
            "spread": info.spread,
            "spread_pips": info.spread / self._get_pip_value(symbol),
            "digits": info.digits,
            "point": info.point,
            "trade_mode": info.trade_mode,
        }

    def _get_pip_value(self, symbol: str) -> float:
        """Calculate pip value for a symbol."""
        info = mt5.symbol_info(symbol)
        if info is None:
            return 0.0001
        # JPY pairs have 2 decimal places for pips
        if "JPY" in symbol:
            return 0.01
        return 0.0001

    def get_rates(
        self,
        symbol: str,
        timeframe: str,
        count: int = 500,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
    ) -> Optional[pd.DataFrame]:
        """Fetch historical rates for a symbol."""
        tf = TIMEFRAME_MAP.get(timeframe)
        if tf is None:
            logger.error(f"Unknown timeframe: {timeframe}")
            return None

        if from_date and to_date:
            rates = mt5.copy_rates_range(symbol, tf, from_date, to_date)
        else:
            rates = mt5.copy_rates_from_pos(symbol, tf, 0, count)

        if rates is None or len(rates) == 0:
            logger.warning(f"No rates returned for {symbol} {timeframe}")
            return None

        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        df.set_index("time", inplace=True)
        df.rename(
            columns={
                "open": "open",
                "high": "high",
                "low": "low",
                "close": "close",
                "tick_volume": "volume",
                "spread": "spread",
                "real_volume": "real_volume",
            },
            inplace=True,
        )
        return df[["open", "high", "low", "close", "volume"]]

    def get_tick_data(self, symbol: str, count: int = 1000) -> Optional[pd.DataFrame]:
        """Fetch recent tick data."""
        ticks = mt5.copy_ticks_from(symbol, datetime.now(), count, mt5.COPY_TICKS_ALL)
        if ticks is None or len(ticks) == 0:
            return None
        df = pd.DataFrame(ticks)
        df["time"] = pd.to_datetime(df["time"], unit="s")
        df.set_index("time", inplace=True)
        return df

    def get_account_info(self) -> Optional[dict]:
        """Get current account information."""
        info = mt5.account_info()
        if info is None:
            return None
        return {
            "login": info.login,
            "balance": info.balance,
            "equity": info.equity,
            "margin": info.margin,
            "free_margin": info.margin_free,
            "margin_level": info.margin_level,
            "profit": info.profit,
            "currency": info.currency,
            "leverage": info.leverage,
        }

    def get_positions(self, symbol: Optional[str] = None) -> list[dict]:
        """Get open positions."""
        positions = mt5.positions_get(symbol=symbol) if symbol else mt5.positions_get()
        if positions is None:
            return []
        return [
            {
                "ticket": p.ticket,
                "symbol": p.symbol,
                "type": "buy" if p.type == mt5.ORDER_TYPE_BUY else "sell",
                "volume": p.volume,
                "price_open": p.price_open,
                "sl": p.sl,
                "tp": p.tp,
                "price_current": p.price_current,
                "profit": p.profit,
                "swap": p.swap,
                "comment": p.comment,
                "magic": p.magic,
                "time": datetime.fromtimestamp(p.time),
            }
            for p in positions
        ]

    def get_orders(self, symbol: Optional[str] = None) -> list[dict]:
        """Get pending orders."""
        orders = mt5.orders_get(symbol=symbol) if symbol else mt5.orders_get()
        if orders is None:
            return []
        return [
            {
                "ticket": o.ticket,
                "symbol": o.symbol,
                "type": o.type,
                "volume": o.volume_initial,
                "price_open": o.price_open,
                "sl": o.sl,
                "tp": o.tp,
                "comment": o.comment,
                "magic": o.magic,
                "time_setup": datetime.fromtimestamp(o.time_setup),
            }
            for o in orders
        ]

    def calculate_position_size(
        self, symbol: str, entry_price: float, sl_price: float, risk_amount: float
    ) -> float:
        """Calculate position size based on risk amount and stop loss distance."""
        info = mt5.symbol_info(symbol)
        if info is None:
            return 0.0

        sl_distance = abs(entry_price - sl_price)
        if sl_distance == 0:
            return 0.0

        # Value per pip for 1 lot
        tick_value = info.trade_tick_value
        tick_size = info.trade_tick_size
        pip_value_per_lot = tick_value / tick_size * self._get_pip_value(symbol)

        # Position size = risk_amount / (sl_distance_in_pips * pip_value_per_lot)
        sl_pips = sl_distance / self._get_pip_value(symbol)
        volume = risk_amount / (sl_pips * pip_value_per_lot)

        # Round to allowed step
        volume_step = info.volume_step
        volume = round(volume / volume_step) * volume_step

        # Clamp to min/max
        volume = max(info.volume_min, min(volume, info.volume_max))
        return round(volume, 2)

    def place_order(
        self,
        symbol: str,
        order_type: int,
        volume: float,
        price: float,
        sl: float,
        tp: float,
        comment: str = "",
        magic: int = 123456,
    ) -> Optional[dict]:
        """Place a market or pending order."""
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "type": order_type,
            "volume": volume,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": magic,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        result = mt5.order_send(request)
        if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Order failed: {result}")
            return None

        return {
            "ticket": result.order,
            "deal": result.deal,
            "volume": result.volume,
            "price": result.price,
            "comment": result.comment,
        }

    def close_position(self, ticket: int) -> bool:
        """Close an open position by ticket."""
        positions = mt5.positions_get(ticket=ticket)
        if not positions:
            return False

        pos = positions[0]
        order_type = mt5.ORDER_TYPE_SELL if pos.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
        price = mt5.symbol_info_tick(pos.symbol).bid if order_type == mt5.ORDER_TYPE_SELL else mt5.symbol_info_tick(pos.symbol).ask

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": pos.symbol,
            "type": order_type,
            "volume": pos.volume,
            "position": ticket,
            "price": price,
            "deviation": 20,
            "magic": pos.magic,
            "comment": "Close by bot",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        result = mt5.order_send(request)
        return result is not None and result.retcode == mt5.TRADE_RETCODE_DONE


# Singleton instance
_client: MT5Client | None = None


def get_mt5_client() -> MT5Client:
    global _client
    if _client is None:
        _client = MT5Client()
    return _client