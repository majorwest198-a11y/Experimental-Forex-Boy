import { useEffect, useState } from 'react';
import { RefreshCw, TrendingUp, TrendingDown, Minus, DollarSign, Wallet, Activity, AlertTriangle } from 'lucide-react';
import { Chart } from '../components/Chart';
import { SignalCard } from '../components/SignalCard';
import { useStore } from '../store';
import { marketApi, signalsApi, accountApi, positionsApi, ordersApi } from '../api';
import { SYMBOLS, SIGNAL_TIMEFRAMES, TIMEFRAME_LABELS } from '../constants';
import type { MarketDataPoint, TradingSignal } from '../types';

export function Dashboard() {
  const {
    selectedSymbol,
    selectedTimeframe,
    setSelectedSymbol,
    setSelectedTimeframe,
    signals,
    marketData,
    setMarketData,
    account,
    setAccount,
    positions,
    setPositions,
    orders,
    setOrders,
    connected,
    setConnected,
  } = useStore();

  const [loading, setLoading] = useState(true);
  const [chartIndicators, setChartIndicators] = useState({
    showMA: true,
    showBB: true,
    showRSI: false,
    showMACD: false,
  });

  // Current signal for selected symbol/timeframe
  const currentSignal = signals[`${selectedSymbol}_${selectedTimeframe}`];
  const currentMarketData = marketData[`${selectedSymbol}_${selectedTimeframe}`];

  // Fetch initial data
  useEffect(() => {
    async function fetchInitialData() {
      setLoading(true);
      try {
        const [accountRes, signalsRes, positionsRes, ordersRes] = await Promise.allSettled([
          accountApi.get(),
          signalsApi.getAll(),
          positionsApi.get(),
          ordersApi.get(),
        ]);

        if (accountRes.status === 'fulfilled') {
          setAccount(accountRes.value.data);
          setConnected(true);
        } else {
          setConnected(false);
        }

        if (signalsRes.status === 'fulfilled') {
          signalsRes.value.data.forEach((s: TradingSignal) => {
            useStore.getState().addSignal(s);
          });
        }

        if (positionsRes.status === 'fulfilled') {
          setPositions(positionsRes.value.data);
        }

        if (ordersRes.status === 'fulfilled') {
          setOrders(ordersRes.value.data);
        }

        // Fetch market data for current selection
        await fetchMarketData();
      } catch (e) {
        console.error('Failed to fetch initial data:', e);
        setConnected(false);
      } finally {
        setLoading(false);
      }
    }

    fetchInitialData();
  }, []);

  // Fetch market data when symbol/timeframe changes
  const fetchMarketData = async () => {
    try {
      const res = await marketApi.getData(selectedSymbol, selectedTimeframe, 300);
      setMarketData(`${selectedSymbol}_${selectedTimeframe}`, res.data.data);
    } catch (e) {
      console.error('Failed to fetch market data:', e);
    }
  };

  useEffect(() => {
    fetchMarketData();
  }, [selectedSymbol, selectedTimeframe]);

  // Auto-refresh account/positions every 30 seconds
  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        const [accountRes, positionsRes, ordersRes] = await Promise.allSettled([
          accountApi.get(),
          positionsApi.get(),
          ordersApi.get(),
        ]);

        if (accountRes.status === 'fulfilled') {
          setAccount(accountRes.value.data);
          setConnected(true);
        }

        if (positionsRes.status === 'fulfilled') {
          setPositions(positionsRes.value.data);
        }

        if (ordersRes.status === 'fulfilled') {
          setOrders(ordersRes.value.data);
        }
      } catch (e) {
        console.error('Auto-refresh failed:', e);
        setConnected(false);
      }
    }, 30000);

    return () => clearInterval(interval);
  }, [setAccount, setPositions, setOrders, setConnected]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[calc(100vh-4rem)]">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-dark-600">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen">
      {/* Top Bar */}
      <header className="bg-white border-b border-dark-200 sticky top-0 z-30">
        <div className="max-w-full mx-auto px-6 py-4">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div className="flex items-center gap-4">
              <h1 className="text-2xl font-bold text-dark-900">Dashboard</h1>
              <div className="hidden sm:flex items-center gap-3 px-3 py-1 rounded-lg bg-dark-50">
                <span className="text-xs text-dark-500">Symbol:</span>
                <select
                  value={selectedSymbol}
                  onChange={(e) => setSelectedSymbol(e.target.value)}
                  className="text-sm font-medium text-dark-900 bg-transparent focus:outline-none"
                >
                  {SYMBOLS.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
                <span className="text-xs text-dark-500">Timeframe:</span>
                <select
                  value={selectedTimeframe}
                  onChange={(e) => setSelectedTimeframe(e.target.value)}
                  className="text-sm font-medium text-dark-900 bg-transparent focus:outline-none"
                >
                  {SIGNAL_TIMEFRAMES.map((tf) => (
                    <option key={tf} value={tf}>{TIMEFRAME_LABELS[tf]}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex items-center gap-4">
              {/* Connection Status */}
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-dark-50">
                <span className={`w-2 h-2 rounded-full ${connected ? 'bg-primary-500' : 'bg-danger-500'}`} />
                <span className="text-sm font-medium text-dark-700">
                  {connected ? 'Live' : 'Offline'}
                </span>
              </div>

              {/* Account Summary */}
              {account && (
                <div className="hidden md:flex items-center gap-4 px-4 py-2 rounded-lg bg-primary-50 border border-primary-100">
                  <DollarSign className="w-5 h-5 text-primary-600" />
                  <div>
                    <div className="text-xs text-primary-600">Balance</div>
                    <div className="font-mono font-bold text-primary-900">${account.balance.toLocaleString(undefined, { minimumFractionDigits: 2 })}</div>
                  </div>
                  <div className="w-px h-6 bg-primary-200" />
                  <div>
                    <div className="text-xs text-primary-600">Equity</div>
                    <div className="font-mono font-bold text-primary-900">${account.equity.toLocaleString(undefined, { minimumFractionDigits: 2 })}</div>
                  </div>
                  <div className="w-px h-6 bg-primary-200" />
                  <div className={`text-right`}>
                    <div className="text-xs text-primary-600">P&L</div>
                    <div className={`font-mono font-bold ${account.profit >= 0 ? 'text-primary-700' : 'text-danger-700'}`}>
                      {account.profit >= 0 ? '+' : ''}${account.profit.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                    </div>
                  </div>
                </div>
              )}

              <button
                onClick={fetchMarketData}
                disabled={loading}
                className="btn-secondary"
              >
                <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                <span className="hidden sm:inline">Refresh</span>
              </button>
            </div>
          </div>

          {/* Mobile symbol/timeframe selector */}
          <div className="sm:hidden mt-4 flex items-center gap-2 overflow-x-auto pb-2">
            <select
              value={selectedSymbol}
              onChange={(e) => setSelectedSymbol(e.target.value)}
              className="input py-2 flex-shrink-0"
            >
              {SYMBOLS.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
            <select
              value={selectedTimeframe}
              onChange={(e) => setSelectedTimeframe(e.target.value)}
              className="input py-2 flex-shrink-0"
            >
              {SIGNAL_TIMEFRAMES.map((tf) => (
                <option key={tf} value={tf}>{TIMEFRAME_LABELS[tf]}</option>
              ))}
            </select>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-full mx-auto px-6 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Chart Section - 2/3 width */}
          <div className="lg:col-span-2 space-y-6">
            {/* Chart */}
            <div className="card">
              <div className="card-header flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                <div className="flex items-center gap-3">
                  <h2 className="text-lg font-semibold text-dark-900">
                    {selectedSymbol} <span className="font-normal text-dark-500">({TIMEFRAME_LABELS[selectedTimeframe]})</span>
                  </h2>
                  {currentSignal && (
                    <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm font-semibold ${
                      currentSignal.type === 'buy'
                        ? 'bg-primary-100 text-primary-700'
                        : currentSignal.type === 'sell'
                        ? 'bg-danger-100 text-danger-700'
                        : 'bg-dark-100 text-dark-700'
                    }`}>
                      {currentSignal.type === 'buy' && <TrendingUp className="w-3 h-3" />}
                      {currentSignal.type === 'sell' && <TrendingDown className="w-3 h-3" />}
                      {currentSignal.type === 'none' && <Minus className="w-3 h-3" />}
                      {currentSignal.type.toUpperCase()} Signal
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <label className="flex items-center gap-2 text-sm text-dark-600">
                    <input
                      type="checkbox"
                      checked={chartIndicators.showMA}
                      onChange={(e) => setChartIndicators({ ...chartIndicators, showMA: e.target.checked })}
                      className="rounded border-dark-300 text-primary-600 focus:ring-primary-500"
                    />
                    MA (20/50/200)
                  </label>
                  <label className="flex items-center gap-2 text-sm text-dark-600">
                    <input
                      type="checkbox"
                      checked={chartIndicators.showBB}
                      onChange={(e) => setChartIndicators({ ...chartIndicators, showBB: e.target.checked })}
                      className="rounded border-dark-300 text-primary-600 focus:ring-primary-500"
                    />
                    Bollinger Bands
                  </label>
                </div>
              </div>
              <div className="card-body p-0">
                {currentMarketData && currentMarketData.length > 0 ? (
                  <Chart
                    data={currentMarketData}
                    symbol={selectedSymbol}
                    timeframe={selectedTimeframe}
                    signal={currentSignal}
                    height={500}
                    indicators={chartIndicators}
                  />
                ) : (
                  <div className="flex items-center justify-center h-[500px] text-dark-500">
                    <p>No market data available. Click Refresh or check MT5 connection.</p>
                  </div>
                )}
              </div>
            </div>

            {/* Current Signal Details */}
            {currentSignal && currentSignal.type !== 'none' && (
              <SignalCard signal={currentSignal} />
            )}

            {/* All Signals Grid */}
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-dark-900">All Active Signals</h2>
              </div>
              <div className="card-body">
                const allSignals = Object.values(signals).filter(s => s.type !== 'none');
                if (allSignals.length === 0) {
                  <div className="text-center py-12 text-dark-500">
                    <Activity className="w-12 h-12 mx-auto mb-4 text-dark-300" />
                    <p>No active signals. Waiting for market conditions...</p>
                  </div>
                } else {
                  <div className="space-y-3">
                    {allSignals
                      .sort((a, b) => b.confluence_score - a.confluence_score)
                      .map((signal) => (
                        <SignalCard key={`${signal.symbol}_${signal.timeframe}`} signal={signal} compact />
                      ))}
                  </div>
                }
              </div>
            </div>
          </div>

          {/* Sidebar Panel - 1/3 width */}
          <div className="space-y-6">
            {/* Account Info */}
            <div className="card">
              <div className="card-header flex items-center justify-between">
                <h2 className="text-lg font-semibold text-dark-900 flex items-center gap-2">
                  <Wallet className="w-5 h-5 text-primary-600" />
                  Account
                </h2>
                {connected && <span className="w-2 h-2 rounded-full bg-primary-500" />}
              </div>
              <div className="card-body space-y-4">
                {account ? (
                  <>
                    <div className="grid grid-cols-2 gap-4">
                      <StatCard label="Balance" value={`$${account.balance.toLocaleString(undefined, { minimumFractionDigits: 2 })}`} icon={<DollarSign className="w-5 h-5" />} />
                      <StatCard label="Equity" value={`$${account.equity.toLocaleString(undefined, { minimumFractionDigits: 2 })}`} icon={<Activity className="w-5 h-5" />} />
                      <StatCard label="Margin" value={`$${account.margin.toLocaleString(undefined, { minimumFractionDigits: 2 })}`} icon={<AlertTriangle className="w-5 h-5" />} />
                      <StatCard label="Free Margin" value={`$${account.free_margin.toLocaleString(undefined, { minimumFractionDigits: 2 })}`} icon={<DollarSign className="w-5 h-5" />} />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <StatCard label="Margin Level" value={`${(account.margin_level * 100).toFixed(1)}%`} icon={<TrendingUp className="w-5 h-5" />} />
                      <StatCard label="P&L" value={`${account.profit >= 0 ? '+' : ''}$${account.profit.toLocaleString(undefined, { minimumFractionDigits: 2 })}`} icon={<Activity className="w-5 h-5"} positive={account.profit >= 0} />
                      <StatCard label="Leverage" value={`1:${account.leverage}`} icon={<AlertTriangle className="w-5 h-5"} />
                      <StatCard label="Currency" value={account.currency} icon={<DollarSign className="w-5 h-5"} />
                    </div>
                  </>
                ) : (
                  <div className="text-center py-8 text-dark-500">
                    <AlertTriangle className="w-12 h-12 mx-auto mb-4 text-dark-300" />
                    <p>Account data unavailable</p>
                    <p className="text-xs mt-1">Check MT5 connection</p>
                  </div>
                )}
              </div>
            </div>

            {/* Open Positions */}
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-dark-900">Open Positions ({positions.length})</h2>
              </div>
              <div className="card-body p-0">
                {positions.length === 0 ? (
                  <div className="p-8 text-center text-dark-500">
                    <p>No open positions</p>
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead>
                        <tr className="border-b border-dark-200 bg-dark-50">
                          <th className="px-4 py-3 text-left text-xs font-semibold text-dark-500 uppercase tracking-wide">Symbol</th>
                          <th className="px-4 py-3 text-left text-xs font-semibold text-dark-500 uppercase tracking-wide">Type</th>
                          <th className="px-4 py-3 text-right text-xs font-semibold text-dark-500 uppercase tracking-wide">Volume</th>
                          <th className="px-4 py-3 text-right text-xs font-semibold text-dark-500 uppercase tracking-wide">Entry</th>
                          <th className="px-4 py-3 text-right text-xs font-semibold text-dark-500 uppercase tracking-wide">Current</th>
                          <th className="px-4 py-3 text-right text-xs font-semibold text-dark-500 uppercase tracking-wide">P&L</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-dark-100">
                        {positions.map((pos) => (
                          <tr key={pos.ticket} className="hover:bg-dark-50">
                            <td className="px-4 py-3 font-mono text-sm text-dark-900">{pos.symbol}</td>
                            <td className="px-4 py-3">
                              <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium ${pos.type === 'buy' ? 'bg-primary-100 text-primary-700' : 'bg-danger-100 text-danger-700'}`}>
                                {pos.type.toUpperCase()}
                              </span>
                            </td>
                            <td className="px-4 py-3 text-right font-mono text-sm text-dark-900">{pos.volume.toFixed(2)}</td>
                            <td className="px-4 py-3 text-right font-mono text-sm text-dark-600">{pos.price_open.toFixed(5)}</td>
                            <td className="px-4 py-3 text-right font-mono text-sm text-dark-600">{pos.price_current.toFixed(5)}</td>
                            <td className="px-4 py-3 text-right font-mono text-sm font-semibold">
                              {pos.profit >= 0 ? (
                                <span className="text-primary-600">+${pos.profit.toFixed(2)}</span>
                              ) : (
                                <span className="text-danger-600">${pos.profit.toFixed(2)}</span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </div>

            {/* Pending Orders */}
            {orders.length > 0 && (
              <div className="card">
                <div className="card-header">
                  <h2 className="text-lg font-semibold text-dark-900">Pending Orders ({orders.length})</h2>
                </div>
                <div className="card-body p-0">
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead>
                        <tr className="border-b border-dark-200 bg-dark-50">
                          <th className="px-4 py-3 text-left text-xs font-semibold text-dark-500 uppercase tracking-wide">Symbol</th>
                          <th className="px-4 py-3 text-left text-xs font-semibold text-dark-500 uppercase tracking-wide">Type</th>
                          <th className="px-4 py-3 text-right text-xs font-semibold text-dark-500 uppercase tracking-wide">Volume</th>
                          <th className="px-4 py-3 text-right text-xs font-semibold text-dark-500 uppercase tracking-wide">Price</th>
                          <th className="px-4 py-3 text-right text-xs font-semibold text-dark-500 uppercase tracking-wide">SL</th>
                          <th className="px-4 py-3 text-right text-xs font-semibold text-dark-500 uppercase tracking-wide">TP</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-dark-100">
                        {orders.map((order) => (
                          <tr key={order.ticket} className="hover:bg-dark-50">
                            <td className="px-4 py-3 font-mono text-sm text-dark-900">{order.symbol}</td>
                            <td className="px-4 py-3 font-mono text-sm text-dark-600">Type {order.type}</td>
                            <td className="px-4 py-3 text-right font-mono text-sm text-dark-900">{order.volume.toFixed(2)}</td>
                            <td className="px-4 py-3 text-right font-mono text-sm text-dark-600">{order.price_open.toFixed(5)}</td>
                            <td className="px-4 py-3 text-right font-mono text-sm text-dark-600">{order.sl > 0 ? order.sl.toFixed(5) : '-'}</td>
                            <td className="px-4 py-3 text-right font-mono text-sm text-dark-600">{order.tp > 0 ? order.tp.toFixed(5) : '-'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}

            {/* Risk Summary */}
            <div className="card">
              <div className="card-header">
                <h2 className="text-lg font-semibold text-dark-900 flex items-center gap-2">
                  <AlertTriangle className="w-5 h-5 text-danger-600" />
                  Risk Summary
                </h2>
              </div>
              <div className="card-body space-y-3">
                {account && (
                  <>
                    <RiskBar
                      label="Daily Risk Used"
                      value={Math.abs(account.profit) / account.balance}
                      max={0.06}
                      color="danger"
                    />
                    <RiskBar
                      label="Margin Used"
                      value={account.margin / account.equity}
                      max={0.8}
                      color="warning"
                    />
                    <RiskBar
                      label="Open Positions"
                      value={positions.length}
                      max={5}
                      color="info"
                    />
                  </>
                )}
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

function StatCard({ label, value, icon, positive = true }: { label: string; value: string; icon: React.ReactNode; positive?: boolean }) {
  return (
    <div className="p-4 rounded-lg bg-dark-50">
      <div className="flex items-center gap-2 mb-1">
        <span className="text-dark-400">{icon}</span>
        <span className="text-xs text-dark-500">{label}</span>
      </div>
      <div className={`font-mono font-semibold ${positive ? 'text-dark-900' : 'text-danger-600'}`}>{value}</div>
    </div>
  );
}

function RiskBar({ label, value, max, color }: { label: string; value: number; max: number; color: 'danger' | 'warning' | 'info' }) {
  const percentage = Math.min((value / max) * 100, 100);
  const colors = {
    danger: 'bg-danger-500',
    warning: 'bg-yellow-500',
    info: 'bg-blue-500',
  };
  const bgColors = {
    danger: 'bg-danger-100',
    warning: 'bg-yellow-100',
    info: 'bg-blue-100',
  };
  const textColors = {
    danger: 'text-danger-700',
    warning: 'text-yellow-700',
    info: 'text-blue-700',
  };

  return (
    <div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-dark-600">{label}</span>
        <span className={textColors[color]} font-medium>{(percentage).toFixed(0)}%</span>
      </div>
      <div className="h-2 rounded-full bg-dark-100 overflow-hidden">
        <div
          className={`${colors[color]} h-full rounded-full transition-all duration-500`}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
}