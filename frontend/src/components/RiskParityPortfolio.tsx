import { useEffect, useMemo, useState } from 'react';
import {
  Layers, RefreshCw, AlertCircle, Activity, ArrowUpRight, BarChart3, Sigma,
} from 'lucide-react';
import {
  apiService,
  RiskParityMethod,
  RiskParityResponse,
} from '../api/api';
import { MetricInfo } from './tooltips';

const METHODS: Array<{ value: RiskParityMethod; label: string; help: string }> = [
  {
    value: 'inverse_vol',
    label: 'Inverse-Vol',
    help: 'wᵢ ∝ 1/σᵢ — closed-form, ignores correlations',
  },
  {
    value: 'erc_diag',
    label: 'ERC (diagonal Σ)',
    help: 'Equal risk contribution on diagonal covariance',
  },
  {
    value: 'erc_full',
    label: 'ERC (full Σ)',
    help: 'Equal risk contribution on full covariance — default',
  },
];

const PERIODS = ['1y', '2y', '5y', 'max'] as const;
type ChartPeriod = typeof PERIODS[number];

interface RiskParityPortfolioProps {
  /** Symbols the user has selected in the global asset picker. */
  availableSymbols: string[];
  /** Default period from the global selector. */
  defaultPeriod: string;
}

function fmtSym(s: string): string {
  return s.replace('-USD', '').replace('=X', '').slice(0, 8);
}

function fmtPct(v: number, digits: number = 1): string {
  return `${(v * 100).toFixed(digits)}%`;
}

/**
 * Horizontal stacked bar showing portfolio weights.
 * Each cell is colored by the asset; we rely on the order from the API
 * (which is the column order from prepare_returns_matrix — same as
 * compareSymbols order) so we can color-pick deterministically.
 */
function WeightsBar({
  weights, symbols,
}: { weights: Record<string, number>; symbols: string[] }) {
  // Tailwind slate/emerald/cyan/amber/fuchsia/rose — unique colors per slot.
  const palette = ['bg-cyan-500', 'bg-emerald-500', 'bg-amber-500', 'bg-fuchsia-500',
                   'bg-rose-500', 'bg-sky-500', 'bg-violet-500', 'bg-orange-500'];
  return (
    <div className="w-full">
      {/* Stacked bar */}
      <div className="h-10 w-full rounded-md overflow-hidden flex bg-slate-900 border border-slate-700">
        {symbols.map((s, i) => {
          const w = weights[s] ?? 0;
          if (w <= 0.001) return null;
          return (
            <div
              key={s}
              className={`${palette[i % palette.length]} flex items-center justify-center text-[10px] font-mono font-semibold text-slate-900`}
              style={{ width: `${w * 100}%` }}
              title={`${fmtSym(s)}: ${fmtPct(w)}`}
            >
              {w > 0.08 ? fmtPct(w, 0) : ''}
            </div>
          );
        })}
      </div>
      {/* Legend */}
      <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs">
        {symbols.map((s, i) => {
          const w = weights[s] ?? 0;
          return (
            <div key={s} className="flex items-center gap-1.5">
              <span className={`inline-block w-3 h-3 rounded ${palette[i % palette.length]}`} />
              <span className="text-slate-300">{fmtSym(s)}</span>
              <span className="text-slate-500 font-mono">{fmtPct(w)}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default function RiskParityPortfolio({
  availableSymbols, defaultPeriod,
}: RiskParityPortfolioProps) {
  const [method, setMethod] = useState<RiskParityMethod>('erc_full');
  const [period, setPeriod] = useState<ChartPeriod>(
    PERIODS.includes(defaultPeriod as ChartPeriod) ? (defaultPeriod as ChartPeriod) : '2y',
  );
  const [data, setData] = useState<RiskParityResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = (selectedMethod: string[] = availableSymbols) => {
    if (!selectedMethod || selectedMethod.length < 2) return;
    setLoading(true);
    setError(null);
    apiService.calculateRiskParity({ symbols: selectedMethod, period, method })
      .then(setData)
      .catch((e) => {
        setError(e?.response?.data?.detail?.message
              || e?.response?.data?.detail
              || e?.message
              || 'Failed to compute risk parity');
        setData(null);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(/* eslint-disable-next-line react-hooks/exhaustive-deps */); },
    [method, period, availableSymbols.join(',')]);

  // Compute "what we'd have done with naive 1/N" for the same asset set so
  // we can show the contrast.
  const oneOverNWeights = useMemo(() => {
    if (!data || !data.symbols.length) return null;
    const out: Record<string, number> = {};
    const n = data.symbols.length;
    data.symbols.forEach(s => { out[s] = 1.0 / n; });
    return out;
  }, [data]);

  // Derive a "naive 1/N portfolio vol" = eq_weight_benchmark.volatility.
  const volSaved = useMemo(() => {
    if (!data) return null;
    return data.equal_weight_benchmark.volatility - data.volatility;
  }, [data]);

  // "Is this asset materially under- or over-weighted vs 1/N?" badge per row
  function tilt(weight: number, n: number): { label: string; cls: string } {
    const tgt = 1.0 / n;
    const diff = weight - tgt;
    if (diff > 0.10) return { label: 'over-weighted', cls: 'text-amber-300' };
    if (diff < -0.10) return { label: 'under-weighted', cls: 'text-sky-300' };
    return { label: 'near fair', cls: 'text-slate-400' };
  }

  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden" data-test="risk-parity-section">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-700 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Layers className="w-5 h-5 text-violet-400" />
          <div>
            <h3 className="font-semibold inline-flex items-center gap-1">
              Risk Parity Portfolio
              <MetricInfo metric="risk_parity" idSuffix="rp" />
            </h3>
            <p className="text-xs text-slate-400">
              Each asset contributes the same fraction of total risk (1/N)
            </p>
          </div>
        </div>
        <button
          onClick={() => load()}
          disabled={loading}
          className="p-1.5 rounded hover:bg-slate-700 text-slate-400 hover:text-slate-200 disabled:opacity-40"
          title="Refresh"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* Controls */}
      <div className="px-4 py-3 border-b border-slate-700 flex flex-wrap gap-4 items-center">
        {/* Method pills */}
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-400">Method:</span>
          <div className="inline-flex rounded border border-slate-700 overflow-hidden">
            {METHODS.map(m => (
              <button
                key={m.value}
                onClick={() => setMethod(m.value)}
                title={m.help}
                className={`px-3 py-1 text-xs ${
                  method === m.value
                    ? 'bg-violet-600 text-white'
                    : 'bg-slate-900 text-slate-300 hover:bg-slate-700'
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>

        {/* Period */}
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-400">Period:</span>
          <div className="inline-flex rounded border border-slate-700 overflow-hidden">
            {PERIODS.map(p => (
              <button
                key={p}
                onClick={() => setPeriod(p)}
                className={`px-2.5 py-1 text-xs ${
                  period === p
                    ? 'bg-violet-600 text-white'
                    : 'bg-slate-900 text-slate-300 hover:bg-slate-700'
                }`}
              >
                {p}
              </button>
            ))}
          </div>
        </div>

        {/* Asset chips showing what's in the basket */}
        <div className="flex items-center gap-2 ml-auto">
          <span className="text-xs text-slate-400">Basket:</span>
          <div className="flex gap-1">
            {availableSymbols.slice(0, 6).map(s => (
              <span key={s} className="px-2 py-0.5 rounded bg-slate-700 text-slate-200 text-[11px] font-mono">
                {fmtSym(s)}
              </span>
            ))}
            {availableSymbols.length > 6 && (
              <span className="px-2 py-0.5 text-slate-400 text-[11px]">+{availableSymbols.length - 6}</span>
            )}
          </div>
        </div>
      </div>

      {/* Body */}
      {loading && (
        <div className="p-8 flex items-center justify-center text-slate-400">
          <Activity className="w-5 h-5 text-violet-500 animate-spin mr-2" />
          Solving risk-parity weights…
        </div>
      )}

      {error && (
        <div className="p-6 flex items-center gap-2 text-red-400">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span className="text-sm">{typeof error === 'string' ? error : JSON.stringify(error)}</span>
        </div>
      )}

      {!loading && !error && data && (
        <div className="p-4 grid grid-cols-1 lg:grid-cols-[1fr,1fr] gap-4">
          {/* Left: weights + table */}
          <div className="space-y-4">
            <div className="bg-slate-900/40 rounded border border-slate-700/50 p-3">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs text-slate-400 uppercase tracking-wide">Allocated capital</span>
                <span className="text-[10px] text-slate-500 font-mono">
                  {(data.risk_contributions ? Object.values(data.risk_contributions).reduce((s, r) => s + (r as any).rc_pct, 0) : 0).toFixed(1)}% total risk distributed
                </span>
              </div>
              <WeightsBar weights={data.weights} symbols={data.symbols} />
            </div>

            {/* Table */}
            <div className="bg-slate-900/40 rounded border border-slate-700/50 overflow-hidden">
              <table className="w-full text-sm" data-test="risk-parity-table">
                <thead>
                  <tr className="bg-slate-800/60 text-xs text-slate-400 uppercase tracking-wide">
                    <th className="text-left px-3 py-2">Asset</th>
                    <th className="text-right px-3 py-2">Weight</th>
                    <th className="text-right px-3 py-2">σ (annual)</th>
                    <th className="text-right px-3 py-2">RC %</th>
                    <th className="text-center px-3 py-2">Vs 1/N</th>
                  </tr>
                </thead>
                <tbody>
                  {data.symbols.map((s) => {
                    const w = data.weights[s];
                    const vol = data.annualised_vols[s];
                    const rc = data.risk_contributions[s]?.rc_pct ?? 0;
                    const t = tilt(w, data.symbols.length);
                    return (
                      <tr key={s} className="border-t border-slate-700/50 hover:bg-slate-800/40">
                        <td className="px-3 py-2 font-mono text-slate-200">{fmtSym(s)}</td>
                        <td className="text-right px-3 py-2 font-mono text-slate-100">{fmtPct(w)}</td>
                        <td className="text-right px-3 py-2 font-mono text-slate-300">{fmtPct(vol)}</td>
                        <td className="text-right px-3 py-2 font-mono text-violet-300">{rc.toFixed(2)}%</td>
                        <td className={`text-center px-3 py-2 text-xs ${t.cls}`}>{t.label}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Right: comparison + interpretation */}
          <div className="space-y-4">
            {/* Risk vs Return card */}
            <div className="bg-slate-900/40 rounded border border-slate-700/50 p-4">
              <div className="flex items-center gap-2 mb-3">
                <BarChart3 className="w-4 h-4 text-violet-300" />
                <span className="text-xs text-slate-400 uppercase tracking-wide">Risk parity portfolio stats</span>
              </div>
              <div className="grid grid-cols-3 gap-3">
                <Stat
                  icon={<ArrowUpRight className="w-4 h-4" />}
                  label="Expected return"
                  value={fmtPct(data.expected_return)}
                  color="emerald"
                />
                <Stat
                  icon={<Sigma className="w-4 h-4" />}
                  label="Volatility"
                  value={fmtPct(data.volatility)}
                  color="amber"
                />
                <Stat
                  icon={<BarChart3 className="w-4 h-4" />}
                  label="Sharpe (rf=0)"
                  value={data.sharpe_ratio.toFixed(2)}
                  color="cyan"
                />
              </div>
            </div>

            {/* 1/N comparison card */}
            <div className="bg-slate-900/40 rounded border border-slate-700/50 p-4">
              <div className="text-xs text-slate-400 uppercase tracking-wide mb-3">vs Naive 1/N weighting</div>
              <div className="space-y-2 text-xs">
                <CompareRow
                  label="Volatility"
                  rp={fmtPct(data.volatility)}
                  naive={fmtPct(data.equal_weight_benchmark.volatility)}
                />
                <CompareRow
                  label="Expected return"
                  rp={fmtPct(data.expected_return)}
                  naive={fmtPct(data.equal_weight_benchmark.expected_return)}
                />
                <CompareRow
                  label="Sharpe (rf=0)"
                  rp={data.sharpe_ratio.toFixed(2)}
                  naive={data.equal_weight_benchmark.sharpe_ratio.toFixed(2)}
                />
                <CompareRow
                  label="Diversification"
                  rp={data.diversification.category}
                  naive={data.equal_weight_benchmark.diversification.category}
                />
              </div>

              {volSaved !== null && volSaved > 0.005 && (
                <div className="mt-3 rounded border border-emerald-700/40 bg-emerald-900/20 p-2 text-xs text-emerald-200">
                  Risk parity saves about{' '}
                  <span className="font-mono font-bold">{(volSaved * 100).toFixed(1)}pp</span>
                  {' '}of annualised volatility vs naive equal weighting — same assets, less risk.
                </div>
              )}
            </div>

            {/* Interpretation text */}
            <div className="rounded border border-slate-700 bg-slate-900/40 p-3 text-xs text-slate-300 leading-relaxed">
              {data.description}
            </div>

            {/* Asset warnings if any */}
            {data.fetch_warnings && data.fetch_warnings.length > 0 && (
              <div className="rounded border border-amber-700/40 bg-amber-900/15 p-3 text-xs text-amber-200">
                <strong>Heads-up:</strong> {data.fetch_warnings.length} asset(s) couldn't be loaded —{' '}
                {data.fetch_warnings.map(w => `${w.symbol} (${w.reason})`).join(', ')}.
              </div>
            )}

            {/* Optional 1/N preview */}
            {oneOverNWeights && (
              <details className="text-xs text-slate-400">
                <summary className="cursor-pointer hover:text-slate-200">
                  Show naive 1/N weights for comparison
                </summary>
                <div className="mt-2">
                  <WeightsBar weights={oneOverNWeights} symbols={data.symbols} />
                </div>
              </details>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function Stat({
  icon, label, value, color,
}: { icon: React.ReactNode; label: string; value: string; color: 'emerald' | 'amber' | 'cyan' }) {
  const colors = {
    emerald: 'bg-emerald-900/30 border-emerald-700/50 text-emerald-100',
    amber:   'bg-amber-900/30 border-amber-700/50 text-amber-100',
    cyan:    'bg-cyan-900/30 border-cyan-700/50 text-cyan-100',
  };
  return (
    <div className={`rounded border p-3 ${colors[color]}`}>
      <div className="flex items-center gap-1.5 text-xs opacity-80 mb-1">{icon}{label}</div>
      <div className="font-mono text-lg font-bold">{value}</div>
    </div>
  );
}

function CompareRow({
  label, rp, naive,
}: { label: string; rp: string; naive: string }) {
  return (
    <div className="flex items-center justify-between border-b border-slate-800 pb-1.5">
      <span className="text-slate-400">{label}</span>
      <div className="flex items-center gap-3 font-mono">
        <span className="text-violet-300">{rp}</span>
        <span className="text-slate-600">vs</span>
        <span className="text-slate-400">{naive}</span>
      </div>
    </div>
  );
}