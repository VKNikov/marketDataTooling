import { useEffect, useMemo, useState } from 'react';
import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
  Title,
  Tooltip as ChartTooltip,
  Legend,
  ChartOptions,
} from 'chart.js';
import {
  Activity, AlertCircle, RefreshCw, TrendingUp, Globe2, BarChart3, Layers,
} from 'lucide-react';
import {
  apiService,
  CycleMacroContextResponse,
} from '../api/api';
import { MetricInfo } from './tooltips';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
  Title,
  ChartTooltip,
  Legend,
);

type MacroKey = 'cpi' | 'fedfunds' | 'dxy';

const MACRO_DEFS: Record<MacroKey, { label: string; color: string; description: string; tooltipId: string }> = {
  cpi:      { label: 'CPI (inflation)',     color: 'rgba(249, 115, 22, 0.85)',  description: 'index',          tooltipId: 'cpi_macro' },
  fedfunds: { label: 'Fed Funds Rate',      color: 'rgba(59, 130, 246, 0.85)',  description: 'percent',        tooltipId: 'fedfunds_macro' },
  dxy:      { label: 'Trade-Wtd USD (DXY)', color: 'rgba(168, 85, 247, 0.85)',  description: 'index',          tooltipId: 'dxy_macro' },
};

const CORR_WINDOWS = ['3m', '12m', 'full'] as const;

/**
 * Cycle Macro Overlay — port of Phase 8 /api/cycles/macro-context.
 *
 * Works for any yfinance ticker (BTC-USD, ^GSPC, GC=F, TLT, …). Combines
 * the chosen asset's monthly returns with three FRED macro series (CPI,
 * FEDFUNDS, DXY_FRED via DTWEXBGS) on a common monthly axis. Surfaces:
 *
 *   * Latest CPI / Fed Funds / DXY readouts (KPI tiles)
 *   * Regime verdict (Fed stance + inflation + dollar → tailwind/headwind/mixed)
 *   * Correlation matrix: 3 windows × 3 macro series
 *   * Dual-axis chart: chosen asset's monthly price + selected macro
 *
 * Note: correlation labels in the backend JSON still say "btc_vs_cpi" etc.
 * — that's an artifact of reusing btc_macro helpers. The math is on the
 * asset you picked at the top of the Cycles tab.
 */
export default function CyclesMacroSection({
  symbol, period,
}: { symbol: string; period: string }) {
  const [data,    setData]    = useState<CycleMacroContextResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState<string | null>(null);
  const [macroOn, setMacroOn] = useState<MacroKey>('fedfunds');

  useEffect(() => {
    setLoading(true);
    setError(null);
    apiService.getCycleMacroContext(symbol, period)
      .then((d) => setData(d))
      .catch((e) => setError(e?.response?.data?.detail || e?.message || 'Macro fetch failed'))
      .finally(() => setLoading(false));
  }, [symbol, period]);

  const { lineData, lineOpts } = useMemo(() => {
    if (!data) return { lineData: null, lineOpts: null };
    const ts = data.timeseries || {};
    const common = ts.common_index || [];
    if (!common.length) return { lineData: null, lineOpts: null };

    // Price series on the left axis
    const priceSeries = (ts.price || []).filter((p) => p.value != null);
    const priceMap = new Map(priceSeries.map((p) => [p.date, p.value as number]));
    const priceAligned = common.map((d) => priceMap.get(d) ?? null);

    // Macro series on the right axis (selected macro)
    const macroKey = macroOn === 'cpi' ? 'cpi_level' : macroOn;
    const macroSeriesRaw = (ts as any)[macroKey] || [];
    const macroMap = new Map(macroSeriesRaw.map((p: any) => [p.date, p.value]));
    const macroAligned = common.map((d: string) => macroMap.get(d) ?? null);

    const color = MACRO_DEFS[macroOn].color;

    const lineData: any = {
      labels: common,
      datasets: [
        {
          label: `${symbol} price (USD)`,
          data: priceAligned,
          yAxisID: 'yPrice',
          borderColor: 'rgba(34, 211, 238, 0.9)',  // cyan
          backgroundColor: 'rgba(34, 211, 238, 0.15)',
          borderWidth: 1.5,
          pointRadius: 0,
          tension: 0.15,
          fill: false,
        },
        {
          label: MACRO_DEFS[macroOn].label,
          data: macroAligned,
          yAxisID: 'yMacro',
          borderColor: color,
          backgroundColor: color.replace(/0\.85/, '0.15'),
          borderWidth: 1.5,
          pointRadius: 0,
          tension: 0.15,
          fill: false,
          borderDash: [4, 3],
        },
      ],
    };

    const lineOpts: ChartOptions<any> = {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { position: 'top', labels: { color: '#cbd5e1', boxWidth: 14, font: { size: 11 } } },
        title: {
          display: true,
          text: `${symbol} vs ${MACRO_DEFS[macroOn].label} (monthly, resampled)`,
          color: '#e2e8f0',
          font: { size: 12, weight: 'bold' },
        },
        tooltip: {
          callbacks: {
            title: (items: any[]) => items[0]?.label || '',
            label: (ctx: any) => {
              const v = ctx.parsed.y;
              if (v == null) return '';
              if (ctx.dataset.yAxisID === 'yPrice') return `  ${symbol}: $${v.toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
              return `  ${ctx.dataset.label}: ${v.toFixed(2)}`;
            },
          },
        },
      },
      scales: {
        x: { ticks: { color: '#64748b', maxTicksLimit: 10, font: { size: 10 } }, grid: { color: 'rgba(100, 116, 139, 0.15)' } },
        yPrice: { type: 'linear', position: 'left',  ticks: { color: '#67e8f9', font: { size: 10 } }, grid: { color: 'rgba(100, 116, 139, 0.15)' }, title: { display: true, text: 'Price (USD)', color: '#67e8f9', font: { size: 11 } } },
        yMacro: { type: 'linear', position: 'right', ticks: { color: '#a78bfa', font: { size: 10 } }, grid: { drawOnChartArea: false }, title: { display: true, text: MACRO_DEFS[macroOn].label, color: '#a78bfa', font: { size: 11 } } },
      },
    };
    return { lineData, lineOpts };
  }, [data, macroOn, symbol]);

  if (loading && !data) {
    return (
      <div className="flex items-center justify-center py-12 text-slate-400">
        <Activity className="w-6 h-6 animate-spin mr-2" />
        Loading macro overlay…
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-900/40 border border-red-700 rounded p-3 flex items-start gap-2 text-sm text-red-200">
        <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" /> {error}
      </div>
    );
  }

  if (!data) return null;

  const macros  = data.macros || {} as any;
  const regime  = data.regime || {} as any;
  const corr    = data.correlations || {} as any;

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-4 flex items-center justify-between flex-wrap gap-2">
        <h4 className="font-semibold inline-flex items-center gap-2">
          <Layers className="w-4 h-4 text-purple-400" />
          Macro overlay — {symbol}
          <MetricInfo metric="cycles_macro_overlay" idSuffix="cycles-macro" />
        </h4>
        <button
          onClick={() => {
            setLoading(true);
            apiService.getCycleMacroContext(symbol, period)
              .then((d) => setData(d))
              .finally(() => setLoading(false));
          }}
          className="text-slate-300 hover:text-cyan-300 flex items-center gap-1 text-sm bg-cyan-700/30 border border-cyan-700/50 rounded px-3 py-1 disabled:opacity-40"
          disabled={loading}
        >
          {loading ? <Activity className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5" />}
          Refresh
        </button>
      </div>

      {/* Price + as-of */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <Card label={`${symbol} latest price`} value={`$${(data.price_latest || 0).toLocaleString(undefined, { maximumFractionDigits: 2 })}`} icon={<TrendingUp className="w-3.5 h-3.5 text-cyan-300" />} />
        <Card label="As of"               value={data.as_of || '—'} />
        <Card label="Data points"         value={String(data.data_points || 0)} />
        <Card label="Time axis"           value={`${(data.timeseries?.common_index || []).length} months (shared)`} icon={<BarChart3 className="w-3.5 h-3.5 text-amber-300" />} />
      </div>

      {/* Macro latest KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {(Object.keys(MACRO_DEFS) as MacroKey[]).map((k) => {
          const m: any = (macros as any)[k];
          const def = MACRO_DEFS[k];
          if (!m) {
            return (
              <div key={k} className="bg-slate-900/60 rounded border border-slate-700 p-3 opacity-60">
                <div className="text-xs text-slate-400 mb-1">{def.label}</div>
                <div className="text-sm text-slate-500">unavailable</div>
              </div>
            );
          }
          // CPI shows YoY% change, FEDFUNDS shows pp change, DXY shows %change
          const changeLabel =
            k === 'cpi'      ? `${(m.yoy_pct != null) ? `${m.yoy_pct > 0 ? '+' : ''}${m.yoy_pct.toFixed(2)}% YoY` : '—'}` :
            k === 'fedfunds' ? `${(m.change_1y_pp != null) ? `${m.change_1y_pp > 0 ? '+' : ''}${m.change_1y_pp.toFixed(2)} pp / 1y` : '—'}` :
                               `${(m.change_1y_pct != null) ? `${m.change_1y_pct > 0 ? '+' : ''}${m.change_1y_pct.toFixed(2)}% / 1y` : '—'}`;
          const statusColor =
            m.status === 'hot' || m.status === 'hiking_aggressive' || m.status === 'strong' ? 'text-red-400' :
            m.status === 'cutting' || m.status === 'cooling' || m.status === 'weak' ? 'text-emerald-400' :
            m.status === 'elevated' || m.status === 'hiking' || m.status === 'stable' ? 'text-amber-300' :
            'text-slate-300';
          return (
            <div key={k} className="bg-slate-900/60 rounded border border-slate-700 p-3">
              <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">
                <span className="inline-block w-2 h-2 rounded-sm" style={{ background: def.color }} />
                {def.label}
                <MetricInfo metric={def.tooltipId} idSuffix={`cycles-macro-${k}`} />
              </div>
              <div className="text-lg font-semibold text-slate-100">{m.latest_value_display || '—'}</div>
              <div className="text-xs text-slate-500 mb-1">as of {m.latest_date}</div>
              <div className={`text-xs font-mono ${statusColor}`}>
                {m.label || m.status} · {changeLabel}
              </div>
            </div>
          );
        })}
      </div>

      {/* Regime verdict */}
      {regime && (regime.headline || regime.verdict) && (
        <div className={`rounded-lg border p-4 ${regimeVerdictBg(regime.verdict)}`}>
          <div className="flex items-center gap-2 flex-wrap">
            <Globe2 className="w-5 h-5 text-purple-300" />
            <h5 className="font-semibold text-slate-100">
              Macro regime · {regime.verdict ? regime.verdict.toUpperCase() : '—'}
            </h5>
            <MetricInfo metric="cycles_macro_regime" idSuffix="cycles-macro-regime" />
          </div>
          <p className="text-sm text-slate-200 mt-2">{regime.headline || '—'}</p>
          {regime.interpretation && (
            <p className="text-xs text-slate-300 italic mt-2">{regime.interpretation}</p>
          )}
        </div>
      )}

      {/* Correlation matrix */}
      <div className="bg-slate-800/60 border border-slate-700 rounded-lg overflow-x-auto">
        <div className="px-4 pt-3 pb-2 flex items-center gap-2">
          <h5 className="font-semibold text-slate-100">Correlations (monthly returns)</h5>
          <MetricInfo metric="cycles_macro_correlations" idSuffix="cycles-macro-corr" />
        </div>
        <table className="w-full text-sm">
          <thead className="bg-slate-900 text-slate-400 text-xs">
            <tr>
              <th className="px-3 py-2 text-left">Macro series</th>
              {CORR_WINDOWS.map((w) => (
                <th key={w} className="px-3 py-2 text-right">{w.toUpperCase()}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700">
            {(Object.keys(MACRO_DEFS) as MacroKey[]).map((k) => {
              const triple: any = (corr as any)[`btc_vs_${k}`] || (corr as any)[`asset_vs_${k}`] || { '3m': null, '12m': null, full: null };
              const def = MACRO_DEFS[k];
              return (
                <tr key={k} className="hover:bg-slate-700/30">
                  <td className="px-3 py-2 text-slate-200 inline-flex items-center gap-2">
                    <span className="inline-block w-2 h-2 rounded-sm" style={{ background: def.color }} />
                    {def.label}
                  </td>
                  {CORR_WINDOWS.map((w) => {
                    const v = triple[w];
                    if (v == null) {
                      return <td key={w} className="px-3 py-2 text-right text-slate-500 font-mono">—</td>;
                    }
                    return (
                      <td key={w} className="px-3 py-2 text-right font-mono">
                        <CorrBadge value={v} />
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Macro selector + chart */}
      <div className="bg-slate-800/60 border border-slate-700 rounded-lg p-4 space-y-3">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h5 className="font-semibold text-slate-100 inline-flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-cyan-300" />
            Macro overlay chart
            <MetricInfo metric="cycles_macro_chart" idSuffix="cycles-macro-chart" />
          </h5>
          <div className="inline-flex rounded-md overflow-hidden border border-slate-700 shrink-0">
            {(Object.keys(MACRO_DEFS) as MacroKey[]).map((k) => (
              <button
                key={k}
                onClick={() => setMacroOn(k)}
                className={`px-3 py-1.5 text-xs font-medium transition-colors whitespace-nowrap ${
                  macroOn === k
                    ? 'bg-purple-500 text-slate-900'
                    : 'bg-slate-900 text-slate-400 hover:bg-slate-700 hover:text-slate-200'
                }`}
              >
                {k === 'cpi' ? 'CPI' : k === 'fedfunds' ? 'Fed Funds' : 'DXY'}
              </button>
            ))}
          </div>
        </div>
        {lineData && lineOpts ? (
          <div style={{ height: 360 }}>
            <Line data={lineData} options={lineOpts} />
          </div>
        ) : (
          <div className="text-sm text-slate-400 italic">No common monthly time axis available for this period.</div>
        )}
      </div>

      {/* Warning, if any */}
      {data.warning && (
        <div className="bg-amber-900/30 border border-amber-700 rounded p-3 text-xs text-amber-200">
          ⚠ {data.warning}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function Card({
  label, value, accent, icon,
}: {
  label: string;
  value: string;
  accent?: string;
  icon?: React.ReactNode;
}) {
  return (
    <div className="bg-slate-900/60 rounded border border-slate-700 p-3">
      <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">
        {icon}{label}
      </div>
      <div className={`text-lg font-semibold ${accent || 'text-slate-100'}`}>
        {value}
      </div>
    </div>
  );
}

function CorrBadge({ value }: { value: number }) {
  let color = 'bg-slate-700 text-slate-300';
  if (value >= 0.5)         color = 'bg-emerald-700/40 text-emerald-200';
  else if (value >= 0.2)    color = 'bg-emerald-900/40 text-emerald-300';
  else if (value <= -0.5)   color = 'bg-red-700/40 text-red-200';
  else if (value <= -0.2)   color = 'bg-red-900/40 text-red-300';
  else                      color = 'bg-slate-800 text-slate-300';
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-mono ${color}`}>
      {value > 0 ? '+' : ''}{value.toFixed(2)}
    </span>
  );
}

function regimeVerdictBg(verdict: string | undefined): string {
  const v = (verdict || '').toLowerCase();
  if (v.includes('tailwind') || v === 'positive') {
    return 'bg-emerald-900/30 border-emerald-700';
  }
  if (v.includes('headwind') || v === 'negative') {
    return 'bg-red-900/30 border-red-700';
  }
  return 'bg-slate-800 border-slate-700';
}
