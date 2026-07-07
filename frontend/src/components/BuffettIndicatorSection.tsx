import { useEffect, useMemo, useState } from 'react';
import {
  TrendingUp,
  TrendingDown,
  Activity,
  AlertTriangle,
  Info,
} from 'lucide-react';
import {
  apiService,
  BuffettIndicatorResponse,
} from '../api/api';

const REGIME_ICON: Record<string, any> = {
  emerald:   TrendingDown,
  cyan:      Activity,
  yellow:    TrendingUp,
  orange:    AlertTriangle,
  red:       AlertTriangle,
  slate:     Info,
};

const REGIME_COLOURS: Record<string, string> = {
  emerald: '#34d399',
  cyan:    '#22d3ee',
  yellow:  '#facc15',
  orange:  '#fb923c',
  red:     '#f87171',
  slate:   '#94a3b8',
};

const PERIOD_OPTIONS = [
  { value: '5y',  label: '5y' },
  { value: '10y', label: '10y' },
  { value: '20y', label: '20y' },
  { value: 'max', label: 'since 1945' },
];

const LOOKBACK_HUMAN: Record<string, number> = {
  '5y':  5,
  '10y': 10,
  '20y': 20,
  'max': 80,
};

function fmtPct(x: number | null | undefined, digits = 2): string {
  if (x === null || x === undefined || Number.isNaN(x)) return 'N/A';
  return `${x.toFixed(digits)}%`;
}
function fmtT(x: number | null | undefined, digits = 1): string {
  if (x === null || x === undefined || Number.isNaN(x)) return 'N/A';
  return `$${x.toFixed(digits)}T`;
}
function fmtB(x: number | null | undefined, digits = 0): string {
  if (x === null || x === undefined || Number.isNaN(x)) return 'N/A';
  return `$${x.toFixed(digits)}B`;
}

interface BuffettIndicatorSectionProps {
  defaultPeriod?: string;
}

/**
 * Phase 11 — Buffett Indicator (US stock market valuation).
 *
 * Numerator: FRED NCBEILQ027S (Nonfinancial Corporate Business; Corporate
 * Equities; Liability, Level, USD millions → converted to billions).
 * Denominator: FRED GDP (Real GDP, USD billions). Quarterly inner-joined,
 * expressed as percentage.
 *
 * Visualisation uses inline SVG (no Chart.js) for stability in dev /
 * preview / headless captures.  We intentionally keep the JSX compact so
 * the component renders in any environment that React serves.
 */
export default function BuffettIndicatorSection({
  defaultPeriod = '20y',
}: BuffettIndicatorSectionProps) {
  const [period, setPeriod] = useState(defaultPeriod);
  const [data, setData] = useState<BuffettIndicatorResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    apiService
      .getBuffettIndicator(period)
      .then((d) => {
        if (cancelled) return;
        setData(d);
        if (d.error) setError(d.error);
      })
      .catch((e) => {
        if (cancelled) return;
        setError(e?.response?.data?.detail || e?.message || 'Buffett indicator request failed');
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [period]);

  // KPI summary derived from data; memoised before conditional returns
  const kpi = useMemo(() => {
    if (!data) return null;
    const pct = data.latest.buffett_pct;
    return {
      pct,
      tier: pct >= 200 ? 'red' : pct >= 150 ? 'orange' : pct >= 125 ? 'yellow' : pct >= 75 ? 'cyan' : 'emerald',
      mcap_t: data.latest.equity_mcap_usd_b / 1000,
      gdp_t: data.latest.gdp_usd_b / 1000,
      pct_rank: data.percentile_rank,
      pct_color: data.regime.color,
      regime_label: data.regime.label,
      regime_category: data.regime.category,
    };
  }, [data]);

  if (loading && !data) {
    return (
      <div
        data-test="buffett-loading"
        className="bg-slate-800 rounded-lg border border-slate-700 p-6 text-slate-400 text-sm"
      >
        Loading Buffett Indicator…
      </div>
    );
  }
  if (error && !data) {
    return (
      <div className="bg-slate-800 rounded-lg border border-red-700/50 p-6 text-red-300 text-sm flex items-start gap-2">
        <AlertTriangle className="w-5 h-5 flex-shrink-0 mt-0.5" />
        <div>{error}</div>
      </div>
    );
  }
  if (!data || !kpi) return null;

  const RegimeIcon = REGIME_ICON[data.regime.color] || Activity;
  const isExtreme = data.regime.category === 'extreme_overvalued';
  const isBubble =
    isExtreme ||
    data.regime.category === 'significantly_overvalued' ||
    data.regime.category === 'modestly_overvalued';

  const pct = data.latest.buffett_pct;
  const minPct = data.history_summary.min;
  const maxPct = data.history_summary.max;
  const rangePosPct =
    maxPct - minPct > 0
      ? Math.max(0, Math.min(100, ((pct - minPct) / (maxPct - minPct)) * 100))
      : 50;

  // Distribution-bar segments for the "current reading within window range"
  // visual.  Tailwind JIT can't see dynamic class names like `bg-${colour}-400`,
  // so we precompute the full class string and inject via inline style only.
  const distSegs = data.regime_thresholds
    .filter((t) => t.max_pct > minPct && t.min_pct < maxPct)
    .map((t) => {
      const denom = (data.history_summary.max - data.history_summary.min) || 1;
      const lo = Math.max(0, Math.min(100, ((t.min_pct - data.history_summary.min) / denom) * 100));
      const hi = Math.max(0, Math.min(100, ((Math.min(t.max_pct, data.history_summary.max) - data.history_summary.min) / denom) * 100));
      const colour = REGIME_COLOURS[t.color] || REGIME_COLOURS.slate;
      return {
        leftPct: lo,
        widthPct: Math.max(0, hi - lo),
        colour,
        title: `${t.category} (${t.min_pct}-${t.max_pct === Infinity ? '\u221E' : t.max_pct}%)`,
      };
    });

  // SVG line chart geometry
  const W = 1000;
  const H = 260;
  const PAD = { top: 24, right: 80, bottom: 32, left: 56 };
  const Wp = W - PAD.left - PAD.right;
  const Hp = H - PAD.top - PAD.bottom;
  const ys = data.series.map((p) => p.buffett_pct);
  const minY = Math.min(...ys, 0);
  const maxY = Math.max(...ys, 100);
  const xFor = (i: number) => PAD.left + (Wp * i) / Math.max(1, data.series.length - 1);
  const yFor = (v: number) => {
    const r = (v - minY) / Math.max(0.001, maxY - minY);
    return PAD.top + Hp * (1 - Math.max(0, Math.min(1, r)));
  };
  const lineD = data.series
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${xFor(i).toFixed(1)} ${yFor(p.buffett_pct).toFixed(1)}`)
    .join(' ');
  const lastIdx = data.series.length - 1;
  const lastPoint = data.series[lastIdx];
  const gridLines: number[] = [];
  for (let v = Math.ceil(minY / 25) * 25; v <= Math.floor(maxY / 25) * 25; v += 25) {
    gridLines.push(v);
  }
  const tickStep = Math.max(1, Math.ceil(data.series.length / 8));
  const xTicks = data.series
    .map((p, i) => ({ p, i }))
    .filter(({ i }) => i % tickStep === 0);

  return (
    <div
      data-test="buffett-indicator-section"
      className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden"
    >
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-700 flex items-center justify-between flex-wrap gap-2">
        <div className="flex items-center gap-3">
          <TrendingUp className={`w-5 h-5 ${isBubble ? 'text-red-400' : 'text-emerald-400'}`} />
          <div>
            <h3 className="font-semibold inline-flex items-center gap-1" data-test="buffett-h3">
              Buffett Indicator — US stock market valuation
              <span className="ml-1 px-2 py-0.5 text-[10px] rounded font-medium bg-cyan-500/10 border border-cyan-500/30 text-cyan-300" data-test="buffett-phase">
                Phase 11
              </span>
            </h3>
            <p className="text-xs text-slate-400">
              {data.as_of} · {data.window_points} quarterly points in {data.window_period} window
              {' · '}full sample n = {data.data_points}
            </p>
          </div>
        </div>
        <div
          className={`px-3 py-1 rounded text-xs font-medium inline-flex items-center gap-2 ${
            isBubble
              ? 'bg-red-500/10 border border-red-500/30 text-red-400'
              : 'bg-emerald-500/10 border border-emerald-500/30 text-emerald-400'
          }`}
        >
          <RegimeIcon className="w-3.5 h-3.5" />
          {data.regime.label} ({data.regime.category.replace(/_/g, ' ')})
        </div>
      </div>

      {/* KPI tiles */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 px-4 py-4 bg-slate-900/40">
        <div className="bg-slate-800/60 rounded border border-slate-700 p-3">
          <div className="text-xs text-slate-400 uppercase tracking-wide">Buffett Indicator</div>
          <div
            className={`text-2xl font-bold ${
              pct >= 200 ? 'text-red-400' :
              pct >= 150 ? 'text-orange-400' :
              pct >= 125 ? 'text-yellow-400' :
              pct >= 75  ? 'text-cyan-400' :
              pct >= 50  ? 'text-emerald-400' : 'text-emerald-300'
            }`}
          >
            {fmtPct(pct, 2)}
          </div>
          <div className="text-[10px] text-slate-500">market cap / GDP × 100</div>
        </div>
        <div className="bg-slate-800/60 rounded border border-slate-700 p-3">
          <div className="text-xs text-slate-400 uppercase tracking-wide">Total US equity mcap</div>
          <div className="text-2xl font-bold text-orange-300">{fmtT(kpi.mcap_t, 2)}</div>
          <div className="text-[10px] text-slate-500">{fmtB(data.latest.equity_mcap_usd_b, 0)} (FRED NCBEILQ027S)</div>
        </div>
        <div className="bg-slate-800/60 rounded border border-slate-700 p-3">
          <div className="text-xs text-slate-400 uppercase tracking-wide">US GDP</div>
          <div className="text-2xl font-bold text-cyan-300">{fmtT(kpi.gdp_t, 2)}</div>
          <div className="text-[10px] text-slate-500">{fmtB(data.latest.gdp_usd_b, 0)} (FRED GDP)</div>
        </div>
        <div className="bg-slate-800/60 rounded border border-slate-700 p-3">
          <div className="text-xs text-slate-400 uppercase tracking-wide">Historical percentile</div>
          <div className="text-2xl font-bold text-purple-300">
            {data.percentile_rank.toFixed(0)}<span className="text-base text-slate-400">-th</span>
          </div>
          <div className="text-[10px] text-slate-500">vs full FRED history (1945-Q4 →)</div>
        </div>
      </div>

      {/* Period selector */}
      <div className="px-4 py-2 border-b border-slate-700 flex items-center gap-3 flex-wrap">
        <span className="text-xs text-slate-400 uppercase tracking-wide">Lookback window:</span>
        <div className="flex gap-1.5">
          {PERIOD_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              onClick={() => setPeriod(opt.value)}
              disabled={loading}
              className={`px-3 py-1 text-xs rounded font-medium border transition-colors ${
                period === opt.value
                  ? 'bg-orange-500/15 border-orange-500/40 text-orange-300'
                  : 'bg-slate-800 border-slate-700 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
        <span className="text-[11px] text-slate-500 italic">
          {loading ? 'Refreshing…' : `${data.window_points} points, ${LOOKBACK_HUMAN[period] ?? 20}y window`}
        </span>
      </div>

      {/* Chart */}
      <div className="px-4 py-4">
        <div className="w-full overflow-x-auto" data-test="buffett-chart-wrapper">
          <svg
            viewBox={`0 0 ${W} ${H}`}
            style={{ width: '100%', height: 'auto', maxHeight: 300, display: 'block' }}
            className="rounded bg-slate-900/30"
            data-test="buffett-chart"
          >
            {/* Horizontal grid + axis labels every 25% */}
            {gridLines.map((g) => (
              <g key={`g-${g}`}>
                <line
                  x1={PAD.left}
                  x2={PAD.left + Wp}
                  y1={yFor(g)}
                  y2={yFor(g)}
                  stroke="rgba(148, 163, 184, 0.18)"
                  strokeDasharray="3 3"
                />
                <text
                  x={PAD.left - 8}
                  y={yFor(g) + 4}
                  textAnchor="end"
                  fontSize="11"
                  fill="#94a3b8"
                >
                  {g}%
                </text>
              </g>
            ))}
            {/* X-axis ticks */}
            {xTicks.map(({ p, i }) => (
              <text
                key={p.date}
                x={xFor(i)}
                y={H - PAD.bottom + 18}
                textAnchor="middle"
                fontSize="10"
                fill="#94a3b8"
              >
                {p.date.slice(0, 7)}
              </text>
            ))}
            {/* Area + main line */}
            <path
              d={`${lineD} L ${xFor(lastIdx).toFixed(1)} ${(H - PAD.bottom).toFixed(1)} L ${PAD.left.toFixed(1)} ${(H - PAD.bottom).toFixed(1)} Z`}
              fill="rgba(249, 115, 22, 0.20)"
            />
            <path d={lineD} stroke="#f97316" strokeWidth={2.5} fill="none" />
            {/* Latest-point marker */}
            <circle
              cx={xFor(lastIdx)}
              cy={yFor(lastPoint.buffett_pct)}
              r={5}
              fill="#f97316"
              stroke="#0f172a"
              strokeWidth={2}
            />
            <text
              x={xFor(lastIdx) - 6}
              y={yFor(lastPoint.buffett_pct) - 10}
              textAnchor="end"
              fontSize="11"
              fontWeight="600"
              fill="#fdba74"
            >
              {lastPoint.buffett_pct.toFixed(1)}%
            </text>
          </svg>
        </div>
      </div>

      {/* History summary line */}
      <div className="px-4 pb-2 grid grid-cols-2 md:grid-cols-4 gap-3 text-xs text-slate-400">
        <div>
          <span className="text-slate-500">Window min:</span>{' '}
          <span className="text-slate-200 font-medium">{minPct.toFixed(1)}%</span>{' '}
          ({data.history_summary.min_date})
        </div>
        <div>
          <span className="text-slate-500">Window max:</span>{' '}
          <span className="text-slate-200 font-medium">{maxPct.toFixed(1)}%</span>{' '}
          ({data.history_summary.max_date})
        </div>
        <div>
          <span className="text-slate-500">Mean:</span>{' '}
          <span className="text-slate-200 font-medium">{data.history_summary.mean.toFixed(1)}%</span>
        </div>
        <div>
          <span className="text-slate-500">Median:</span>{' '}
          <span className="text-slate-200 font-medium">{data.history_summary.median.toFixed(1)}%</span>
        </div>
      </div>

      {/* Distribution bar */}
      <div className="px-4 pb-3">
        <div className="text-[10px] text-slate-500 uppercase tracking-wide mb-1">
          Current reading within window range
        </div>
        <div className="relative w-full h-3 bg-slate-700/40 rounded overflow-hidden">
          {distSegs.map((s) => (
            <div
              key={s.title}
              style={{
                position: 'absolute',
                left: `${s.leftPct}%`,
                width: `${s.widthPct}%`,
                top: 0,
                bottom: 0,
                background: s.colour,
                opacity: 0.25,
              }}
              title={s.title}
            />
          ))}
          <div
            style={{
              position: 'absolute',
              top: '-4px',
              bottom: '-4px',
              width: '4px',
              background: '#fdba74',
              left: `calc(${rangePosPct}% - 2px)`,
              borderRadius: '2px',
              boxShadow: '0 0 8px #fb923c',
            }}
            title={`Current: ${pct.toFixed(2)}% at ${rangePosPct.toFixed(0)}th percentile of window`}
          />
        </div>
        <div className="flex justify-between text-[10px] text-slate-500 mt-1">
          <span>{minPct.toFixed(0)}%</span>
          <span>{maxPct.toFixed(0)}%</span>
        </div>
      </div>

      {/* Interpretation */}
      <div className="px-4 py-3 border-t border-slate-700 bg-slate-900/30 text-sm text-slate-300 leading-relaxed">
        {data.interpretation}
      </div>

      {/* Methodology footer */}
      <details className="px-4 py-2 border-t border-slate-700 text-[11px] text-slate-500">
        <summary className="cursor-pointer hover:text-slate-300 transition-colors">
          Methodology &amp; data sources
        </summary>
        <p className="mt-2 leading-relaxed">{data.methodology}</p>
      </details>
    </div>
  );
}
