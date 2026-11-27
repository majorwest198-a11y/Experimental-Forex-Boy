"""Tests for backtesting engine."""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

from backend.backtest import BacktestEngine, BacktestTrade, BacktestResult, SignalType


@pytest.fixture
def mock_mt5_client():
    """Mock MT5 client."""
    with patch('backend.backtest.get_mt5_client') as mock:
        client = Mock()
        # Create sample historical data
        dates = pd.date_range('2024-01-01', periods=500, freq='H')
        close = 1.0800 + np.cumsum(np.random.randn(500) * 0.0005)
        high = close + np.abs(np.random.randn(500) * 0.0003)
        low = close - np.abs(np.random.randn(500) * 0.0003)
        open_ = close + np.random.randn(500) * 0.0002
        volume = np.random.randint(100, 1000, 500)

        df = pd.DataFrame({
            'open': open_,
            'high': high,
            'low': low,
            'close': close,
            'volume': volume,
        }, index=dates)

        client.get_rates.return_value = df
        mock.return_value = client
        yield client


@pytest.fixture
def mock_signal_generator():
    """Mock signal generator."""
    with patch('backend.backtest.SignalGenerator') as mock:
        generator = Mock()
        # Return a buy signal every 50 bars for testing
        call_count = [0]

        def mock_analyze(symbol, timeframe, df, balance):
            call_count[0] += 1
            if call_count[0] % 50 == 0:
                from backend.signals import TradingSignal, SignalType, SignalStrength
                return TradingSignal(
                    symbol=symbol,
                    timeframe=timeframe,
                    signal_type=SignalType.BUY,
                    strength=SignalStrength.STRONG,
                    entry_price=df['close'].iloc[-1],
                    stop_loss=df['close'].iloc[-1] - 0.0030,
                    take_profit=df['close'].iloc[-1] + 0.0060,
                    risk_reward=2.0,
                    confluence_score=4,
                    conditions_met=['trend_up', 'macd_bullish_cross'],
                    atr_value=0.0015,
                    account_risk_pct=0.02,
                    position_size=0.10,
                )
            return None

        generator.analyze.side_effect = mock_analyze
        mock.return_value = generator
        yield generator


@pytest.fixture
def mock_settings():
    """Mock settings."""
    with patch('backend.backtest.get_settings') as mock:
        settings = Mock()
        settings.backtest.initial_balance = 10000
        settings.backtest.commission_per_lot = 7.0
        settings.backtest.slippage_pips = 0.5
        settings.risk.max_open_trades = 5
        settings.risk.account_risk_per_trade = 0.02
        settings.risk.risk_reward_ratio = 2.0
        settings.signals.min_confluence_score = 3
        mock.return_value = settings
        yield settings


def test_backtest_engine_initialization(mock_settings, mock_mt5_client, mock_signal_generator):
    """Test backtest engine initializes correctly."""
    engine = BacktestEngine()
    assert engine.settings == mock_settings.return_value
    assert engine.client == mock_mt5_client.return_value
    assert engine.generator == mock_signal_generator.return_value


def test_backtest_run_returns_result(mock_settings, mock_mt5_client, mock_signal_generator):
    """Test backtest run returns valid result."""
    engine = BacktestEngine()

    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 12, 31)

    result = engine.run(
        symbol='EURUSD',
        timeframe='H1',
        start_date=start_date,
        end_date=end_date,
    )

    assert isinstance(result, BacktestResult)
    assert result.initial_balance == 10000
    assert result.total_trades >= 0
    assert isinstance(result.win_rate, float)
    assert isinstance(result.profit_factor, float)
    assert isinstance(result.sharpe_ratio, float)
    assert isinstance(result.max_drawdown, float)
    assert isinstance(result.equity_curve, list)


def test_backtest_trade_creation(mock_settings, mock_mt5_client, mock_signal_generator):
    """Test trade creation from signal."""
    engine = BacktestEngine()

    from backend.signals import TradingSignal, SignalType, SignalStrength

    signal = TradingSignal(
        symbol='EURUSD',
        timeframe='H1',
        signal_type=SignalType.BUY,
        strength=SignalStrength.STRONG,
        entry_price=1.0850,
        stop_loss=1.0820,
        take_profit=1.0910,
        risk_reward=2.0,
        confluence_score=4,
        conditions_met=['trend_up'],
        atr_value=0.0015,
        account_risk_pct=0.02,
        position_size=0.10,
    )

    trade = engine._open_trade(signal, datetime.now(), 0.5, 7.0)

    assert isinstance(trade, BacktestTrade)
    assert trade.symbol == 'EURUSD'
    assert trade.signal_type == SignalType.BUY
    assert trade.volume == 0.10
    assert trade.status == 'open'
    assert trade.commission > 0


def test_backtest_trade_close(mock_settings, mock_mt5_client, mock_signal_generator):
    """Test trade closing and P&L calculation."""
    engine = BacktestEngine()

    from backend.signals import TradingSignal, SignalType, SignalStrength

    signal = TradingSignal(
        symbol='EURUSD',
        timeframe='H1',
        signal_type=SignalType.BUY,
        strength=SignalStrength.STRONG,
        entry_price=1.0850,
        stop_loss=1.0820,
        take_profit=1.0910,
        risk_reward=2.0,
        confluence_score=4,
        conditions_met=['trend_up'],
        atr_value=0.0015,
        account_risk_pct=0.02,
        position_size=0.10,
    )

    trade = engine._open_trade(signal, datetime.now(), 0.5, 7.0)

    # Close at take profit
    engine._close_trade(trade, 1.0910, datetime.now(), 7.0, 'tp_hit')

    assert trade.status == 'tp_hit'
    assert trade.exit_price == 1.0910
    assert trade.pnl > 0  # Should be profitable

    # Test stop loss hit
    signal2 = TradingSignal(
        symbol='EURUSD',
        timeframe='H1',
        signal_type=SignalType.BUY,
        strength=SignalStrength.STRONG,
        entry_price=1.0850,
        stop_loss=1.0820,
        take_profit=1.0910,
        risk_reward=2.0,
        confluence_score=4,
        conditions_met=['trend_up'],
        atr_value=0.0015,
        account_risk_pct=0.02,
        position_size=0.10,
    )

    trade2 = engine._open_trade(signal2, datetime.now(), 0.5, 7.0)
    engine._close_trade(trade2, 1.0820, datetime.now(), 7.0, 'stopped_out')

    assert trade2.status == 'stopped_out'
    assert trade2.pnl < 0  # Should be loss


def test_calculate_results(mock_settings, mock_mt5_client, mock_signal_generator):
    """Test final results calculation."""
    engine = BacktestEngine()

    # Create mock trades
    trades = [
        BacktestTrade(
            symbol='EURUSD',
            entry_time=datetime.now(),
            exit_time=datetime.now(),
            entry_price=1.0850,
            exit_price=1.0910,
            signal_type=SignalType.BUY,
            volume=0.10,
            stop_loss=1.0820,
            take_profit=1.0910,
            pnl=60.0,
            commission=7.0,
            status='tp_hit',
        ),
        BacktestTrade(
            symbol='EURUSD',
            entry_time=datetime.now(),
            exit_time=datetime.now(),
            entry_price=1.0850,
            exit_price=1.0820,
            signal_type=SignalType.BUY,
            volume=0.10,
            stop_loss=1.0820,
            take_profit=1.0910,
            pnl=-30.0,
            commission=7.0,
            status='stopped_out',
        ),
        BacktestTrade(
            symbol='EURUSD',
            entry_time=datetime.now(),
            exit_time=datetime.now(),
            entry_price=1.0850,
            exit_price=1.0900,
            signal_type=SignalType.SELL,
            volume=0.10,
            stop_loss=1.0880,
            take_profit=1.0800,
            pnl=50.0,
            commission=7.0,
            status='tp_hit',
        ),
    ]

    equity_curve = [
        {'time': '2024-01-01', 'balance': 10000, 'equity': 10000},
        {'time': '2024-12-31', 'balance': 10080, 'equity': 10080},
    ]

    result = engine._calculate_results(10000, trades, equity_curve, 50.0, 10050.0)

    assert result.total_trades == 3
    assert result.winning_trades == 2
    assert result.losing_trades == 1
    assert result.win_rate == pytest.approx(2/3)
    assert result.total_pnl == 80.0
    assert result.profit_factor > 1
    assert len(result.trades) == 3


def test_backtest_result_to_dict(mock_settings, mock_mt5_client, mock_signal_generator):
    """Test BacktestResult serialization."""
    result = BacktestResult(
        initial_balance=10000,
        final_balance=10500,
        total_trades=10,
        winning_trades=6,
        losing_trades=4,
        win_rate=0.6,
        total_pnl=500,
        max_drawdown=200,
        max_drawdown_pct=0.02,
        profit_factor=1.5,
        sharpe_ratio=1.2,
        avg_win=100,
        avg_loss=-50,
        avg_risk_reward=2.0,
        trades=[],
        equity_curve=[],
    )

    d = result.to_dict()
    assert d['initial_balance'] == 10000
    assert d['final_balance'] == 10500
    assert d['total_trades'] == 10
    assert d['win_rate'] == 60.0  # Should be percentage
    assert d['max_drawdown_pct'] == 2.0  # Should be percentage