import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { TradingSignal, AccountInfo, MarketDataPoint, Position, Order, Settings } from './types';

interface AppState {
  // Connection
  connected: boolean;
  setConnected: (connected: boolean) => void;

  // Account
  account: AccountInfo | null;
  setAccount: (account: AccountInfo | null) => void;

  // Signals
  signals: Record<string, TradingSignal>;
  addSignal: (signal: TradingSignal) => void;
  getSignal: (symbol: string, timeframe: string) => TradingSignal | undefined;
  getAllSignals: () => TradingSignal[];

  // Market Data
  marketData: Record<string, MarketDataPoint[]>;
  setMarketData: (key: string, data: MarketDataPoint[]) => void;
  getMarketData: (symbol: string, timeframe: string) => MarketDataPoint[] | undefined;

  // Positions & Orders
  positions: Position[];
  setPositions: (positions: Position[]) => void;
  orders: Order[];
  setOrders: (orders: Order[]) => void;

  // Settings
  settings: Settings | null;
  setSettings: (settings: Settings) => void;

  // UI State
  selectedSymbol: string;
  setSelectedSymbol: (symbol: string) => void;
  selectedTimeframe: string;
  setSelectedTimeframe: (timeframe: string) => void;
  sidebarOpen: boolean;
  setSidebarOpen: (open: boolean) => void;
  theme: 'light' | 'dark';
  toggleTheme: () => void;
}

const DEFAULT_SYMBOL = 'EURUSD';
const DEFAULT_TIMEFRAME = 'H1';

export const useStore = create<AppState>()(
  persist(
    (set, get) => ({
      // Connection
      connected: false,
      setConnected: (connected) => set({ connected }),

      // Account
      account: null,
      setAccount: (account) => set({ account }),

      // Signals
      signals: {},
      addSignal: (signal) => set((state) => ({
        signals: {
          ...state.signals,
          [`${signal.symbol}_${signal.timeframe}`]: signal,
        },
      })),
      getSignal: (symbol, timeframe) => get().signals[`${symbol}_${timeframe}`],
      getAllSignals: () => Object.values(get().signals),

      // Market Data
      marketData: {},
      setMarketData: (key, data) => set((state) => ({
        marketData: { ...state.marketData, [key]: data },
      })),
      getMarketData: (symbol, timeframe) => get().marketData[`${symbol}_${timeframe}`],

      // Positions & Orders
      positions: [],
      setPositions: (positions) => set({ positions }),
      orders: [],
      setOrders: (orders) => set({ orders }),

      // Settings
      settings: null,
      setSettings: (settings) => set({ settings }),

      // UI State
      selectedSymbol: DEFAULT_SYMBOL,
      setSelectedSymbol: (selectedSymbol) => set({ selectedSymbol }),
      selectedTimeframe: DEFAULT_TIMEFRAME,
      setSelectedTimeframe: (selectedTimeframe) => set({ selectedTimeframe }),
      sidebarOpen: true,
      setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),
      theme: 'light',
      toggleTheme: () => set((state) => ({ theme: state.theme === 'light' ? 'dark' : 'light' })),
    }),
    {
      name: 'forex-bot-store',
      partialize: (state) => ({
        selectedSymbol: state.selectedSymbol,
        selectedTimeframe: state.selectedTimeframe,
        sidebarOpen: state.sidebarOpen,
        theme: state.theme,
      }),
    }
  )
);