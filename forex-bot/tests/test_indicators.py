"""Tests for technical indicators."""
import pytest
import pandas as pd
import numpy as np
from backend.indicators import (
    rsi, macd, moving_average, atr, bollinger_bands,
    stoch_rsi, adx, support_resistance, pivot_points, calculate_all_indicators
)


@pytest.fixture
def sample_data():
    """Create sample OHLCV data for testing."""
    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=100, freq='H')
    close = 1.0800 + np.cumsum(np.random.randn(100) * 0.0005)
    high = close + np.abs(np.random.randn(100) * 0.0003)
    low = close - np.abs(np.random.randn(100) * 0.0003)
    open_ = close + np.random.randn(100) * 0.0002
    volume = np.random.randint(100, 1000, 100)

    df = pd.DataFrame({
        'open': open_,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume,
    }, index=dates)
    return df


def test_rsi(sample_data):
    """Test RSI calculation."""
    result = rsi(sample_data['close'], period=14)
    assert len(result) == len(sample_data)
    assert result.dropna().between(0, 100).all()
    # RSI should be between 0 and 100
    assert result.min() >= 0
    assert result.max() <= 100


def test_macd(sample_data):
    """Test MACD calculation."""
    macd_line, signal_line, histogram = macd(sample_data['close'])
    assert len(macd_line) == len(sample_data)
    assert len(signal_line) == len(sample_data)
    assert len(histogram) == len(sample_data)
    # Histogram should be macd - signal
    diff = (macd_line - signal_line - histogram).dropna()
    assert diff.abs().max() < 1e-10


def test_moving_average(sample_data):
    """Test moving averages."""
    ema = moving_average(sample_data['close'], 20, 'EMA')
    sma = moving_average(sample_data['close'], 20, 'SMA')
    assert len(ema) == len(sample_data)
    assert len(sma) == len(sample_data)
    # EMA should react faster than SMA
    assert ema.iloc[-1] != sma.iloc[-1]


def test_atr(sample_data):
    """Test ATR calculation."""
    result = atr(sample_data['high'], sample_data['low'], sample_data['close'], period=14)
    assert len(result) == len(sample_data)
    assert (result.dropna() > 0).all()


def test_bollinger_bands(sample_data):
    """Test Bollinger Bands."""
    upper, middle, lower = bollinger_bands(sample_data['close'])
    assert len(upper) == len(sample_data)
    assert (upper.dropna() >= middle.dropna()).all()
    assert (middle.dropna() >= lower.dropna()).all()


def test_stoch_rsi(sample_data):
    """Test Stochastic RSI."""
    k, d = stoch_rsi(sample_data['close'])
    assert len(k) == len(sample_data)
    assert len(d) == len(sample_data)
    assert k.dropna().between(0, 100).all()
    assert d.dropna().between(0, 100).all()


def test_adx(sample_data):
    """Test ADX calculation."""
    result = adx(sample_data['high'], sample_data['low'], sample_data['close'])
    assert len(result) == len(sample_data)
    assert (result.dropna() >= 0).all()


def test_support_resistance(sample_data):
    """Test support/resistance levels."""
    resistance, support = support_resistance(sample_data['high'], sample_data['low'], sample_data['close'])
    assert len(resistance) == len(sample_data)
    assert len(support) == len(sample_data)
    assert (resistance.dropna() >= support.dropna()).all()


def test_pivot_points(sample_data):
    """Test pivot points calculation."""
    pivots = pivot_points(sample_data['high'], sample_data['low'], sample_data['close'])
    expected_keys = ['pivot', 'r1', 's1', 'r2', 's2', 'r3', 's3']
    assert all(k in pivots for k in expected_keys)
    for v in pivots.values():
        assert len(v) == len(sample_data)


def test_calculate_all_indicators(sample_data):
    """Test full indicator calculation pipeline."""
    result = calculate_all_indicators(sample_data)
    expected_columns = [
        'rsi', 'macd', 'macd_signal', 'macd_hist',
        'ma_fast', 'ma_slow', 'ma_trend',
        'atr', 'bb_upper', 'bb_middle', 'bb_lower',
        'stoch_rsi_k', 'stoch_rsi_d', 'adx',
        'resistance', 'support',
        'pivot_pivot', 'pivot_r1', 'pivot_s1', 'pivot_r2', 'pivot_s2', 'pivot_r3', 'pivot_s3',
    ]
    for col in expected_columns:
        assert col in result.columns, f"Missing column: {col}"
    assert len(result) == len(sample_data)