import { Fragment, useEffect, useState } from 'react';
import {
  Network, Activity, AlertCircle, RefreshCw, ArrowUpRight, ArrowDownRight, Minus,
} from 'lucide-react';
import {
  apiService,
  CycleCrossCorrelationResponse,
  CycleCrossCorrelationPair,
} from '../api/api';
import { MetricInfo } from './tooltips';

type Method = 'log_returns' | 'returns' | 'prices';

const PERIODS = ['1y', '2y', '5y'] as const;
type CrossPeriod = typeof PERIODS[number];

const METHODS: { key: Method; label: string; note: string }[] = [
  { key: 'log_returns', label: 'Log returns',
    note: 'Pearson on daily log returns (preferred for Markowitz / risk analysis).' },
  { key: 'returns',     label: 'Simple returns',
    note: 'Pearson on daily % returns (close cousin of log returns over short horizons).' },
  { key: 'prices',      label: 'Price levels',
    note: 'Pearson on raw close levels — only useful for index/ETF pairs that share a unit.' },
];

/**
 * Map a Pearson r ∈ [-1, 1] to a CSS style bundle.
 * Negative  → red (#ef4444 → #fda4af as |r| drops)
 * Zero      → slate (#475569)
 * Positive  → cyan/teal (#06b6d4 → #67e8f9 as |r| drops)
 *
 * Returns React CSSProperties so callers can drop the result straight
 * into `style={...}` without spreading.
 */
function corrColor(v: number | null): React.CSSProperties {
  const neutral: React.CSSProperties = {
    background: 'rgba(71, 85, 105, 0.45)',
    color:      '#cbd5e1',
  };
  if (v === null || Number.isNaN(v)) return neutral;
  const a = Math.min(Math.abs(v), 1); // 0..1
  if (v >= 0) {
    // cyan positive
    if (a >= 0.85) return { background: 'rgba(8, 145, 178, 0.95)',  color: '#f0fdff' };
    if (a >= 0.6)  return { background: 'rgba(14, 116, 144, 0.85)', color: '#cffafe' };
    if (a >= 0.4)  return { background: 'rgba(21, 94, 117, 0.75)',  color: '#cffafe' };
    if (a >= 0.2)  return { background: 'rgba(34, 75, 95, 0.7)',    color: '#a5f3fc' };
                   return { background: 'rgba(51, 65, 85, 0.6)',     color: '#94a3b8' };
  }
  // negative — red
  if (a >= 0.85) return { background: 'rgba(185, 28, 28, 0.95)',  color: '#fff1f2' };
  if (a >= 0.6)  return { background: 'rgba(159, 18, 57, 0.85)',  color: '#ffe4e6' };
  if (a >= 0.4)  return { background: 'rgba(127, 29, 29, 0.75)',  color: '#fecaca' };
  if (a >= 0.2)  return { background: 'rgba(76, 30, 45, 0.7)',    color: '#fda4af' };
                 return { background: 'rgba(51, 65, 85, 0.6)',     color: '#94a3b8' };
}

/**
 * Cross-asset correlation matrix (Phase 10D polish).
 *
 * Computed via `/api/cycles/cross-correlation` (log returns, common-date
 * alignment, N×N Pearson). Used to spot diversifiers (low ρ), tightly
 * coupled risk-on pairs (high ρ), and regime shifts when you flip the
 * period selector.
 */
export default function CyclesCrossCorrelationSection() {
  const [data, setData] = useState<CycleCrossCorrelationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [period, setPeriod] = useState<CrossPeriod>('2y');
  const [method, setMethod] = useState<Method>('log_returns');

  const load = () => {
    setLoading(true);
    setError(null);
    apiService.getCycleCrossCorrelation(null, period, method)
      .then(setData)
      .catch((e) => setError(e?.response?.data?.detail || e?.message || 'Failed to load'))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ },
    [period, method]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12 text-slate-400">
        <Activity className="w-6 h-6 animate-spin mr-2" /> Computing N×N correlation matrix…
      </div>
    );
  }
  if (error) {
    return (
      <div className="bg-red-900/40 border border-red-700 rounded p-4 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-red-300 flex-shrink-0 mt-0.5" />
        <div>
          <div className="font-medium text-red-200">Correlation matrix failed</div>
          <div className="text-sm text-red-300 mt-1">{error}</div>
          <button onClick={load} className="mt-2 text-xs underline text-red-200 hover:text-red-100">
            Retry
          </button>
        </div>
      </div>
    );
  }
  if (!data || !data.symbols?.length) return null;

  const syms = data.symbols;
  const n   = syms.length;

  return (
    <div className="space-y-4">
      {/* Header + controls */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
          <h4 className="font-semibold inline-flex items-center gap-2">
            <Network className="w-4 h-4 text-cyan-400" />
            Cross-asset correlation matrix
            <MetricInfo metric="cycles_cross_correlation" idSuffix="cross" />
          </h4>
          <button
            onClick={load}
            className="text-slate-400 hover:text-slate-200"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        {/* Period + method pickers */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div>
            <label className="text-xs text-slate-400 mb-1 block">Window</label>
            <div className="flex rounded-md overflow-hidden border border-slate-700">
              {PERIODS.map((p) => (
                <button
                  key={p}
                  onClick={() => setPeriod(p)}
                  className={`flex-1 px-2 py-2 text-xs font-medium transition-colors ${
                    period === p
                      ? 'bg-cyan-500 text-slate-900'
                      : 'bg-slate-900 text-slate-400 hover:bg-slate-700 hover:text-slate-200'
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="text-xs text-slate-400 mb-1 block">Method</label>
            <div className="flex rounded-md overflow-hidden border border-slate-700">
              {METHODS.map((m) => (
                <button
                  key={m.key}
                  onClick={() => setMethod(m.key)}
                  title={m.note}
                  className={`flex-1 px-2 py-2 text-xs font-medium transition-colors ${
                    method === m.key
                      ? 'bg-cyan-500 text-slate-900'
                      : 'bg-slate-900 text-slate-400 hover:bg-slate-700 hover:text-slate-200'
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Meta KPIs */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-3">
          <MetaCard label="Assets" value={`${n}`} />
          <MetaCard label="Data points" value={String(data.data_points)} />
          <MetaCard
            label="Window"
            value={`${data.start_date} → ${data.end_date}`}
          />
          <MetaCard
            label="Avg off-diagonal |ρ|"
            value={data.avg_correlation === null
              ? '—'
              : (data.avg_correlation >= 0 ? '+' : '') + data.avg_correlation.toFixed(2)}
          />
        </div>
      </div>

      {/* Heatmap */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-4 overflow-x-auto">
        <h5 className="font-semibold text-sm mb-3">
          Pearson ρ — {n}×{n} matrix ({method.replace('_', ' ')}, {period})
        </h5>
        <div
          className="inline-grid gap-px min-w-full"
          style={{
            gridTemplateColumns: `90px repeat(${n}, minmax(56px, 1fr))`,
          }}
        >
          {/* Header row */}
          <div />
          {syms.map((s) => (
            <div
              key={`hdr-${s}`}
              className="text-[10px] text-slate-400 text-center px-1 py-1 truncate font-mono"
              title={s}
            >
              {s}
            </div>
          ))}
          {/* Body rows */}
          {syms.map((rowSym, i) => (
            <Fragment key={`row-${rowSym}`}>
              <div
                className="text-[10px] text-slate-400 text-right px-2 py-1 truncate font-mono"
                title={rowSym}
              >
                {rowSym}
              </div>
              {syms.map((colSym, j) => {
                const cell = data.matrix?.[i]?.[j];
                const v = cell?.value ?? null;
                const cellStyle = corrColor(v);
                const isDiag = i === j;
                return (
                  <div
                    key={`c-${rowSym}-${colSym}`}
                    className="text-[11px] text-center font-mono px-1 py-1 cursor-default transition-transform hover:scale-110 hover:z-10 relative"
                    style={{
                      ...cellStyle,
                      fontWeight: isDiag ? 700 : 500,
                    }}
                    title={
                      isDiag
                        ? `${rowSym} (diagonal)`
                        : `${rowSym} × ${colSym} — ρ=${v?.toFixed(3) ?? 'NA'} (${cell?.strength ?? ''})`
                    }
                  >
                    {isDiag ? '1.00' : (v === null ? '—' : v.toFixed(2))}
                  </div>
                );
              })}
            </Fragment>
          ))}
        </div>

        {/* Legend */}
        <div className="flex items-center gap-3 mt-4 text-[11px] text-slate-400">
          <span>ρ scale:</span>
          <div className="flex items-center gap-2">
            <span className="px-2 py-0.5 rounded font-mono" style={corrColor(-1)}>−1.00</span>
            <span className="px-2 py-0.5 rounded font-mono" style={corrColor(-0.5)}>−0.50</span>
            <span className="px-2 py-0.5 rounded font-mono" style={corrColor(0)}>0.00</span>
            <span className="px-2 py-0.5 rounded font-mono" style={corrColor(0.5)}>+0.50</span>
            <span className="px-2 py-0.5 rounded font-mono" style={corrColor(1)}>+1.00</span>
          </div>
          <span className="ml-auto italic">
            hover any cell for the exact ρ · cyan = positive co-movement · red = inverse
          </span>
        </div>
      </div>

      {/* Top/Bottom pairs */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <PairList
          title="Tightest coupling (top 3)"
          icon={<ArrowUpRight className="w-4 h-4 text-emerald-400" />}
          pairs={data.strongest_pairs}
          tone="up"
        />
        <PairList
          title="Best diversifier pairs (bottom 3)"
          icon={<ArrowDownRight className="w-4 h-4 text-rose-400" />}
          pairs={data.weakest_pairs}
          tone="down"
        />
      </div>

      {/* Interpretation */}
      {data.interpretation && (
        <div className="text-sm text-slate-400 italic px-1">{data.interpretation}</div>
      )}
    </div>
  );
}

function MetaCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-slate-900/60 rounded border border-slate-700 p-3">
      <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-1">{label}</div>
      <div className="text-sm font-mono text-slate-100 break-all">{value}</div>
    </div>
  );
}

function PairList({
  title, icon, pairs, tone,
}: {
  title: string;
  icon: React.ReactNode;
  pairs: CycleCrossCorrelationPair[];
  tone: 'up' | 'down';
}) {
  if (!pairs || pairs.length === 0) {
    return (
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
        <h5 className="font-semibold text-sm mb-3 flex items-center gap-2">
          {icon} {title}
        </h5>
        <div className="text-xs text-slate-500 italic">Not enough pairs to rank.</div>
      </div>
    );
  }
  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
      <h5 className="font-semibold text-sm mb-3 flex items-center gap-2">
        {icon} {title}
      </h5>
      <ul className="space-y-2">
        {pairs.map((p, i) => {
          const sign = p.correlation >= 0 ? '+' : '';
          const Arrow = p.correlation >= 0.05
            ? <ArrowUpRight className="inline w-3 h-3 text-emerald-400" />
            : p.correlation <= -0.05
              ? <ArrowDownRight className="inline w-3 h-3 text-rose-400" />
              : <Minus className="inline w-3 h-3 text-slate-400" />;
          return (
            <li
              key={i}
              className="bg-slate-900/60 border border-slate-700 rounded px-3 py-2 flex items-center justify-between gap-2"
            >
              <div className="flex items-center gap-2 min-w-0">
                <span className="text-[10px] text-slate-500 font-mono">#{i + 1}</span>
                <span className="font-mono text-xs text-slate-100 truncate">
                  {p.asset_a}{' × '}{p.asset_b}
                </span>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <span className="text-[10px] text-slate-400 hidden md:inline">{p.strength}</span>
                <span
                  className="text-xs font-mono font-semibold px-2 py-0.5 rounded"
                  style={{
                    color: tone === 'up'
                      ? (p.correlation >= 0 ? '#a7f3d0' : '#fecaca')
                      : (p.correlation <= 0 ? '#fecaca' : '#a7f3d0'),
                    background: tone === 'up'
                      ? (p.correlation >= 0 ? 'rgba(16, 185, 129, 0.18)' : 'rgba(244, 63, 94, 0.18)')
                      : (p.correlation <= 0 ? 'rgba(244, 63, 94, 0.18)' : 'rgba(16, 185, 129, 0.18)'),
                  }}
                >
                  {Arrow} ρ={sign}{p.correlation.toFixed(3)}
                </span>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
