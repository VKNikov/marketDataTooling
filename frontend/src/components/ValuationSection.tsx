import {
  TrendingUp,
  TrendingDown,
  Activity,
  AlertTriangle,
  Info,
} from 'lucide-react';

const REGIME_ICON: Record<string, any> = {
  emerald: TrendingDown,
  cyan:    Activity,
  yellow:  TrendingUp,
  orange:  AlertTriangle,
  red:     AlertTriangle,
  slate:   Info,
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

export interface ValuationKpi {
  label:   string;
  value:   string;
  sub?:    string;
  color?:  string; // tailwind text colour class
}

export interface ValuationData {
  as_of:           string;
  /** Primary metric value (e.g. q_value, cape_proxy, pe_proxy). */
  primary:         number;
  /** Human-readable format of the primary value. */
  primary_label:   string;        // e.g. "16.6" or "1.82"
  primary_color:   string;        // tailwind text colour class
  /** Primary metric axis label (e.g. "Tobin's Q", "Shiller CAPE proxy"). */
  primary_name:    string;
  /** Sub label for the primary tile (e.g. "market cap / net worth"). */
  primary_sub:     string;
  /** 3 secondary KPI tiles next to the primary. */
  secondary_kpis:  ValuationKpi[];
  history_summary: {
    min: number; max: number; mean: number; median: number;
    min_date: string; max_date: string; data_points: number;
  };
  /** Y-axis label for the chart (e.g. "Tobin's Q", "CAPE proxy"). */
  chart_y_label:   string;
  /** Y-axis gridline step (e.g. 0.5 for Q, 5 for CAPE/PE). */
  chart_step:      number;
  /** Function extracting the chart Y value from a series point. */
  chart_value_fn:  (p: any) => number;
  series:          any[];
  regime: {
    label:    string;
    category: string;
    color:    string;
  };
  percentile_rank: number;
  interpretation:  string;
  methodology:     string;
  is_proxy?:       boolean;
  proxy_reason?:   string;
  /** Regime distribution segments for the bar below the chart. */
  dist_thresholds: Array<{ lo: number; hi: number; color: string; title: string }>;
  /** Function extracting the dist-bar X value from the primary (for position). */
  dist_value_fn:   (v: number) => number;
}

interface ValuationSectionProps {
  title:        string;
  phase:        string;
  is_bubble:    (regime: ValuationData['regime']) => boolean;
  data:         ValuationData | null;
  loading:      boolean;
  error:        string | null;
  period:       string;
  setPeriod:    (p: string) => void;
  test_id:      string;
}

/**
 * Session 37 — Generic equity-valuation section component. Shared layout
 * (header, KPI grid, period selector, SVG chart, history summary, dist bar,
 * interpretation, methodology) used by Buffett, Equity Yield, Tobin's Q,
 * Shiller CAPE and Trailing P/E. Each metric provides its own `data`
 * shape (primary value + secondary KPIs + series) via a thin wrapper.
 */
export default function ValuationSection({
  title,
  phase,
  is_bubble,
  data,
  loading,
  error,
  period,
  setPeriod,
  test_id,
}: ValuationSectionProps) {
  if (loading && !data) {
    return (
      <div
        data-test={`${test_id}-loading`}
        className="bg-slate-800 rounded-lg border border-slate-700 p-6 text-slate-400 text-sm"
      >
        Loading {title}…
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
  if (!data) return null;

  const RegimeIcon = REGIME_ICON[data.regime.color] || Activity;
  const bubble = is_bubble(data.regime);
  const minPct = data.history_summary.min;
  const maxPct = data.history_summary.max;
  const rangePosPct =
    maxPct - minPct > 0
      ? Math.max(0, Math.min(100, ((data.primary - minPct) / (maxPct - minPct)) * 100))
      : 50;

  // SVG line chart geometry
  const W = 1000;
  const H = 260;
  const PAD = { top: 24, right: 80, bottom: 32, left: 56 };
  const Wp = W - PAD.left - PAD.right;
  const Hp = H - PAD.top - PAD.bottom;
  const ys = data.series.map((p) => data.chart_value_fn(p));
  const yMinAuto = Math.min(...ys, 0);
  const yMaxAuto = Math.max(...ys);
  // Round to chart_step boundaries
  const yMin = Math.floor(yMinAuto / data.chart_step) * data.chart_step;
  const yMax = Math.ceil(yMaxAuto / data.chart_step) * data.chart_step;
  const xFor = (i: number) => PAD.left + (Wp * i) / Math.max(1, data.series.length - 1);
  const yFor = (v: number) => {
    const r = (v - yMin) / Math.max(0.001, yMax - yMin);
    return PAD.top + Hp * (1 - Math.max(0, Math.min(1, r)));
  };
  const lineD = data.series
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${xFor(i).toFixed(1)} ${yFor(data.chart_value_fn(p)).toFixed(1)}`)
    .join(' ');
  const lastIdx = data.series.length - 1;
  const lastPoint = data.series[lastIdx];
  const lastY = data.chart_value_fn(lastPoint);
  const gridLines: number[] = [];
  for (let v = yMin; v <= yMax + 0.001; v += data.chart_step) {
    gridLines.push(parseFloat(v.toFixed(6)));
  }
  const tickStep = Math.max(1, Math.ceil(data.series.length / 8));
  const xTicks = data.series
    .map((p, i) => ({ p, i }))
    .filter(({ i }) => i % tickStep === 0);

  // Distribution bar — compute segments from dist_thresholds
  const distSegs = data.dist_thresholds
    .filter((t) => t.hi > minPct && t.lo < maxPct)
    .map((t) => {
      const denom = (maxPct - minPct) || 1;
      const lo = Math.max(0, Math.min(100, ((t.lo - minPct) / denom) * 100));
      const hi = Math.max(0, Math.min(100, ((Math.min(t.hi, maxPct) - minPct) / denom) * 100));
      const colour = REGIME_COLOURS[t.color] || REGIME_COLOURS.slate;
      return { leftPct: lo, widthPct: Math.max(0, hi - lo), colour, title: t.title };
    });

  return (
    <div
      data-test={test_id}
      className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden"
    >
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-700 flex items-center justify-between flex-wrap gap-2">
        <div className="flex items-center gap-3">
          <TrendingUp className={`w-5 h-5 ${bubble ? 'text-red-400' : 'text-emerald-400'}`} />
          <div>
            <h3 className="font-semibold inline-flex items-center gap-1" data-test={`${test_id}-h3`}>
              {title}
              <span className="ml-1 px-2 py-0.5 text-[10px] rounded font-medium bg-cyan-500/10 border border-cyan-500/30 text-cyan-300" data-test={`${test_id}-phase`}>
                {phase}
              </span>
              {data.is_proxy && (
                <span
                  className="ml-1 px-2 py-0.5 text-[10px] rounded font-medium bg-amber-500/10 border border-amber-500/30 text-amber-300"
                  data-test={`${test_id}-proxy-badge`}
                  title={data.proxy_reason}
                >
                  5y proxy
                </span>
              )}
            </h3>
            <p className="text-xs text-slate-400">
              {data.as_of} · {data.series.length} quarterly points in {period} window
              {' · '}full sample n = {data.history_summary.data_points}
            </p>
          </div>
        </div>
        <div
          className={`px-3 py-1 rounded text-xs font-medium inline-flex items-center gap-2 ${
            bubble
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
          <div className="text-xs text-slate-400 uppercase tracking-wide">{data.primary_name}</div>
          <div className={`text-2xl font-bold ${data.primary_color}`}>
            {data.primary_label}
          </div>
          <div className="text-[10px] text-slate-500">{data.primary_sub}</div>
        </div>
        {data.secondary_kpis.map((kpi, idx) => (
          <div key={idx} className="bg-slate-800/60 rounded border border-slate-700 p-3">
            <div className="text-xs text-slate-400 uppercase tracking-wide">{kpi.label}</div>
            <div className={`text-2xl font-bold ${kpi.color || 'text-slate-200'}`}>
              {kpi.value}
            </div>
            {kpi.sub && <div className="text-[10px] text-slate-500">{kpi.sub}</div>}
          </div>
        ))}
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
          {loading ? 'Refreshing…' : `${data.series.length} points, ${LOOKBACK_HUMAN[period] ?? 20}y window`}
        </span>
      </div>

      {/* Chart */}
      <div className="px-4 py-4">
        <div className="w-full overflow-x-auto" data-test={`${test_id}-chart-wrapper`}>
          <svg
            viewBox={`0 0 ${W} ${H}`}
            style={{ width: '100%', height: 'auto', maxHeight: 300, display: 'block' }}
            className="rounded bg-slate-900/30"
            data-test={`${test_id}-chart`}
          >
            {/* Horizontal grid + axis labels */}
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
                  {g}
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
              cy={yFor(lastY)}
              r={5}
              fill="#f97316"
              stroke="#0f172a"
              strokeWidth={2}
            />
            <text
              x={xFor(lastIdx) - 6}
              y={yFor(lastY) - 10}
              textAnchor="end"
              fontSize="11"
              fontWeight="600"
              fill="#fdba74"
            >
              {data.chart_value_fn(lastPoint).toFixed(2)}
            </text>
          </svg>
        </div>
      </div>

      {/* History summary line */}
      <div className="px-4 pb-2 grid grid-cols-2 md:grid-cols-4 gap-3 text-xs text-slate-400">
        <div>
          <span className="text-slate-500">Window min:</span>{' '}
          <span className="text-slate-200 font-medium">{minPct.toFixed(2)}</span>{' '}
          ({data.history_summary.min_date})
        </div>
        <div>
          <span className="text-slate-500">Window max:</span>{' '}
          <span className="text-slate-200 font-medium">{maxPct.toFixed(2)}</span>{' '}
          ({data.history_summary.max_date})
        </div>
        <div>
          <span className="text-slate-500">Mean:</span>{' '}
          <span className="text-slate-200 font-medium">{data.history_summary.mean.toFixed(2)}</span>
        </div>
        <div>
          <span className="text-slate-500">Median:</span>{' '}
          <span className="text-slate-200 font-medium">{data.history_summary.median.toFixed(2)}</span>
        </div>
      </div>

      {/* Distribution bar */}
      <div className="px-4 pb-3">
        <div className="text-[10px] text-slate-500 uppercase tracking-wide mb-1">
          Current reading within window range
        </div>
        <div className="relative w-full h-3 bg-slate-700/40 rounded overflow-hidden">
          {distSegs.map((s, i) => (
            <div
              key={i}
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
            title={`Current: ${data.primary_label} at ${rangePosPct.toFixed(0)}th percentile of window`}
          />
        </div>
        <div className="flex justify-between text-[10px] text-slate-500 mt-1">
          <span>{minPct.toFixed(2)}</span>
          <span>{maxPct.toFixed(2)}</span>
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
        {data.is_proxy && data.proxy_reason && (
          <p className="mt-2 leading-relaxed text-amber-300/80">
            <strong>Proxy note:</strong> {data.proxy_reason}
          </p>
        )}
      </details>
    </div>
  );
}
