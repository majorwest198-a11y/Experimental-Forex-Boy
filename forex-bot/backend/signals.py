"""Signal generation engine."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
import pandas as pd
import logging

from config import get_settings
from indicators import calculate_all_indicators, get_signal_conditions

logger = logging.getLogger(__name__)


class SignalType(Enum):
    BUY = "buy"
    SELL = "sell"
    NONE = "none"


class SignalStrength(Enum):
    WEAK = 1
    MODERATE = 2
    STRONG = 3
    VERY_STRONG = 4


@dataclass
class TradingSignal:
    symbol: str
    timeframe: str
    signal_type: SignalType
    strength: SignalStrength
    entry_price: float
    stop_loss: float
    take_profit: float
    risk_reward: float
    confluence_score: int
    conditions_met: list[str]
    timestamp: datetime = field(default_factory=datetime.now)
    atr_value: float = 0.0
    account_risk_pct: float = 0.0
    position_size: float = 0.0

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "type": self.signal_type.value,
            "strength": self.strength.name,
            "entry": round(self.entry_price, 5),
            "sl": round(self.stop_loss, 5),
            "tp": round(self.take_profit, 5),
            "risk_reward": round(self.risk_reward, 2),
            "confluence_score": self.confluence_score,
            "conditions": self.conditions_met,
            "timestamp": self.timestamp.isoformat(),
            "atr": round(self.atr_value, 5),
            "risk_pct": round(self.account_risk_pct, 4),
            "position_size": round(self.position_size, 2),
        }


class SignalGenerator:
    """Generates trading signals based on technical analysis."""

    def __init__(self):
        self.settings = get_settings()
        self._last_signal_time: dict[str, datetime] = {}

    def analyze(
        self,
        symbol: str,
        timeframe: str,
        df: pd.DataFrame,
        account_balance: float,
    ) -> Optional[TradingSignal]:
        """Analyze market data and generate a signal if conditions are met."""
        if df is None or len(df) < 50:
            logger.warning(f"Insufficient data for {symbol} {timeframe}")
            return None

        # Check cooldown
        if self._is_in_cooldown(symbol):
            return None

        # Calculate indicators
        df = calculate_all_indicators(df)
        conditions = get_signal_conditions(df)
        last = df.iloc[-1]

        # Evaluate buy/sell conditions
        buy_score, buy_conditions = self._evaluate_buy_conditions(conditions, last)
        sell_score, sell_conditions = self._evaluate_sell_conditions(conditions, last)

        # Check minimum confluence
        min_score = self.settings.signals.min_confluence_score
        if buy_score < min_score and sell_score < min_score:
            return None

        # Determine signal direction
        if buy_score >= sell_score and buy_score >= min_score:
            signal_type = SignalType.BUY
            score = buy_score
            conditions_met = buy_conditions
        elif sell_score > buy_score and sell_score >= min_score:
            signal_type = SignalType.SELL
            score = sell_score
            conditions_met = sell_conditions
        else:
            return None

        # Check trend alignment if required
        if self.settings.signals.require_trend_alignment:
            higher_tf_trend = self._get_higher_timeframe_trend(symbol, timeframe)
            if signal_type == SignalType.BUY and higher_tf_trend == "down":
                logger.info(f"Signal rejected: trend misalignment for {symbol}")
                return None
            if signal_type == SignalType.SELL and higher_tf_trend == "up":
                logger.info(f"Signal rejected: trend misalignment for {symbol}")
                return None

        # Calculate entry, SL, TP
        atr = last["atr"]
        entry = last["close"]

        if signal_type == SignalType.BUY:
            sl = entry - (atr * self.settings.indicators.atr_multiplier_sl)
            tp = entry + (atr * self.settings.indicators.atr_multiplier_tp)
        else:
            sl = entry + (atr * self.settings.indicators.atr_multiplier_sl)
            tp = entry - (atr * self.settings.indicators.atr_multiplier_tp)

        risk_reward = abs(tp - entry) / abs(entry - sl) if entry != sl else 0

        # Check minimum risk:reward
        if risk_reward < self.settings.risk.risk_reward_ratio:
            logger.info(f"Signal rejected: poor R:R {risk_reward:.2f} for {symbol}")
            return None

        # Calculate position size
        risk_amount = account_balance * self.settings.risk.account_risk_per_trade
        position_size = self._calculate_position_size(symbol, entry, sl, risk_amount)

        # Determine strength
        strength = self._determine_strength(score)

        # Create signal
        signal = TradingSignal(
            symbol=symbol,
            timeframe=timeframe,
            signal_type=signal_type,
            strength=strength,
            entry_price=entry,
            stop_loss=sl,
            take_profit=tp,
            risk_reward=risk_reward,
            confluence_score=score,
            conditions_met=conditions_met,
            atr_value=atr,
            account_risk_pct=self.settings.risk.account_risk_per_trade,
            position_size=position_size,
        )

        # Update cooldown
        self._last_signal_time[symbol] = datetime.now()

        logger.info(f"Signal generated: {signal.to_dict()}")
        return signal

    def _evaluate_buy_conditions(
        self, conditions: dict, last: pd.Series
    ) -> tuple[int, list[str]]:
        """Evaluate bullish conditions and return score and list of met conditions."""
        score = 0
        met = []

        # Trend alignment (strongest signal)
        if conditions.get("trend_up"):
            score += 2
            met.append("trend_up")

        # MACD bullish cross
        if conditions.get("macd_bullish_cross"):
            score += 2
            met.append("macd_bullish_cross")

        # MA bullish cross
        if conditions.get("ma_bullish_cross"):
            score += 1
            met.append("ma_bullish_cross")

        # RSI oversold (mean reversion)
        if conditions.get("rsi_oversold"):
            score += 1
            met.append("rsi_oversold")

        # RSI bullish divergence
        if conditions.get("rsi_bullish_div"):
            score += 2
            met.append("rsi_bullish_div")

        # Price near support
        if conditions.get("price_near_support"):
            score += 1
            met.append("price_near_support")

        # MACD histogram increasing
        if conditions.get("macd_hist_increasing"):
            score += 1
            met.append("macd_hist_increasing")

        # BB breakout up with squeeze
        if conditions.get("bb_breakout_up") and conditions.get("bb_squeeze"):
            score += 2
            met.append("bb_squeeze_breakout_up")

        # Strong trend confirmation
        if conditions.get("strong_trend") and conditions.get("trend_up"):
            score += 1
            met.append("strong_trend")

        return score, met

    def _evaluate_sell_conditions(
        self, conditions: dict, last: pd.Series
    ) -> tuple[int, list[str]]:
        """Evaluate bearish conditions and return score and list of met conditions."""
        score = 0
        met = []

        # Trend alignment
        if conditions.get("trend_down"):
            score += 2
            met.append("trend_down")

        # MACD bearish cross
        if conditions.get("macd_bearish_cross"):
            score += 2
            met.append("macd_bearish_cross")

        # MA bearish cross
        if conditions.get("ma_bearish_cross"):
            score += 1
            met.append("ma_bearish_cross")

        # RSI overbought
        if conditions.get("rsi_overbought"):
            score += 1
            met.append("rsi_overbought")

        # RSI bearish divergence
        if conditions.get("rsi_bearish_div"):
            score += 2
            met.append("rsi_bearish_div")

        # Price near resistance
        if conditions.get("price_near_resistance"):
            score += 1
            met.append("price_near_resistance")

        # MACD histogram decreasing
        if not conditions.get("macd_hist_increasing"):
            score += 1
            met.append("macd_hist_decreasing")

        # BB breakout down with squeeze
        if conditions.get("bb_breakout_down") and conditions.get("bb_squeeze"):
            score += 2
            met.append("bb_squeeze_breakout_down")

        # Strong trend confirmation
        if conditions.get("strong_trend") and conditions.get("trend_down"):
            score += 1
            met.append("strong_trend")

        return score, met

    def _get_higher_timeframe_trend(self, symbol: str, current_tf: str) -> str:
        """Get trend direction from higher timeframe."""
        timeframes = ["M15", "H1", "H4", "D1"]
        try:
            idx = timeframes.index(current_tf)
            if idx + 1 < len(timeframes):
                higher_tf = timeframes[idx + 1]
                # In production, fetch higher TF data
                # For now, return neutral
                return "neutral"
        except ValueError:
            pass
        return "neutral"

    def _is_in_cooldown(self, symbol: str) -> bool:
        """Check if symbol is in signal cooldown period."""
        if symbol not in self._last_signal_time:
            return False
        elapsed = (datetime.now() - self._last_signal_time[symbol]).total_seconds() / 60
        return elapsed < self.settings.signals.cooldown_minutes

    def _determine_strength(self, score: int) -> SignalStrength:
        """Determine signal strength from confluence score."""
        if score >= 7:
            return SignalStrength.VERY_STRONG
        elif score >= 5:
            return SignalStrength.STRONG
        elif score >= 3:
            return SignalStrength.MODERATE
        return SignalStrength.WEAK

    def _calculate_position_size(
        self, symbol: str, entry: float, sl: float, risk_amount: float
    ) -> float:
        """Calculate position size based on risk."""
        # Simplified - in production use MT5 client
        sl_distance = abs(entry - sl)
        if sl_distance == 0:
            return 0.0

        # Approximate pip value for 1 lot (varies by symbol)
        pip_value = 10.0  # $10 per pip per lot for major pairs
        if "JPY" in symbol:
            pip_value = 9.0  # Approximate for JPY pairs

        sl_pips = sl_distance / (0.01 if "JPY" in symbol else 0.0001)
        volume = risk_amount / (sl_pips * pip_value)

        # Round to 0.01 lots
        return round(volume / 0.01) * 0.01


# Singleton
_generator: SignalGenerator | None = None


def get_signal_generator() -> SignalGenerator:
    global _generator
    if _generator is None:
        _generator = SignalGenerator()
    return _generator