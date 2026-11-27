import { ChevronLeft, ChevronRight, Zap, Settings, BarChart3, ListChecks, Wallet, AlertCircle } from 'lucide-react';
import { useStore } from '../store';
import { SIGNAL_TIMEFRAMES, SYMBOLS } from '../constants';

interface SidebarProps {
  onToggle: () => void;
  isOpen: boolean;
}

export function Sidebar({ onToggle, isOpen }: SidebarProps) {
  const {
    selectedSymbol,
    setSelectedSymbol,
    selectedTimeframe,
    setSelectedTimeframe,
    connected,
    signals,
    theme,
    toggleTheme,
  } = useStore();

  const activeSignals = Object.values(signals).filter((s) => s.type !== 'none').length;

  if (!isOpen) {
    return (
      <button
        onClick={onToggle}
        className="fixed left-4 top-4 z-50 p-2 rounded-lg bg-white border border-dark-200 shadow-lg hover:bg-dark-50 transition-colors"
        aria-label="Open sidebar"
      >
        <ChevronRight className="w-6 h-6 text-dark-600" />
      </button>
    );
  }

  return (
    <aside className="fixed left-0 top-0 h-full w-72 bg-white border-r border-dark-200 z-40 flex flex-col transition-transform duration-300">
      {/* Header */}
      <div className="p-4 border-b border-dark-200 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary-100 text-primary-600">
            <Zap className="w-5 h-5" />
          </div>
          <div>
            <h1 className="font-bold text-dark-900">Forex Bot</h1>
            <p className="text-xs text-dark-500">Trading Dashboard</p>
          </div>
        </div>
        <button
          onClick={onToggle}
          className="p-1.5 rounded-lg hover:bg-dark-100 transition-colors"
          aria-label="Close sidebar"
        >
          <ChevronLeft className="w-5 h-5 text-dark-500" />
        </button>
      </div>

      {/* Connection Status */}
      <div className="p-4 border-b border-dark-200">
        <div className="flex items-center gap-3">
          <div className={`w-3 h-3 rounded-full ${connected ? 'bg-primary-500' : 'bg-danger-500'}`} />
          <span className="text-sm font-medium text-dark-700">
            {connected ? 'Connected' : 'Disconnected'}
          </span>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
        <div className="px-3 py-2">
          <h2 className="text-xs font-semibold text-dark-400 uppercase tracking-wide">Symbols</h2>
        </div>
        {SYMBOLS.map((symbol) => (
          <button
            key={symbol}
            onClick={() => setSelectedSymbol(symbol)}
            className={`w-full px-3 py-2 rounded-lg text-sm font-medium transition-all ${
              selectedSymbol === symbol
                ? 'bg-primary-50 text-primary-700 border border-primary-200'
                : 'text-dark-600 hover:bg-dark-50 hover:text-dark-900'
            }`}
          >
            {symbol}
          </button>
        ))}

        <div className="pt-4 px-3 pb-2 border-t border-dark-200">
          <h2 className="text-xs font-semibold text-dark-400 uppercase tracking-wide">Timeframes</h2>
        </div>
        {SIGNAL_TIMEFRAMES.map((tf) => (
          <button
            key={tf}
            onClick={() => setSelectedTimeframe(tf)}
            className={`w-full px-3 py-2 rounded-lg text-sm font-medium transition-all ${
              selectedTimeframe === tf
                ? 'bg-blue-50 text-blue-700 border border-blue-200'
                : 'text-dark-600 hover:bg-dark-50 hover:text-dark-900'
            }`}
          >
            {tf}
          </button>
        ))}

        {/* Quick Stats */}
        <div className="pt-4 border-t border-dark-200">
          <div className="px-3 pb-2">
            <h2 className="text-xs font-semibold text-dark-400 uppercase tracking-wide">Quick Stats</h2>
          </div>
          <div className="px-3 space-y-2">
            <div className="p-3 rounded-lg bg-dark-50">
              <div className="flex items-center justify-between text-sm">
                <span className="text-dark-500">Active Signals</span>
                <span className="font-bold text-dark-900">{activeSignals}</span>
              </div>
            </div>
            <div className="p-3 rounded-lg bg-dark-50">
              <div className="flex items-center justify-between text-sm">
                <span className="text-dark-500">Theme</span>
                <button
                  onClick={toggleTheme}
                  className="px-3 py-1 rounded-full text-xs font-medium transition-colors"
                >
                  {theme === 'light' ? '☀️ Light' : '🌙 Dark'}
                </button>
              </div>
            </div>
          </div>
        </div>
      </nav>

      {/* Footer */}
      <div className="p-4 border-t border-dark-200 space-y-2">
        <button className="w-full btn-secondary justify-center gap-2">
          <BarChart3 className="w-4 h-4" />
          Backtest
        </button>
        <button className="w-full btn-secondary justify-center gap-2">
          <ListChecks className="w-4 h-4" />
          Signal History
        </button>
        <button className="w-full btn-secondary justify-center gap-2">
          <Wallet className="w-4 h-4" />
          Account
        </button>
        <button className="w-full btn-secondary justify-center gap-2">
          <Settings className="w-4 h-4" />
          Settings
        </button>
      </div>
    </aside>
  );
}