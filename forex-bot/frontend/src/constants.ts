export const SYMBOLS = [
  'EURUSD',
  'GBPUSD',
  'USDJPY',
  'AUDUSD',
  'USDCAD',
  'NZDUSD',
  'EURGBP',
  'EURJPY',
];

export const SIGNAL_TIMEFRAMES = ['M15', 'H1', 'H4', 'D1'];

export const TIMEFRAME_LABELS: Record<string, string> = {
  M1: '1 Minute',
  M5: '5 Minutes',
  M15: '15 Minutes',
  M30: '30 Minutes',
  H1: '1 Hour',
  H4: '4 Hours',
  D1: 'Daily',
  W1: 'Weekly',
  MN1: 'Monthly',
};

export const STRENGTH_COLORS = {
  WEAK: 'bg-gray-100 text-gray-700',
  MODERATE: 'bg-blue-100 text-blue-700',
  STRONG: 'bg-primary-100 text-primary-700',
  VERY_STRONG: 'bg-purple-100 text-purple-700',
};

export const STRENGTH_LABELS = {
  WEAK: 'Weak',
  MODERATE: 'Moderate',
  STRONG: 'Strong',
  VERY_STRONG: 'Very Strong',
};

export const API_BASE_URL = '/api';
export const WS_URL = `ws://${typeof window !== 'undefined' ? window.location.hostname : 'localhost'}:8000/ws`;