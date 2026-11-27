export interface TradingSignal {
  symbol: string;
  timeframe: string;
  type: 'buy' | 'sell' | 'none';
  strength: 'WEAK' | 'MODERATE' | 'STRONG' | 'VERY_STRONG';
  entry: number;
  sl: number;
  tp: number;
  risk_reward: number;
  confluence_score: number;
  conditions: string[];
  timestamp: string;
  atr: number;
  risk_pct: number;
  position_size: number;
}

export interface AccountInfo {
  login: number;
  balance: number;
  equity: number;
  margin: number;
  free_margin: number;
  margin_level: number;
  profit: number;
  currency: string;
  leverage: number;
}

export interface MarketDataPoint {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  rsi?: number;
  macd?: number;
  macd_signal?: number;
  macd_hist?: number;
  ma_fast?: number;
  ma_slow?: number;
  ma_trend?: number;
  atr?: number;
  bb_upper?: number;
  bb_middle?: number;
  bb_lower?: number;
}

export interface MarketDataResponse {
  symbol: string;
  timeframe: string;
  data: MarketDataPoint[];
}

export interface Position {
  ticket: number;
  symbol: string;
  type: 'buy' | 'sell';
  volume: number;
  price_open: number;
  sl: number;
  tp: number;
  price_current: number;
  profit: number;
  swap: number;
  comment: string;
  magic: number;
  time: string;
}

export interface Order {
  ticket: number;
  symbol: string;
  type: number;
  volume: number;
  price_open: number;
  sl: number;
  tp: number;
  comment: string;
  magic: number;
  time_setup: string;
}

export interface BacktestResult {
  initial_balance: number;
  final_balance: number;
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate: number;
  total_pnl: number;
  max_drawdown: number;
  max_drawdown_pct: number;
  profit_factor: number;
  sharpe_ratio: number;
  avg_win: number;
  avg_loss: number;
  avg_risk_reward: number;
  trades: BacktestTrade[];
  equity_curve: EquityPoint[];
}

export interface BacktestTrade {
  symbol: string;
  entry_time: string;
  exit_time: string | null;
  entry_price: number;
  exit_price: number | null;
  type: 'buy' | 'sell';
  volume: number;
  sl: number;
  tp: number;
  pnl: number;
  commission: number;
  status: string;
}

export interface EquityPoint {
  time: string;
  balance: number;
  equity: number;
}

export interface Settings {
  mt5: { login: number; server: string };
  trading: {
    symbols: string[];
    timeframes: string[];
    primary_timeframe: string;
    max_spread_pips: number;
  };
  risk: {
    account_risk_per_trade: number;
    max_daily_risk: number;
    max_open_trades: number;
    risk_reward_ratio: number;
  };
  indicators: {
    rsi_period: number;
    rsi_oversold: number;
    rsi_overbought: number;
    macd_fast: number;
    macd_slow: number;
    macd_signal: number;
    ma_fast_period: number;
    ma_fast_type: string;
    ma_slow_period: number;
    ma_slow_type: string;
    ma_trend_period: number;
    ma_trend_type: string;
    atr_period: number;
    atr_multiplier_sl: number;
    atr_multiplier_tp: number;
  };
  signals: {
    min_confluence_score: number;
    cooldown_minutes: number;
    require_trend_alignment: boolean;
  };
  backtest: {
    start_date: string;
    end_date: string;
    initial_balance: number;
    commission_per_lot: number;
    slippage_pips: number;
  };
  dashboard: {
    host: string;
    port: number;
    ws_port: number;
    update_interval_seconds: number;
  };
}

export type WSMessageType = 'signal' | 'account' | 'init' | 'pong';

export interface WSMessage {
  type: WSMessageType;
  data: any;
}