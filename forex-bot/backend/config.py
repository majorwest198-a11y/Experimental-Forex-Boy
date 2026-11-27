"""Configuration management for the forex trading bot."""
from pathlib import Path
from typing import Any
import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class MT5Config(BaseModel):
    login: int
    password: str
    server: str
    path: str | None = None


class TradingConfig(BaseModel):
    symbols: list[str]
    timeframes: list[str]
    primary_timeframe: str
    max_spread_pips: float


class RiskConfig(BaseModel):
    account_risk_per_trade: float
    max_daily_risk: float
    max_open_trades: int
    risk_reward_ratio: float


class IndicatorConfig(BaseModel):
    rsi_period: int = 14
    rsi_oversold: int = 30
    rsi_overbought: int = 70
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    ma_fast_period: int = 20
    ma_fast_type: str = "EMA"
    ma_slow_period: int = 50
    ma_slow_type: str = "EMA"
    ma_trend_period: int = 200
    ma_trend_type: str = "EMA"
    atr_period: int = 14
    atr_multiplier_sl: float = 1.5
    atr_multiplier_tp: float = 3.0


class SignalConfig(BaseModel):
    min_confluence_score: int = 3
    cooldown_minutes: int = 60
    require_trend_alignment: bool = True


class BacktestConfig(BaseModel):
    start_date: str
    end_date: str
    initial_balance: float
    commission_per_lot: float
    slippage_pips: float


class DashboardConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000
    ws_port: int = 8001
    update_interval_seconds: int = 5


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    mt5: MT5Config
    trading: TradingConfig
    risk: RiskConfig
    indicators: IndicatorConfig
    signals: SignalConfig
    backtest: BacktestConfig
    dashboard: DashboardConfig

    @classmethod
    def from_yaml(cls, path: str | Path) -> "Settings":
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls(**data)


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
        _settings = Settings.from_yaml(config_path)
    return _settings


def reload_settings() -> Settings:
    global _settings
    config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    _settings = Settings.from_yaml(config_path)
    return _settings