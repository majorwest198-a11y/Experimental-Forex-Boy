"""Technical indicators for signal generation."""
import pandas as pd
import numpy as np
from typing import Optional
from config import get_settings

try:
    import talib
    HAS_TALIB = True
except ImportError:
    HAS_TALIB = False


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Relative Strength Index."""
    if HAS_TALIB:
        return pd.Series(talib.RSI(close.values, timeperiod=period), index=close.index)
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def macd(
    close: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """MACD: returns (macd_line, signal_line, histogram)."""
    if HAS_TALIB:
        macd_line, signal_line, hist = talib.MACD(close.values, fastperiod=fast, slowperiod=slow, signalperiod=signal)
        return (
            pd.Series(macd_line, index=close.index),
            pd.Series(signal_line, index=close.index),
            pd.Series(hist, index=close.index),
        )
    ema_fast = close.ewm(span=fast, adjust=False).mean()
    ema_slow = close.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def moving_average(close: pd.Series, period: int, ma_type: str = "EMA") -> pd.Series:
    """Moving Average (EMA or SMA)."""
    if ma_type.upper() == "EMA":
        if HAS_TALIB:
            return pd.Series(talib.EMA(close.values, timeperiod=period), index=close.index)
        return close.ewm(span=period, adjust=False).mean()
    else:
        if HAS_TALIB:
            return pd.Series(talib.SMA(close.values, timeperiod=period), index=close.index)
        return close.rolling(window=period).mean()


def atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    """Average True Range."""
    if HAS_TALIB:
        return pd.Series(talib.ATR(high.values, low.values, close.values, timeperiod=period), index=close.index)
    tr1 = high - low
    tr2 = abs(high - close.shift())
    tr3 = abs(low - close.shift())
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.rolling(window=period).mean()


def bollinger_bands(
    close: pd.Series, period: int = 20, std_dev: float = 2.0
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Bollinger Bands: returns (upper, middle, lower)."""
    if HAS_TALIB:
        upper, middle, lower = talib.BBANDS(close.values, timeperiod=period, nbdevup=std_dev, nbdevdn=std_dev)
        return (
            pd.Series(upper, index=close.index),
            pd.Series(middle, index=close.index),
            pd.Series(lower, index=close.index),
        )
    middle = close.rolling(window=period).mean()
    std = close.rolling(window=period).std()
    upper = middle + (std * std_dev)
    lower = middle - (std * std_dev)
    return upper, middle, lower


def stoch_rsi(
    close: pd.Series, period: int = 14, smooth_k: int = 3, smooth_d: int = 3
) -> tuple[pd.Series, pd.Series]:
    """Stochastic RSI."""
    if HAS_TALIB:
        fastk, fastd = talib.STOCHRSI(close.values, timeperiod=period, fastk_period=smooth_k, fastd_period=smooth_d)
        return pd.Series(fastk, index=close.index), pd.Series(fastd, index=close.index)
    rsi_vals = rsi(close, period)
    min_rsi = rsi_vals.rolling(window=period).min()
    max_rsi = rsi_vals.rolling(window=period).max()
    stoch = (rsi_vals - min_rsi) / (max_rsi - min_rsi) * 100
    k = stoch.rolling(window=smooth_k).mean()
    d = k.rolling(window=smooth_d).mean()
    return k, d


def adx(
    high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14
) -> pd.Series:
    """Average Directional Index."""
    if HAS_TALIB:
        return pd.Series(talib.ADX(high.values, low.values, close.values, timeperiod=period), index=close.index)
    # Simplified ADX calculation
    plus_dm = high.diff()
    minus_dm = low.diff().abs()
    plus_dm[plus_dm < 0] = 0
    minus_dm[minus_dm < 0] = 0
    tr = atr(high, low, close, period)
    plus_di = 100 * (plus_dm.rolling(window=period).mean() / tr)
    minus_di = 100 * (minus_dm.rolling(window=period).mean() / tr)
    dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
    return dx.rolling(window=period).mean()


def support_resistance(
    high: pd.Series, low: pd.Series, close: pd.Series, window: int = 20
) -> tuple[pd.Series, pd.Series]:
    """Dynamic support and resistance levels using rolling max/min."""
    resistance = high.rolling(window=window).max()
    support = low.rolling(window=window).min()
    return resistance, support


def pivot_points(
    high: pd.Series, low: pd.Series, close: pd.Series
) -> dict[str, pd.Series]:
    """Classic Pivot Points."""
    pp = (high + low + close) / 3
    r1 = 2 * pp - low
    s1 = 2 * pp - high
    r2 = pp + (high - low)
    s2 = pp - (high - low)
    r3 = high + 2 * (pp - low)
    s3 = low - 2 * (high - pp)
    return {
        "pivot": pp,
        "r1": r1, "s1": s1,
        "r2": r2, "s2": s2,
        "r3": r3, "s3": s3,
    }


def calculate_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate all indicators and add to dataframe."""
    settings = get_settings()
    ind = settings.indicators

    df = df.copy()

    # RSI
    df["rsi"] = rsi(df["close"], ind.rsi_period)

    # MACD
    df["macd"], df["macd_signal"], df["macd_hist"] = macd(
        df["close"], ind.macd_fast, ind.macd_slow, ind.macd_signal
    )

    # Moving Averages
    df["ma_fast"] = moving_average(df["close"], ind.ma_fast_period, ind.ma_fast_type)
    df["ma_slow"] = moving_average(df["close"], ind.ma_slow_period, ind.ma_slow_type)
    df["ma_trend"] = moving_average(df["close"], ind.ma_trend_period, ind.ma_trend_type)

    # ATR
    df["atr"] = atr(df["high"], df["low"], df["close"], ind.atr_period)

    # Bollinger Bands
    df["bb_upper"], df["bb_middle"], df["bb_lower"] = bollinger_bands(df["close"])

    # Stochastic RSI
    df["stoch_rsi_k"], df["stoch_rsi_d"] = stoch_rsi(df["close"])

    # ADX
    df["adx"] = adx(df["high"], df["low"], df["close"])

    # Support/Resistance
    df["resistance"], df["support"] = support_resistance(df["high"], df["low"], df["close"])

    # Pivot Points (using previous period)
    prev_high = df["high"].shift(1)
    prev_low = df["low"].shift(1)
    prev_close = df["close"].shift(1)
    pivots = pivot_points(prev_high, prev_low, prev_close)
    for k, v in pivots.items():
        df[f"pivot_{k}"] = v

    return df


def get_signal_conditions(df: pd.DataFrame) -> dict[str, bool | float]:
    """Evaluate all signal conditions for the latest candle."""
    if len(df) < 2:
        return {}

    last = df.iloc[-1]
    prev = df.iloc[-2]

    conditions = {}

    # Trend direction
    conditions["trend_up"] = last["ma_fast"] > last["ma_slow"] > last["ma_trend"]
    conditions["trend_down"] = last["ma_fast"] < last["ma_slow"] < last["ma_trend"]
    conditions["trend_neutral"] = not conditions["trend_up"] and not conditions["trend_down"]

    # RSI conditions
    settings = get_settings()
    conditions["rsi_oversold"] = last["rsi"] < settings.indicators.rsi_oversold
    conditions["rsi_overbought"] = last["rsi"] > settings.indicators.rsi_overbought
    conditions["rsi_bullish_div"] = (
        prev["close"] < prev["close"] and last["rsi"] > prev["rsi"]
    )  # Price lower low, RSI higher low
    conditions["rsi_bearish_div"] = (
        prev["close"] > prev["close"] and last["rsi"] < prev["rsi"]
    )

    # MACD conditions
    conditions["macd_bullish_cross"] = (
        prev["macd"] <= prev["macd_signal"] and last["macd"] > last["macd_signal"]
    )
    conditions["macd_bearish_cross"] = (
        prev["macd"] >= prev["macd_signal"] and last["macd"] < last["macd_signal"]
    )
    conditions["macd_hist_increasing"] = last["macd_hist"] > prev["macd_hist"]
    conditions["macd_above_zero"] = last["macd"] > 0

    # MA crossover
    conditions["ma_bullish_cross"] = (
        prev["ma_fast"] <= prev["ma_slow"] and last["ma_fast"] > last["ma_slow"]
    )
    conditions["ma_bearish_cross"] = (
        prev["ma_fast"] >= prev["ma_slow"] and last["ma_fast"] < last["ma_slow"]
    )

    # Price action
    conditions["price_above_ma_fast"] = last["close"] > last["ma_fast"]
    conditions["price_below_ma_fast"] = last["close"] < last["ma_fast"]
    conditions["price_near_support"] = abs(last["close"] - last["support"]) / last["close"] < 0.002
    conditions["price_near_resistance"] = abs(last["close"] - last["resistance"]) / last["close"] < 0.002

    # Bollinger Bands
    conditions["bb_squeeze"] = (last["bb_upper"] - last["bb_lower"]) / last["bb_middle"] < 0.02
    conditions["bb_breakout_up"] = last["close"] > last["bb_upper"]
    conditions["bb_breakout_down"] = last["close"] < last["bb_lower"]

    # ADX trend strength
    conditions["strong_trend"] = last["adx"] > 25

    return conditions