"""Tests for signal generation."""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from backend.signals import SignalGenerator, SignalType, SignalStrength, TradingSignal
from backend.indicators import calculate_all_indicators


@pytest.fixture
def sample_data_with_indicators():
    """Create sample data with all indicators calculated."""
    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=200, freq='H')
    # Create trending data
    trend = np.linspace(0, 0.02, 200)
    noise = np.cumsum(np.random.randn(200) * 0.0005)
    close = 1.0800 + trend + noise
    high = close + np.abs(np.random.randn(200) * 0.0003)
    low = close - np.abs(np.random.randn(200) * 0.0003)
    open_ = close + np.random.randn(200) * 0.0002
    volume = np.random.randint(100, 1000, 200)

    df = pd.DataFrame({
        'open': open_,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume,
    }, index=dates)

    # Calculate all indicators
    return calculate_all_indicators(df)


@pytest.fixture
def mock_settings():
    """Mock settings for testing."""
    with patch('backend.signals.get_settings') as mock:
        settings = Mock()
        settings.signals.min_confluence_score = 3
        settings.signals.cooldown_minutes = 60
        settings.signals.require_trend_alignment = False
        settings.risk.risk_reward_ratio = 2.0
        settings.risk.account_risk_per_trade = 0.02
        settings.indicators.atr_multiplier_sl = 1.5
        settings.indicators.atr_multiplier_tp = 3.0
        mock.return_value = settings
        yield settings


def test_signal_generator_initialization(mock_settings):
    """Test signal generator initializes correctly."""
    generator = SignalGenerator()
    assert generator.settings == mock_settings.return_value
    assert generator._last_signal_time == {}


def test_evaluate_buy_conditions_trending_up(mock_settings, sample_data_with_indicators):
    """Test buy condition evaluation in uptrend."""
    generator = SignalGenerator()
    last = sample_data_with_indicators.iloc[-1]

    # Manually set up bullish conditions
    conditions = {
        'trend_up': True,
        'trend_down': False,
        'trend_neutral': False,
        'macd_bullish_cross': True,
        'macd_bearish_cross': False,
        'ma_bullish_cross': True,
        'ma_bearish_cross': False,
        'rsi_oversold': False,
        'rsi_overbought': False,
        'rsi_bullish_div': False,
        'rsi_bearish_div': False,
        'price_near_support': True,
        'price_near_resistance': False,
        'macd_hist_increasing': True,
        'macd_above_zero': True,
        'bb_breakout_up': False,
        'bb_breakout_down': False,
        'bb_squeeze': False,
        'strong_trend': True,
    }

    score, met = generator._evaluate_buy_conditions(conditions, last)
    # Should get points for: trend_up(2), macd_bullish_cross(2), ma_bullish_cross(1),
    # price_near_support(1), macd_hist_increasing(1), strong_trend(1) = 8
    assert score >= 5
    assert 'trend_up' in met
    assert 'macd_bullish_cross' in met


def test_evaluate_sell_conditions_trending_down(mock_settings, sample_data_with_indicators):
    """Test sell condition evaluation in downtrend."""
    generator = SignalGenerator()
    last = sample_data_with_indicators.iloc[-1]

    conditions = {
        'trend_up': False,
        'trend_down': True,
        'trend_neutral': False,
        'macd_bullish_cross': False,
        'macd_bearish_cross': True,
        'ma_bullish_cross': False,
        'ma_bearish_cross': True,
        'rsi_oversold': False,
        'rsi_overbought': True,
        'rsi_bullish_div': False,
        'rsi_bearish_div': True,
        'price_near_support': False,
        'price_near_resistance': True,
        'macd_hist_increasing': False,
        'macd_above_zero': False,
        'bb_breakout_up': False,
        'bb_breakout_down': True,
        'bb_squeeze': True,
        'strong_trend': True,
    }

    score, met = generator._evaluate_sell_conditions(conditions, last)
    assert score >= 5
    assert 'trend_down' in met
    assert 'macd_bearish_cross' in met


def test_cooldown_prevents_duplicate_signals(mock_settings, sample_data_with_indicators):
    """Test that cooldown prevents signals for same symbol too quickly."""
    generator = SignalGenerator()
    symbol = 'EURUSD'

    # Set last signal time to now
    generator._last_signal_time[symbol] = datetime.now()

    assert generator._is_in_cooldown(symbol) is True

    # Set last signal time to 2 hours ago
    from datetime import timedelta
    generator._last_signal_time[symbol] = datetime.now() - timedelta(hours=2)

    assert generator._is_in_cooldown(symbol) is False


def test_determine_strength(mock_settings):
    """Test signal strength determination."""
    generator = SignalGenerator()

    assert generator._determine_strength(7) == SignalStrength.VERY_STRONG
    assert generator._determine_strength(5) == SignalStrength.STRONG
    assert generator._determine_strength(3) == SignalStrength.MODERATE
    assert generator._determine_strength(1) == SignalStrength.WEAK


def test_trading_signal_to_dict(mock_settings, sample_data_with_indicators):
    """Test TradingSignal serialization."""
    signal = TradingSignal(
        symbol='EURUSD',
        timeframe='H1',
        signal_type=SignalType.BUY,
        strength=SignalStrength.STRONG,
        entry_price=1.0850,
        stop_loss=1.0820,
        take_profit=1.0910,
        risk_reward=2.0,
        confluence_score=5,
        conditions_met=['trend_up', 'macd_bullish_cross'],
        atr_value=0.0015,
        account_risk_pct=0.02,
        position_size=0.15,
    )

    d = signal.to_dict()
    assert d['symbol'] == 'EURUSD'
    assert d['type'] == 'buy'
    assert d['strength'] == 'STRONG'
    assert d['entry'] == 1.0850
    assert d['sl'] == 1.0820
    assert d['tp'] == 1.0910
    assert d['risk_reward'] == 2.0
    assert d['confluence_score'] == 5
    assert len(d['conditions']) == 2