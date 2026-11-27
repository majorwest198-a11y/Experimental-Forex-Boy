import { useEffect, useRef, useMemo } from 'react';
import { createChart, IChartApi, ISeriesApi, ChartType, Time } from 'lightweight-charts';
import type { MarketDataPoint, TradingSignal } from '../types';

interface ChartProps {
  data: MarketDataPoint[];
  symbol: string;
  timeframe: string;
  signal?: TradingSignal;
  height?: number;
  indicators?: {
    showMA?: boolean;
    showBB?: boolean;
    showRSI?: boolean;
    showMACD?: boolean;
  };
}

export function Chart({
  data,
  symbol,
  timeframe,
  signal,
  height = 500,
  indicators = { showMA: true, showBB: true, showRSI: false, showMACD: false },
}: ChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candleSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const maFastRef = useRef<ISeriesApi<'Line'> | null>(null);
  const maSlowRef = useRef<ISeriesApi<'Line'> | null>(null);
  const maTrendRef = useRef<ISeriesApi<'Line'> | null>(null);
  const bbUpperRef = useRef<ISeriesApi<'Line'> | null>(null);
  const bbLowerRef = useRef<ISeriesApi<'Line'> | null>(null);
  const signalMarkersRef = useRef<{ time: Time; position: 'aboveBar' | 'belowBar'; color: string; text: string }[]>([]);

  // Format data for lightweight-charts
  const chartData = useMemo(() => {
    return data.map((d) => ({
      time: d.time as Time,
      open: d.open,
      high: d.high,
      low: d.low,
      close: d.close,
    }));
  }, [data]);

  const maFastData = useMemo(() => {
    if (!indicators.showMA) return [];
    return data
      .filter((d) => d.ma_fast !== undefined)
      .map((d) => ({ time: d.time as Time, value: d.ma_fast! }));
  }, [data, indicators.showMA]);

  const maSlowData = useMemo(() => {
    if (!indicators.showMA) return [];
    return data
      .filter((d) => d.ma_slow !== undefined)
      .map((d) => ({ time: d.time as Time, value: d.ma_slow! }));
  }, [data, indicators.showMA]);

  const maTrendData = useMemo(() => {
    if (!indicators.showMA) return [];
    return data
      .filter((d) => d.ma_trend !== undefined)
      .map((d) => ({ time: d.time as Time, value: d.ma_trend! }));
  }, [data, indicators.showMA]);

  const bbUpperData = useMemo(() => {
    if (!indicators.showBB) return [];
    return data
      .filter((d) => d.bb_upper !== undefined)
      .map((d) => ({ time: d.time as Time, value: d.bb_upper! }));
  }, [data, indicators.showBB]);

  const bbLowerData = useMemo(() => {
    if (!indicators.showBB) return [];
    return data
      .filter((d) => d.bb_lower !== undefined)
      .map((d) => ({ time: d.time as Time, value: d.bb_lower! }));
  }, [data, indicators.showBB]);

  const signalMarkerData = useMemo(() => {
    if (!signal) return [];
    const entryTime = new Date(signal.timestamp).getTime() / 1000;
    return [{
      time: entryTime as Time,
      position: signal.type === 'buy' ? 'belowBar' : 'aboveBar',
      color: signal.type === 'buy' ? '#22c55e' : '#ef4444',
      shape: 'arrowUp' as const,
      text: `${signal.type.toUpperCase()} @ ${signal.entry.toFixed(5)}`,
    }];
  }, [signal]);

  // Initialize chart
  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      width: containerRef.current.clientWidth,
      height,
      layout: {
        background: { type: 'solid', color: '#ffffff' },
        textColor: '#1e293b',
        fontSize: 12,
        fontFamily: 'Inter, system-ui, sans-serif',
      },
      grid: {
        vertLines: { color: '#e2e8f0' },
        horzLines: { color: '#e2e8f0' },
      },
      crosshair: {
        mode: 1,
      },
      rightPriceScale: {
        borderColor: '#e2e8f0',
        scaleMargins: { top: 0.1, bottom: 0.1 },
      },
      timeScale: {
        borderColor: '#e2e8f0',
        timeVisible: true,
        secondsVisible: false,
      },
      handleScroll: { mouseWheel: true, pressedMouseMove: true },
      handleScale: { mouseWheel: true, pinch: true },
    });

    chartRef.current = chart;

    // Candlestick series
    const candleSeries = chart.addSeries(ChartType.Candlestick, {
      upColor: '#22c55e',
      downColor: '#ef4444',
      borderUpColor: '#16a34a',
      borderDownColor: '#dc2626',
      wickUpColor: '#22c55e',
      wickDownColor: '#ef4444',
      priceFormat: {
        type: 'price',
        precision: 5,
        minMove: 0.00001,
      },
    });
    candleSeriesRef.current = candleSeries;
    candleSeries.setData(chartData);

    // MA Fast (20 EMA)
    if (indicators.showMA) {
      const maFast = chart.addSeries(ChartType.Line, {
        color: '#3b82f6',
        lineWidth: 1.5,
        priceScaleId: '',
        title: 'MA 20',
      });
      maFastRef.current = maFast;
      maFast.setData(maFastData);

      const maSlow = chart.addSeries(ChartType.Line, {
        color: '#f59e0b',
        lineWidth: 1.5,
        priceScaleId: '',
        title: 'MA 50',
      });
      maSlowRef.current = maSlow;
      maSlow.setData(maSlowData);

      const maTrend = chart.addSeries(ChartType.Line, {
        color: '#8b5cf6',
        lineWidth: 1,
        lineStyle: 2, // dashed
        priceScaleId: '',
        title: 'MA 200',
      });
      maTrendRef.current = maTrend;
      maTrend.setData(maTrendData);
    }

    // Bollinger Bands
    if (indicators.showBB) {
      const bbUpper = chart.addSeries(ChartType.Line, {
        color: '#64748b',
        lineWidth: 1,
        lineStyle: 2,
        priceScaleId: '',
        title: 'BB Upper',
      });
      bbUpperRef.current = bbUpper;
      bbUpper.setData(bbUpperData);

      const bbLower = chart.addSeries(ChartType.Line, {
        color: '#64748b',
        lineWidth: 1,
        lineStyle: 2,
        priceScaleId: '',
        title: 'BB Lower',
      });
      bbLowerRef.current = bbLower;
      bbLower.setData(bbLowerData);
    }

    // Signal markers
    if (signalMarkerData.length > 0) {
      candleSeries.setMarkers(signalMarkerData);
    }

    // Handle resize
    const handleResize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      chart.remove();
      chartRef.current = null;
    };
  }, []); // Only run once on mount

  // Update data when it changes
  useEffect(() => {
    if (!chartRef.current) return;

    candleSeriesRef.current?.setData(chartData);
    if (indicators.showMA) {
      maFastRef.current?.setData(maFastData);
      maSlowRef.current?.setData(maSlowData);
      maTrendRef.current?.setData(maTrendData);
    }
    if (indicators.showBB) {
      bbUpperRef.current?.setData(bbUpperData);
      bbLowerRef.current?.setData(bbLowerData);
    }
    if (signalMarkerData.length > 0) {
      candleSeriesRef.current?.setMarkers(signalMarkerData);
    }
  }, [chartData, maFastData, maSlowData, maTrendData, bbUpperData, bbLowerData, signalMarkerData, indicators.showMA, indicators.showBB]);

  return <div ref={containerRef} className="w-full" style={{ height }} />;
}