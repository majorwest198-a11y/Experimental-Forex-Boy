import axios from 'axios';
import type {
  TradingSignal,
  AccountInfo,
  MarketDataResponse,
  Position,
  Order,
  BacktestResult,
  BacktestRequest,
  Settings,
} from './types';

const api = axios.create({
  baseURL: '/api',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const signalsApi = {
  getAll: (symbol?: string, timeframe?: string) =>
    api.get<TradingSignal[]>('/signals', { params: { symbol, timeframe } }),

  getOne: (symbol: string, timeframe: string) =>
    api.get<TradingSignal>(`/signals/${symbol}/${timeframe}`),
};

export const accountApi = {
  get: () => api.get<AccountInfo>('/account'),
};

export const marketApi = {
  getData: (symbol: string, timeframe: string, count = 200) =>
    api.get<MarketDataResponse>(`/market-data/${symbol}/${timeframe}`, { params: { count } }),
};

export const positionsApi = {
  get: (symbol?: string) => api.get<Position[]>('/positions', { params: { symbol } }),
};

export const ordersApi = {
  get: (symbol?: string) => api.get<Order[]>('/orders', { params: { symbol } }),
};

export const backtestApi = {
  run: (request: BacktestRequest) => api.post<BacktestResult>('/backtest', request),
};

export const settingsApi = {
  get: () => api.get<Settings>('/settings'),
  update: (settings: Partial<Settings>) => api.post('/settings', settings),
};

export const connectionApi = {
  connect: () => api.post('/connect'),
  disconnect: () => api.post('/disconnect'),
};

export default api;