import { useEffect, useState } from 'react';
import { Percent, RefreshCw, AlertCircle, TrendingDown, TrendingUp } from 'lucide-react';
import { apiService, EquityYieldResponse } from '../api/api';
import { MetricInfo } from './tooltips';

const PERIODS = ['5y', '10y', '20y', 'max'] as const;
type EquityYieldPeriod = typeof PERIODS[number];

interface EquityYieldSectionProps {
  defaultPeriod?: string;
}

function fmtB(x: number | null | undefined, digits = 0): string {
  if (x === null || x === undefined || Number.isNaN(x)) return 'N/A';
  return `$${x.toFixed(digits)}B`;
}

/**
 * Inline SVG line chart for the yield time series. Same approach as Buffett
 * indicator — stable across dev / preview / headless, smaller bundle than
 * Chart.js for one line.
 */
function YieldLineChart({ series, height = 200 }: { series: { date: string; yield_pct: number }[]; height?: number }) {
  if (series.length < 2) {
    return (
      <div className="flex items-center justify-center text-slate-500 text-sm" style={{ height }}>
        Not enough points to plot
      </div>
    );
  }
  const padding = { left: 48, right: 12, top: 12, bottom: 28 };
  const innerW = 800 - padding.left - padding.right;
  const innerH = height - padding.top - padding.bottom;
  const w = 800;

  // yield series ranges typically 4-14% over the long run; use full data range for y bounds
  const yMin = Math.min(...series.map(p => p.yield_pct));
  const yMax = Math.max(...series.map(p => p.yield_pct));
  const yPad = (yMax - yMin) * 0.08 || 1;
  const yLow = Math.max(0, yMin - yPad);
  const yHigh = yMax + yPad;
  const yScale = (v: number) => padding.top + (1 - (v - yLow) / (yHigh - yLow)) * innerH;
  const xScale = (i: number) => padding.left + (i / (series.length - 1)) * innerW;

  const path = series
    .map((p, i) => `${i === 0 ? 'M' : 'L'}${xScale(i).toFixed(1)},${yScale(p.yield_pct).toFixed(2)}`)
    .join(' ');

  const xTickCount = 6;
  const xTickStep = Math.max(1, Math.floor(series.length / xTickCount));
  const yTicks = 5;

  return (
    <svg viewBox={`0 0 ${w} ${height}`} preserveAspectRatio="none" className="w-full" style={{ maxHeight: height }}>
      {/* Y grid + labels */}
      {Array.from({ length: yTicks + 1 }, (_, i) => {
        const v = yLow + (i / yTicks) * (yHigh - yLow);
        const y = yScale(v);
        return (
          <g key={i}>
            <line x1={padding.left} x2={w - padding.right} y1={y} y2={y} stroke="#1e293b" strokeWidth="0.5" />
            <text
              x={padding.left - 6} y={y + 3}
              fill="#64748b" fontSize="10" textAnchor="end" fontFamily="monospace"
            >
              {v.toFixed(1)}%
            </text>
          </g>
        );
      })}

      {/* X labels (sparse) */}
      {series.map((p, i) =>
        i % xTickStep === 0 ? (
          <text
            key={`xl-${i}`}
            x={xScale(i)} y={height - padding.bottom + 14}
            fill="#64748b" fontSize="9" textAnchor="middle" fontFamily="monospace"
          >
            {p.date.slice(2, 10)}
          </text>
        ) : null
      )}

      {/* Yield line */}
      <path d={path} fill="none" stroke="#10b981" strokeWidth="1.6" strokeLinejoin="round" />

      {/* Last-point marker */}
      <circle
        cx={xScale(series.length - 1)}
        cy={yScale(series[series.length - 1].yield_pct)}
        r="3.5" fill="#34d399" stroke="#047857" strokeWidth="1.5"
      />
    </svg>
  );
}

/**
 * Phase 14 / Session 36 — Equity Earnings Yield.
 *
 * Real Corporate Profits (SAAR) / Equity Market Cap, with implicit trailing
 * P/E. Same FRED series pairing as the Buffett Indicator (NCBEILQ027S) but
 * with a rational profit denominator instead of GDP. Higher yield = cheaper
 * market; lower yield = more expensive.
 */
export default function EquityYieldSection({
  defaultPeriod = '20y',
}: EquityYieldSectionProps) {
  const [period, setPeriod] = useState<EquityYieldPeriod>(
    PERIODS.includes(defaultPeriod as EquityYieldPeriod) ? (defaultPeriod as EquityYieldPeriod) : '20y',
  );
  const [data, setData] = useState<EquityYieldResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    apiService
      .getEquityYield(period)
      .then((d) => setData(d))
      .catch((e) => setError(e?.response?.data?.detail || e?.message || 'Failed to load equity yield'))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ },
    [period]);

  const latest = data?.latest;
  const hist = data?.history_summary;

  // Determine badge color from regime
  const regimeColorClass =
    data?.regime.color === 'emerald' ? 'bg-emerald-900/30 border-emerald-700/50' :
    data?.regime.color === 'red'     ? 'bg-red-900/30 border-red-700/50' :
    data?.regime.color === 'orange'  ? 'bg-orange-900/30 border-orange-700/50' :
    data?.regime.color === 'yellow'  ? 'bg-yellow-900/30 border-yellow-700/50' :
                                       'bg-cyan-900/30 border-cyan-700/50';

  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden" data-test="equity-yield-section">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-700 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Percent className="w-5 h-5 text-emerald-400" />
          <div>
            <h3 className="font-semibold inline-flex items-center gap-1">
              Equity Earnings Yield
              <MetricInfo metric="equity_yield" idSuffix="ey" />
            </h3>
            <p className="text-xs text-slate-400">
              Real Corporate Profits / Equity Market Cap — FRED quarterly (1947+)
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

      {/* Period pills */}
      <div className="px-4 py-3 border-b border-slate-700 flex items-center gap-2">
        <span className="text-xs text-slate-400 mr-2">Period:</span>
        <div className="inline-flex rounded border border-slate-700 overflow-hidden">
          {PERIODS.map(p => (
            <button
              key={p}
              onClick={() => setPeriod(p)}
              className={`px-2.5 py-1 text-xs ${
                period === p
                  ? 'bg-emerald-600 text-white'
                  : 'bg-slate-900 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {p}
            </button>
          ))}
        </div>
      </div>

      {/* Body */}
      {loading && (
        <div className="p-8 text-center text-slate-400">
          Loading FRED data…
        </div>
      )}

      {error && (
        <div className="p-6 flex items-center gap-2 text-red-400">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span className="text-sm">{typeof error === 'string' ? error : 'Failed to load'}</span>
        </div>
      )}

      {!loading && !error && data && latest && (
        <div className="p-4 grid grid-cols-1 md:grid-cols-[1fr,260px] gap-4">
          {/* Chart */}
          <div className="bg-slate-900/40 rounded border border-slate-700/50 p-3" data-test="equity-yield-chart">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs text-slate-400 uppercase tracking-wide">Earnings yield over time</span>
              <span className="text-[10px] text-slate-500 font-mono">{data.data_points} quarters</span>
            </div>
            <YieldLineChart series={data.series} />
            <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500 font-mono">
              <span>{data.series[0]?.date}</span>
              <span>window {data.window_period}</span>
              <span>{data.as_of}</span>
            </div>
          </div>

          {/* Side panel */}
          <div className="flex flex-col gap-3">
            {/* Yield + P/E dual stat */}
            <div className={`rounded-lg border p-4 ${regimeColorClass}`}>
              <div className="flex items-center justify-between">
                <span className="text-xs uppercase tracking-wide text-slate-200">Yield / implicit P/E</span>
                {latest.yield_pct > 6 ? <TrendingUp className="w-5 h-5 text-emerald-300" /> :
                 latest.yield_pct < 3 ? <TrendingDown className="w-5 h-5 text-red-300" /> :
                 <Percent className="w-5 h-5 text-cyan-300" />}
              </div>
              <div className="mt-1 font-mono text-3xl font-bold text-slate-100">
                {latest.yield_pct.toFixed(2)}%
              </div>
              <div className="text-xs text-slate-200/80 mt-1">
                ≈ trailing P/E of {latest.pe_proxy.toFixed(1)}x
              </div>
              <div className="mt-2 text-xs text-slate-100/90">
                {data.regime.label}
              </div>
            </div>

            {/* Stats grid */}
            <div className="grid grid-cols-2 gap-2 text-xs">
              <Stat label="Min yield" value={hist ? `${hist.min.toFixed(2)}%` : '—'} />
              <Stat label="Max yield" value={hist ? `${hist.max.toFixed(2)}%` : '—'} />
              <Stat label="Mean yield" value={hist ? `${hist.mean.toFixed(2)}%` : '—'} />
              <Stat label="Percentile" value={`${data.percentile_rank.toFixed(0)}th`} />
              <Stat label="Mkt cap" value={fmtB(latest.equity_mcap_usd_b)} mono={false} />
              <Stat label="Annual profits" value={fmtB(latest.annualized_profits_b)} mono={false} />
            </div>

            {/* Companion note: paired with Buffett */}
            <div className="rounded border border-slate-700 bg-slate-900/40 p-3 text-[11px] text-slate-300 leading-relaxed">
              <strong className="text-slate-200">Companion to the Buffett Indicator.</strong>
              {' '}Both answer "how expensive is the US stock market?" The Buffett
              Indicator (above) uses GDP as the denominator (economic capacity);
              the Equity Yield uses real corporate profits (rational earnings
              anchor). When both flag the same regime, the signal is strong;
              when they diverge, follow the dollar-weighted metric (Buffett).
            </div>
          </div>
        </div>
      )}

      {/* Methodology footer */}
      {!loading && !error && data && (
        <div className="px-4 py-2 border-t border-slate-700 text-[10px] text-slate-500 leading-snug">
          <strong>Methodology:</strong> {data.methodology}
        </div>
      )}
    </div>
  );
}

function Stat({ label, value, mono = true }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="rounded border border-slate-700 bg-slate-900/40 px-2 py-1.5">
      <div className="text-[10px] text-slate-500 uppercase tracking-wide">{label}</div>
      <div className={`text-sm text-slate-200 ${mono ? 'font-mono' : ''}`}>{value}</div>
    </div>
  );
}
