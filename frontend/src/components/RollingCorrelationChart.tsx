import { useEffect, useMemo, useState } from 'react';
import {
  Activity, RefreshCw, AlertCircle, ArrowUpRight, ArrowDownRight, Minus, GitCompare,
} from 'lucide-react';
import {
  apiService,
  RollingCorrelationResponse,
  RollingCorrelationPoint,
} from '../api/api';
import { MetricInfo } from './tooltips';

const WINDOWS = [30, 60, 90, 180] as const;
type WindowDays = typeof WINDOWS[number];

const PERIODS = ['1y', '2y', '5y', 'max'] as const;
type ChartPeriod = typeof PERIODS[number];

interface RollingCorrelationChartProps {
  /** Symbols the user has selected in the global asset picker. */
  availableSymbols: string[];
  /** Default period from the global selector (matches Compare tab). */
  defaultPeriod: string;
}

function fmtSym(s: string): string {
  return s.replace('-USD', '').replace('=X', '').slice(0, 8);
}

/**
 * Map ρ ∈ [-1, 1] to a Tailwind text/background pair.
 * Mirrors the color scale used by CorrelationMatrix so the two views feel consistent.
 */
function corrStyle(v: number | null): { bg: string; text: string; bar: string } {
  if (v === null || Number.isNaN(v)) {
    return { bg: 'bg-slate-700', text: 'text-slate-400', bar: 'bg-slate-500' };
  }
  const a = Math.abs(v);
  if (v >= 0) {
    if (a >= 0.85) return { bg: 'bg-emerald-600', text: 'text-emerald-100', bar: 'bg-emerald-400' };
    if (a >= 0.6)  return { bg: 'bg-emerald-500', text: 'text-emerald-50',  bar: 'bg-emerald-400' };
    if (a >= 0.4)  return { bg: 'bg-emerald-400', text: 'text-slate-900',   bar: 'bg-emerald-300' };
    if (a >= 0.2)  return { bg: 'bg-emerald-300/60', text: 'text-emerald-50', bar: 'bg-emerald-300' };
                   return { bg: 'bg-slate-600',     text: 'text-slate-200',   bar: 'bg-slate-400' };
  }
  if (a >= 0.85) return { bg: 'bg-red-600',       text: 'text-red-50',     bar: 'bg-red-400' };
  if (a >= 0.6)  return { bg: 'bg-red-500',       text: 'text-red-50',     bar: 'bg-red-400' };
  if (a >= 0.4)  return { bg: 'bg-red-400',       text: 'text-slate-900',  bar: 'bg-red-300' };
  if (a >= 0.2)  return { bg: 'bg-red-300/60',    text: 'text-red-50',     bar: 'bg-red-300' };
                 return { bg: 'bg-slate-600',     text: 'text-slate-200',  bar: 'bg-slate-400' };
}

/**
 * Inline-SVG line chart for rolling correlation. Same rendering approach we
 * use elsewhere (CyclesCrossCorrelationSection) — Chart.js + StrictMode +
 * headless Edge was flaky in sessions 27-30, so we draw the path manually.
 */
function CorrelationLineChart({ series, height = 200 }: { series: RollingCorrelationPoint[]; height?: number }) {
  if (series.length < 2) {
    return (
      <div className="flex items-center justify-center text-slate-500 text-sm" style={{ height }}>
        Not enough points to plot
      </div>
    );
  }

  const padding = { left: 44, right: 12, top: 12, bottom: 28 };
  const innerW = 800 - padding.left - padding.right;
  const innerH = height - padding.top - padding.bottom;
  const w = 800;

  const xMax = series.length - 1;
  const xScale = (i: number) => padding.left + (i / xMax) * innerW;
  const yScale = (v: number) => padding.top + (1 - (v + 1) / 2) * innerH; // v in [-1,1] → y

  // Build path
  const path = series
    .map((p, i) => `${i === 0 ? 'M' : 'L'}${xScale(i).toFixed(1)},${yScale(p.value).toFixed(2)}`)
    .join(' ');

  // Y-axis ticks at -1, -0.5, 0, 0.5, 1
  const yTicks = [-1, -0.5, 0, 0.5, 1];
  // X-axis ticks: ~6 evenly spaced
  const xTickCount = 6;
  const xTickStep = Math.max(1, Math.floor(series.length / xTickCount));

  return (
    <svg viewBox={`0 0 ${w} ${height}`} preserveAspectRatio="none" className="w-full" style={{ maxHeight: height }}>
      {/* Zero baseline */}
      <line
        x1={padding.left} x2={w - padding.right}
        y1={yScale(0)}   y2={yScale(0)}
        stroke="#475569" strokeWidth="1" strokeDasharray="4 3"
      />

      {/* Y grid + labels */}
      {yTicks.map(t => (
        <g key={t}>
          <line
            x1={padding.left} x2={w - padding.right}
            y1={yScale(t)} y2={yScale(t)}
            stroke="#1e293b" strokeWidth="0.5"
          />
          <text
            x={padding.left - 6} y={yScale(t) + 3}
            fill="#64748b" fontSize="10" textAnchor="end" fontFamily="monospace"
          >
            {t > 0 ? '+' : ''}{t.toFixed(1)}
          </text>
        </g>
      ))}

      {/* X labels */}
      {series.map((p, i) =>
        i % xTickStep === 0 ? (
          <text
            key={`xl-${i}`}
            x={xScale(i)} y={height - padding.bottom + 14}
            fill="#64748b" fontSize="9" textAnchor="middle" fontFamily="monospace"
          >
            {p.date.slice(2)}
          </text>
        ) : null
      )}

      {/* Series path */}
      <path d={path} fill="none" stroke="#06b6d4" strokeWidth="1.6" strokeLinejoin="round" />

      {/* Last-point marker */}
      <circle
        cx={xScale(series.length - 1)}
        cy={yScale(series[series.length - 1].value)}
        r="3.5" fill="#22d3ee" stroke="#0e7490" strokeWidth="1.5"
      />
    </svg>
  );
}

export default function RollingCorrelationChart({
  availableSymbols, defaultPeriod,
}: RollingCorrelationChartProps) {
  const [symbolA, setSymbolA] = useState<string>(availableSymbols[0] ?? 'BTC-USD');
  const [symbolB, setSymbolB] = useState<string>(availableSymbols[1] ?? 'SPY');
  const [window, setWindow] = useState<WindowDays>(30);
  const [period, setPeriod] = useState<ChartPeriod>(
    PERIODS.includes(defaultPeriod as ChartPeriod) ? (defaultPeriod as ChartPeriod) : '2y',
  );
  const [data, setData] = useState<RollingCorrelationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    if (!symbolA || !symbolB || symbolA === symbolB) return;
    setLoading(true);
    setError(null);
    apiService.getRollingCorrelation(symbolA, symbolB, period, window)
      .then(setData)
      .catch((e) => {
        setError(e?.response?.data?.detail || e?.message || 'Failed to load rolling correlation');
        setData(null);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ },
    [symbolA, symbolB, period, window]);

  // Keep selected symbols in sync with the global picker (only when user hasn't
  // touched them locally — first two entries of availableSymbols).
  useEffect(() => {
    if (availableSymbols.length >= 2) {
      if (!availableSymbols.includes(symbolA)) setSymbolA(availableSymbols[0]);
      if (!availableSymbols.includes(symbolB)) setSymbolB(availableSymbols[1]);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [availableSymbols.join(',')]);

  const cur = data?.summary.current ?? null;
  const curStyle = useMemo(() => corrStyle(cur), [cur]);
  const CurIcon = cur === null ? Minus : cur >= 0.4 ? ArrowUpRight : cur <= -0.4 ? ArrowDownRight : Minus;

  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden" data-test="rolling-correlation-section">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-700 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <GitCompare className="w-5 h-5 text-cyan-400" />
          <div>
            <h3 className="font-semibold inline-flex items-center gap-1">
              Rolling Correlation
              <MetricInfo metric="rolling_correlation" idSuffix="rolling" />
            </h3>
            <p className="text-xs text-slate-400">
              Pearson ρ on daily returns over a sliding window
            </p>
          </div>
        </div>
        <button
          onClick={load}
          disabled={loading}
          className="p-1.5 rounded hover:bg-slate-700 text-slate-400 hover:text-slate-200 disabled:opacity-40"
          title="Refresh"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* Controls */}
      <div className="px-4 py-3 border-b border-slate-700 flex flex-wrap gap-4 items-center">
        {/* Pair */}
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-400">Pair:</span>
          <select
            value={symbolA}
            onChange={(e) => setSymbolA(e.target.value)}
            className="bg-slate-900 border border-slate-700 text-slate-200 text-xs rounded px-2 py-1 focus:outline-none focus:border-cyan-500"
          >
            {availableSymbols.map(s => <option key={s} value={s}>{fmtSym(s)}</option>)}
          </select>
          <span className="text-slate-500 text-xs">↔</span>
          <select
            value={symbolB}
            onChange={(e) => setSymbolB(e.target.value)}
            className="bg-slate-900 border border-slate-700 text-slate-200 text-xs rounded px-2 py-1 focus:outline-none focus:border-cyan-500"
          >
            {availableSymbols.map(s => <option key={s} value={s}>{fmtSym(s)}</option>)}
          </select>
        </div>

        {/* Window pills */}
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-400">Window:</span>
          <div className="inline-flex rounded border border-slate-700 overflow-hidden">
            {WINDOWS.map(w => (
              <button
                key={w}
                onClick={() => setWindow(w)}
                className={`px-2.5 py-1 text-xs font-mono ${
                  window === w
                    ? 'bg-cyan-600 text-white'
                    : 'bg-slate-900 text-slate-300 hover:bg-slate-700'
                }`}
              >
                {w}d
              </button>
            ))}
          </div>
        </div>

        {/* Period pills */}
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-400">Period:</span>
          <div className="inline-flex rounded border border-slate-700 overflow-hidden">
            {PERIODS.map(p => (
              <button
                key={p}
                onClick={() => setPeriod(p)}
                className={`px-2.5 py-1 text-xs ${
                  period === p
                    ? 'bg-cyan-600 text-white'
                    : 'bg-slate-900 text-slate-300 hover:bg-slate-700'
                }`}
              >
                {p}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Body */}
      {loading && (
        <div className="p-8 flex items-center justify-center text-slate-400">
          <Activity className="w-5 h-5 text-cyan-500 animate-spin mr-2" />
          Computing rolling correlation…
        </div>
      )}

      {error && (
        <div className="p-6 flex items-center gap-2 text-red-400">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span className="text-sm">{error}</span>
        </div>
      )}

      {!loading && !error && data && (
        <div className="p-4 grid grid-cols-1 md:grid-cols-[1fr,260px] gap-4">
          {/* Chart */}
          <div className="bg-slate-900/40 rounded border border-slate-700/50 p-3" data-test="rolling-correlation-chart">
            <CorrelationLineChart series={data.series} />
            <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500 font-mono">
              <span>{data.start_date}</span>
              <span>{data.data_points} pts · window {data.window}d</span>
              <span>{data.end_date}</span>
            </div>
          </div>

          {/* Side panel: current value + summary + interpretation */}
          <div className="flex flex-col gap-3">
            {/* Current value badge */}
            <div className={`rounded-lg border border-slate-700 p-4 ${curStyle.bg}`}>
              <div className="flex items-center justify-between">
                <span className="text-xs text-slate-200/80 uppercase tracking-wide">Current ρ</span>
                <CurIcon className={`w-5 h-5 ${curStyle.text}`} />
              </div>
              <div className={`mt-1 font-mono text-3xl font-bold ${curStyle.text}`}>
                {cur !== null ? `${cur >= 0 ? '+' : ''}${cur.toFixed(2)}` : '—'}
              </div>
              <div className={`mt-1 text-xs ${curStyle.text}`}>
                {data.interpretation.category}
              </div>
            </div>

            {/* Stats grid */}
            <div className="grid grid-cols-2 gap-2 text-xs">
              <Stat label="Min"     value={data.summary.min} />
              <Stat label="Max"     value={data.summary.max} />
              <Stat label="Mean"    value={data.summary.mean} />
              <Stat label="Std"     value={data.summary.std} mono={false} />
              <Stat label="Regime Δ" value={data.summary.regime_changes} mono={false} />
              <Stat label="Points"  value={data.data_points} mono={false} />
            </div>

            {/* Interpretation text */}
            <div className="rounded border border-slate-700 bg-slate-900/40 p-3 text-xs text-slate-300 leading-relaxed">
              {data.interpretation.description}
            </div>

            {data.summary.regime_changes >= 3 && (
              <div className="rounded border border-amber-700/50 bg-amber-900/20 p-3 text-xs text-amber-200">
                <strong>{data.summary.regime_changes} sign changes</strong> over the period —
                these two assets have been shifting between positive and negative co-movement,
                a classic regime-change fingerprint.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function Stat({ label, value, mono = true }: { label: string; value: number; mono?: boolean }) {
  const formatted = typeof value === 'number'
    ? (Number.isInteger(value) ? value.toString() : value.toFixed(3))
    : '—';
  return (
    <div className="rounded border border-slate-700 bg-slate-900/40 px-2 py-1.5">
      <div className="text-[10px] text-slate-500 uppercase tracking-wide">{label}</div>
      <div className={`text-sm text-slate-200 ${mono ? 'font-mono' : ''}`}>
        {typeof value === 'number' && Math.abs(value) >= 0 && Math.abs(value) <= 1 && !Number.isInteger(value)
          ? `${value >= 0 ? '+' : ''}${value.toFixed(3)}`
          : formatted}
      </div>
    </div>
  );
}