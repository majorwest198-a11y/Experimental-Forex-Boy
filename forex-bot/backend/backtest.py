"""Backtesting engine for strategy validation."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import pandas as pd
import numpy as np
import logging

from config import get_settings
from mt5_client import get_mt5_client
from signals import SignalGenerator, SignalType, TradingSignal

logger = logging.getLogger(__name__)


@dataclass
class BacktestTrade:
    """Represents a single trade in backtest."""
    symbol: str
    entry_time: datetime
    exit_time: Optional[datetime]
    entry_price: float
    exit_price: Optional[float]
    signal_type: SignalType
    volume: float
    stop_loss: float
    take_profit: float
    pnl: float = 0.0
    commission: float = 0.0
    status: str = "open"  # open, closed, stopped_out, tp_hit

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "entry_time": self.entry_time.isoformat(),
            "exit_time": self.exit_time.isoformat() if self.exit_time else None,
            "entry_price": round(self.entry_price, 5),
            "exit_price": round(self.exit_price, 5) if self.exit_price else None,
            "type": self.signal_type.value,
            "volume": self.volume,
            "sl": round(self.stop_loss, 5),
            "tp": round(self.take_profit, 5),
            "pnl": round(self.pnl, 2),
            "commission": round(self.commission, 2),
            "status": self.status,
        }


@dataclass
class BacktestResult:
    """Complete backtest results."""
    initial_balance: float
    final_balance: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    total_pnl: float
    max_drawdown: float
    max_drawdown_pct: float
    profit_factor: float
    sharpe_ratio: float
    avg_win: float
    avg_loss: float
    avg_risk_reward: float
    trades: list[BacktestTrade] = field(default_factory=list)
    equity_curve: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "initial_balance": self.initial_balance,
            "final_balance": round(self.final_balance, 2),
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "win_rate": round(self.win_rate * 100, 2),
            "total_pnl": round(self.total_pnl, 2),
            "max_drawdown": round(self.max_drawdown, 2),
            "max_drawdown_pct": round(self.max_drawdown_pct * 100, 2),
            "profit_factor": round(self.profit_factor, 2),
            "sharpe_ratio": round(self.sharpe_ratio, 2),
            "avg_win": round(self.avg_win, 2),
            "avg_loss": round(self.avg_loss, 2),
            "avg_risk_reward": round(self.avg_risk_reward, 2),
            "trades": [t.to_dict() for t in self.trades],
            "equity_curve": self.equity_curve,
        }


class BacktestEngine:
    """Runs backtests on historical data."""

    def __init__(self):
        self.settings = get_settings()
        self.client = get_mt5_client()
        self.generator = SignalGenerator()

    def run(
        self,
        symbol: str,
        timeframe: str,
        start_date: datetime,
        end_date: datetime,
        initial_balance: Optional[float] = None,
    ) -> BacktestResult:
        """Run backtest for a symbol/timeframe."""
        balance = initial_balance or self.settings.backtest.initial_balance
        commission_per_lot = self.settings.backtest.commission_per_lot
        slippage_pips = self.settings.backtest.slippage_pips

        # Fetch historical data
        logger.info(f"Fetching data for {symbol} {timeframe} from {start_date} to {end_date}")
        df = self.client.get_rates(symbol, timeframe, from_date=start_date, to_date=end_date)

        if df is None or len(df) < 100:
            raise ValueError(f"Insufficient data for {symbol} {timeframe}")

        # Calculate indicators for all data
        df = df.copy()
        from indicators import calculate_all_indicators
        df = calculate_all_indicators(df)

        # Run simulation
        trades = []
        equity_curve = []
        open_trades: list[BacktestTrade] = []
        peak_balance = balance
        max_drawdown = 0.0

        for i in range(50, len(df)):  # Start after indicators warm up
            current_time = df.index[i]
            current_bar = df.iloc[i]

            # Update equity curve
            equity = balance + sum(t.pnl for t in open_trades)
            equity_curve.append({
                "time": current_time.isoformat(),
                "balance": round(balance, 2),
                "equity": round(equity, 2),
            })

            # Update drawdown
            if equity > peak_balance:
                peak_balance = equity
            drawdown = peak_balance - equity
            if drawdown > max_drawdown:
                max_drawdown = drawdown

            # Check open trades for exit
            open_trades = self._update_open_trades(
                open_trades, current_bar, current_time, balance, commission_per_lot
            )

            # Check for new signals (only if not max trades)
            if len([t for t in open_trades if t.status == "open"]) < self.settings.risk.max_open_trades:
                signal = self._generate_signal_at_bar(symbol, timeframe, df.iloc[:i+1], balance)
                if signal:
                    trade = self._open_trade(signal, current_time, slippage_pips, commission_per_lot)
                    open_trades.append(trade)

        # Close all remaining trades at end
        last_bar = df.iloc[-1]
        last_time = df.index[-1]
        for trade in open_trades:
            if trade.status == "open":
                self._close_trade(trade, last_bar["close"], last_time, commission_per_lot, "closed_at_end")

        # Calculate final metrics
        closed_trades = [t for t in trades if t.status != "open"]
        return self._calculate_results(balance, closed_trades, equity_curve, max_drawdown, peak_balance)

    def _generate_signal_at_bar(
        self, symbol: str, timeframe: str, df: pd.DataFrame, balance: float
    ) -> Optional[TradingSignal]:
        """Generate signal using historical data up to current bar."""
        # Temporarily override the generator's cooldown check
        original_cooldown = self.generator._last_signal_time.copy()

        # We need to check if we already have a signal for this bar
        # Simplified: just generate signal
        return self.generator.analyze(symbol, timeframe, df, balance)

    def _open_trade(
        self, signal: TradingSignal, entry_time: datetime, slippage_pips: float, commission_per_lot: float
    ) -> BacktestTrade:
        """Open a new trade from signal."""
        # Apply slippage to entry
        pip_value = 0.01 if "JPY" in signal.symbol else 0.0001
        slippage = slippage_pips * pip_value

        if signal.signal_type == SignalType.BUY:
            entry_price = signal.entry_price + slippage
        else:
            entry_price = signal.entry_price - slippage

        commission = signal.position_size * commission_per_lot

        return BacktestTrade(
            symbol=signal.symbol,
            entry_time=entry_time,
            exit_time=None,
            entry_price=entry_price,
            exit_price=None,
            signal_type=signal.signal_type,
            volume=signal.position_size,
            stop_loss=signal.stop_loss,
            take_profit=signal.take_profit,
            commission=commission,
            status="open",
        )

    def _update_open_trades(
        self,
        open_trades: list[BacktestTrade],
        current_bar: pd.Series,
        current_time: datetime,
        balance: float,
        commission_per_lot: float,
    ) -> list[BacktestTrade]:
        """Check and update open trades."""
        still_open = []

        for trade in open_trades:
            if trade.status != "open":
                still_open.append(trade)
                continue

            high = current_bar["high"]
            low = current_bar["low"]

            if trade.signal_type == SignalType.BUY:
                # Check SL hit
                if low <= trade.stop_loss:
                    self._close_trade(trade, trade.stop_loss, current_time, commission_per_lot, "stopped_out")
                # Check TP hit
                elif high >= trade.take_profit:
                    self._close_trade(trade, trade.take_profit, current_time, commission_per_lot, "tp_hit")
                else:
                    still_open.append(trade)
            else:  # SELL
                # Check SL hit
                if high >= trade.stop_loss:
                    self._close_trade(trade, trade.stop_loss, current_time, commission_per_lot, "stopped_out")
                # Check TP hit
                elif low <= trade.take_profit:
                    self._close_trade(trade, trade.take_profit, current_time, commission_per_lot, "tp_hit")
                else:
                    still_open.append(trade)

        return still_open

    def _close_trade(
        self,
        trade: BacktestTrade,
        exit_price: float,
        exit_time: datetime,
        commission_per_lot: float,
        status: str,
    ):
        """Close a trade and calculate P&L."""
        trade.exit_time = exit_time
        trade.exit_price = exit_price
        trade.status = status

        # Calculate P&L
        pip_value = 0.01 if "JPY" in trade.symbol else 0.0001
        pips = (exit_price - trade.entry_price) / pip_value

        if trade.signal_type == SignalType.SELL:
            pips = -pips

        trade.pnl = pips * pip_value * trade.volume * 100000 - trade.commission - (trade.volume * commission_per_lot)

    def _calculate_results(
        self,
        final_balance: float,
        trades: list[BacktestTrade],
        equity_curve: list[dict],
        max_drawdown: float,
        peak_balance: float,
    ) -> BacktestResult:
        """Calculate final backtest statistics."""
        if not trades:
            return BacktestResult(
                initial_balance=self.settings.backtest.initial_balance,
                final_balance=final_balance,
                total_trades=0,
                winning_trades=0,
                losing_trades=0,
                win_rate=0.0,
                total_pnl=0.0,
                max_drawdown=max_drawdown,
                max_drawdown_pct=max_drawdown / peak_balance if peak_balance > 0 else 0,
                profit_factor=0.0,
                sharpe_ratio=0.0,
                avg_win=0.0,
                avg_loss=0.0,
                avg_risk_reward=0.0,
                equity_curve=equity_curve,
            )

        winning = [t for t in trades if t.pnl > 0]
        losing = [t for t in trades if t.pnl <= 0]

        total_pnl = sum(t.pnl for t in trades)
        gross_profit = sum(t.pnl for t in winning)
        gross_loss = abs(sum(t.pnl for t in losing))

        win_rate = len(winning) / len(trades) if trades else 0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0

        avg_win = np.mean([t.pnl for t in winning]) if winning else 0
        avg_loss = np.mean([t.pnl for t in losing]) if losing else 0

        # Sharpe ratio (simplified, assuming daily returns)
        returns = [t.pnl for t in trades]
        sharpe = np.mean(returns) / np.std(returns) * np.sqrt(252) if np.std(returns) > 0 else 0

        # Average risk:reward
        avg_rr = np.mean([abs(t.take_profit - t.entry_price) / abs(t.entry_price - t.stop_loss) for t in trades]) if trades else 0

        return BacktestResult(
            initial_balance=self.settings.backtest.initial_balance,
            final_balance=final_balance + total_pnl,
            total_trades=len(trades),
            winning_trades=len(winning),
            losing_trades=len(losing),
            win_rate=win_rate,
            total_pnl=total_pnl,
            max_drawdown=max_drawdown,
            max_drawdown_pct=max_drawdown / peak_balance if peak_balance > 0 else 0,
            profit_factor=profit_factor,
            sharpe_ratio=sharpe,
            avg_win=avg_win,
            avg_loss=avg_loss,
            avg_risk_reward=avg_rr,
            trades=trades,
            equity_curve=equity_curve,
        )

    def run_multi_symbol(
        self,
        symbols: list[str],
        timeframe: str,
        start_date: datetime,
        end_date: datetime,
    ) -> dict[str, BacktestResult]:
        """Run backtest for multiple symbols."""
        results = {}
        for symbol in symbols:
            try:
                logger.info(f"Backtesting {symbol}...")
                results[symbol] = self.run(symbol, timeframe, start_date, end_date)
            except Exception as e:
                logger.error(f"Backtest failed for {symbol}: {e}")
                results[symbol] = None
        return results


def run_backtest_cli():
    """CLI entry point for backtesting."""
    import argparse
    from datetime import datetime

    parser = argparse.ArgumentParser(description="Run forex bot backtest")
    parser.add_argument("--symbol", default="EURUSD", help="Symbol to test")
    parser.add_argument("--timeframe", default="H1", help="Timeframe")
    parser.add_argument("--start", default="2024-01-01", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", default="2024-12-31", help="End date (YYYY-MM-DD)")
    parser.add_argument("--balance", type=float, default=10000, help="Initial balance")
    args = parser.parse_args()

    engine = BacktestEngine()
    result = engine.run(
        symbol=args.symbol,
        timeframe=args.timeframe,
        start_date=datetime.fromisoformat(args.start),
        end_date=datetime.fromisoformat(args.end),
        initial_balance=args.balance,
    )

    print("\n=== BACKTEST RESULTS ===")
    print(f"Symbol: {args.symbol} {args.timeframe}")
    print(f"Period: {args.start} to {args.end}")
    print(f"Initial Balance: ${args.balance:,.2f}")
    print(f"Final Balance: ${result.final_balance:,.2f}")
    print(f"Total P&L: ${result.total_pnl:,.2f}")
    print(f"Total Trades: {result.total_trades}")
    print(f"Win Rate: {result.win_rate*100:.1f}%")
    print(f"Profit Factor: {result.profit_factor:.2f}")
    print(f"Max Drawdown: ${result.max_drawdown:,.2f} ({result.max_drawdown_pct*100:.1f}%)")
    print(f"Sharpe Ratio: {result.sharpe_ratio:.2f}")
    print(f"Avg Win: ${result.avg_win:.2f}")
    print(f"Avg Loss: ${result.avg_loss:.2f}")
    print(f"Avg R:R: {result.avg_risk_reward:.2f}")


if __name__ == "__main__":
    run_backtest_cli()