import { Signal, AlertTriangle, Target, TrendingUp, TrendingDown } from 'lucide-react';
import type { TradingSignal } from '../types';

interface SignalCardProps {
  signal: TradingSignal;
  compact?: boolean;
}

export function SignalCard({ signal, compact = false }: SignalCardProps) {
  const isBuy = signal.type === 'buy';
  const bgColor = isBuy ? 'bg-primary-50 border-primary-200' : 'bg-danger-50 border-danger-200';
  const textColor = isBuy ? 'text-primary-800' : 'text-danger-800';
  const iconColor = isBuy ? 'text-primary-600' : 'text-danger-600';

  const strengthColors: Record<string, string> = {
    WEAK: 'bg-gray-100 text-gray-700',
    MODERATE: 'bg-blue-100 text-blue-700',
    STRONG: 'bg-primary-100 text-primary-700',
    VERY_STRONG: 'bg-purple-100 text-purple-700',
  };

  if (compact) {
    return (
      <div className={`flex items-center gap-3 p-3 rounded-lg border ${bgColor}`}>
        <div className={`flex items-center gap-2 ${iconColor}`}>
          <Signal className="w-5 h-5" />
          <span className="font-semibold text-sm">{signal.symbol}</span>
          <span className={`px-2 py-0.5 rounded text-xs font-medium ${strengthColors[signal.strength]}`}>
            {signal.strength}
          </span>
        </div>
        <div className="flex-1 flex items-center justify-end gap-4 text-sm">
          <div className="text-right">
            <div className={`font-mono font-semibold ${textColor}`}>
              {isBuy ? 'BUY' : 'SELL'}
            </div>
            <div className="text-xs text-dark-500">Entry: {signal.entry.toFixed(5)}</div>
          </div>
          <div className="text-right">
            <div className="text-xs text-dark-500">SL: {signal.sl.toFixed(5)}</div>
            <div className="text-xs text-dark-500">TP: {signal.tp.toFixed(5)}</div>
          </div>
          <div className="text-right">
            <div className="text-xs text-dark-500">R:R</div>
            <div className="font-mono font-semibold">{signal.risk_reward.toFixed(1)}</div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className={`card overflow-hidden ${bgColor}`}>
      <div className="card-header flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className={`p-2 rounded-lg ${iconColor} bg-opacity-10`}>
            <Signal className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-dark-900">{signal.symbol} <span className="font-normal text-dark-500">{signal.timeframe}</span></h3>
            <div className="flex items-center gap-2 mt-1">
              <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full font-semibold ${isBuy ? 'bg-primary-100 text-primary-700' : 'bg-danger-100 text-danger-700'}`}>
                {isBuy ? (
                  <>
                    <TrendingUp className="w-4 h-4" /> BUY
                  </>
                ) : (
                  <>
                    <TrendingDown className="w-4 h-4" /> SELL
                  </>
                )}
              </span>
              <span className={`px-2 py-1 rounded-full text-xs font-medium ${strengthColors[signal.strength]}`}>
                {signal.strength}
              </span>
              <span className="px-2 py-1 rounded-full text-xs font-medium bg-dark-100 text-dark-700">
                Score: {signal.confluence_score}/7
              </span>
            </div>
          </div>
        </div>
        <div className="text-right text-sm text-dark-500">
          <div>Updated</div>
          <div className="font-mono">{new Date(signal.timestamp).toLocaleTimeString()}</div>
        </div>
      </div>

      <div className="card-body">
        {/* Main Levels */}
        <div className="grid grid-cols-3 gap-4 mb-6">
          <div className="p-4 rounded-lg bg-dark-50">
            <div className="text-xs text-dark-500 uppercase tracking-wide">Entry</div>
            <div className={`font-mono text-2xl font-bold ${textColor}`}>{signal.entry.toFixed(5)}</div>
          </div>
          <div className="p-4 rounded-lg bg-danger-50">
            <div className="text-xs text-dark-500 uppercase tracking-wide flex items-center gap-1">
              <AlertTriangle className="w-3 h-3" /> Stop Loss
            </div>
            <div className="font-mono text-2xl font-bold text-danger-700">{signal.sl.toFixed(5)}</div>
            <div className="text-xs text-danger-600 mt-1">
              {isBuy
                ? `${((signal.entry - signal.sl) / signal.entry * 100).toFixed(2)}% below`
                : `${((signal.sl - signal.entry) / signal.entry * 100).toFixed(2)}% above`}
            </div>
          </div>
          <div className="p-4 rounded-lg bg-primary-50">
            <div className="text-xs text-dark-500 uppercase tracking-wide flex items-center gap-1">
              <Target className="w-3 h-3" /> Take Profit
            </div>
            <div className="font-mono text-2xl font-bold text-primary-700">{signal.tp.toFixed(5)}</div>
            <div className="text-xs text-primary-600 mt-1">
              {isBuy
                ? `${((signal.tp - signal.entry) / signal.entry * 100).toFixed(2)}% above`
                : `${((signal.entry - signal.tp) / signal.entry * 100).toFixed(2)}% below`}
            </div>
          </div>
        </div>

        {/* Risk Metrics */}
        <div className="grid grid-cols-4 gap-4 mb-6 p-4 rounded-lg bg-dark-50">
          <div className="text-center">
            <div className="text-xs text-dark-500 uppercase tracking-wide">Risk:Reward</div>
            <div className="font-mono text-xl font-bold text-dark-900">1:{signal.risk_reward.toFixed(1)}</div>
          </div>
          <div className="text-center">
            <div className="text-xs text-dark-500 uppercase tracking-wide">ATR</div>
            <div className="font-mono text-xl font-bold text-dark-900">{signal.atr.toFixed(5)}</div>
          </div>
          <div className="text-center">
            <div className="text-xs text-dark-500 uppercase tracking-wide">Risk %</div>
            <div className="font-mono text-xl font-bold text-dark-900">{(signal.risk_pct * 100).toFixed(1)}%</div>
          </div>
          <div className="text-center">
            <div className="text-xs text-dark-500 uppercase tracking-wide">Position Size</div>
            <div className="font-mono text-xl font-bold text-dark-900">{signal.position_size.toFixed(2)} lots</div>
          </div>
        </div>

        {/* Conditions Met */}
        <div>
          <div className="text-xs text-dark-500 uppercase tracking-wide mb-3">Conditions Met</div>
          <div className="flex flex-wrap gap-2">
            {signal.conditions.map((condition, i) => (
              <span key={i} className="px-3 py-1 rounded-full text-xs font-medium bg-dark-100 text-dark-700 border border-dark-200">
                {condition.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase())}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}