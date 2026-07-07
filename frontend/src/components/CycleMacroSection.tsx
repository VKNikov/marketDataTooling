/**
 * Cycle Macro Overlay (Phase 8) — situate BTC's price cycle within the
 * macro backdrop.
 *
 * Pulls /api/btc/macro-context which returns:
 *   - macros.{cpi,fedfunds,dxy}: latest value + 1Y/5Y change + status
 *   - regime: combined fed / inflation / dollar stance + BTC tailwind verdict
 *   - correlations: BTC vs each macro over 3m / 12m / full-period windows
 *   - timeseries: aligned monthly BTC + macro series for charting
 *
 * The UI shows:
 *   1. Top verdict panel (regime badge + interpretation)
 *   2. 3 macro KPI cards (CPI / Fed Funds / DXY) with status pill
 *   3. 3 dual-axis line charts (BTC + macro overlaid)
 *   4. Correlation table (BTC vs 3 macros × 3 windows)
 */
import { useEffect, useState } from 'react';
import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  ChartOptions,
} from 'chart.js';
import {
  Globe, AlertCircle, RefreshCw, TrendingUp, TrendingDown,
  Activity, DollarSign, Percent, Minus,
} from 'lucide-react';
import { apiService, BTCMacroContextResponse } from '../api/api';
import { MetricInfo } from './tooltips';

ChartJS.register(
  CategoryScale, LinearScale, PointElement, LineElement,
  Title, Tooltip, Legend
);

// --- Color helpers ----------------------------------------------------------

const STATUS_COLOR: Record<string, string> = {
  // CPI / inflation
  low: '#60a5fa', normal: '#34d399', elevated: '#fbbf24', high: '#ef4444',
  // Fed stance
  cutting: '#34d399', holding: '#94a3b8', hiking: '#fbbf24', hiking_aggressive: '#ef4444',
  // Dollar
  weakening: '#34d399', stable: '#94a3b8', strengthening: '#fbbf24', strong: '#ef4444',
  // misc
  unknown: '#6b7280', insufficient_data: '#6b7280', no_data: '#6b7280',
};

const TAILWIND_COLOR: Record<string, string> = {
  strong_positive: '#10b981', moderate_positive: '#34d399',
  neutral: '#94a3b8',
  moderate_negative: '#f97316', strong_negative: '#ef4444',
};

function formatBigNum(n: number | null | undefined, prefix = '', suffix = ''): string {
  if (n == null || Number.isNaN(n)) return '—';
  const abs = Math.abs(n);
  if (abs >= 1e12) return `${prefix}${(n / 1e12).toFixed(2)}T${suffix}`;
  if (abs >= 1e9)  return `${prefix}${(n / 1e9).toFixed(2)}B${suffix}`;
  if (abs >= 1e6)  return `${prefix}${(n / 1e6).toFixed(2)}M${suffix}`;
  if (abs >= 1e3)  return `${prefix}${n.toLocaleString(undefined, { maximumFractionDigits: 0 })}${suffix}`;
  if (abs >= 10)   return `${prefix}${n.toFixed(1)}${suffix}`;
  return `${prefix}${n.toFixed(2)}${suffix}`;
}

function formatPct(n: number | null | undefined, digits = 1): string {
  if (n == null || Number.isNaN(n)) return '—';
  return `${n >= 0 ? '+' : ''}${n.toFixed(digits)}%`;
}

function formatCorrelation(n: number | null | undefined): { text: string; color: string } {
  if (n == null || Number.isNaN(n)) return { text: '—', color: '#6b7280' };
  const abs = Math.abs(n);
  const sign = n >= 0 ? '+' : '';
  let color = '#94a3b8';
  if (abs >= 0.7) color = n > 0 ? '#34d399' : '#ef4444';
  else if (abs >= 0.4) color = n > 0 ? '#60a5fa' : '#fbbf24';
  else color = '#94a3b8';
  return { text: `${sign}${n.toFixed(2)}`, color };
}

// --- Main component --------------------------------------------------------

export default function CycleMacroSection() {
  const [data, setData] = useState<BTCMacroContextResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const d = await apiService.getBTCMacroContext('5y');
      setData(d);
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to load macro context');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12 text-slate-400">
        <Activity className="w-6 h-6 animate-spin mr-2" /> Loading macro context…
      </div>
    );
  }
  if (error) {
    return (
      <div className="bg-red-900/40 border border-red-700 rounded p-4 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-red-300 flex-shrink-0 mt-0.5" />
        <div>
          <div className="font-medium text-red-200">Failed to load macro context</div>
          <div className="text-sm text-red-300 mt-1">{error}</div>
          <button onClick={load} className="mt-2 text-xs underline text-red-200 hover:text-red-100">
            Retry
          </button>
        </div>
      </div>
    );
  }
  if (!data) return null;

  const { macros, regime, correlations, timeseries, btc_price_latest_usd } = data;

  return (
    <div className="space-y-6">
      {/* Header line */}
      <div className="flex items-center justify-between">
        <h3 className="font-semibold inline-flex items-center gap-2">
          <Globe className="w-4 h-4 text-blue-400" />
          Macro Context
          <MetricInfo metric="btc_macro_overview" idSuffix="btc-macro" />
        </h3>
        <button
          onClick={load}
          className="text-slate-400 hover:text-slate-200"
          title="Refresh"
        >
          <RefreshCw className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Regime verdict panel */}
      <RegimePanel
        headline={regime.headline}
        verdict={regime.verdict}
        tailwind={regime.btc_tailwind}
        score={regime.score}
        interpretation={regime.interpretation}
        fedStatus={regime.fed_stance}
        inflationStatus={regime.inflation_regime}
        dollarStatus={regime.dollar_regime}
        btcPrice={btc_price_latest_usd}
      />

      {/* 3 macro KPI cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {macros.cpi && <MacroKpiCard icon={<Percent className="w-4 h-4" />} title="CPI (Inflation)" tooltip="cpi_macro" macro={macros.cpi} changeField="change_1y_pct" changeLabel="1Y change" />}
        {macros.fedfunds && <MacroKpiCard icon={<DollarSign className="w-4 h-4" />} title="Fed Funds Rate" tooltip="fedfunds_macro" macro={macros.fedfunds} changeField="change_1y_pp" changeLabel="1Y change (pp)" />}
        {macros.dxy && <MacroKpiCard icon={<Globe className="w-4 h-4" />} title="USD Index (DXY)" tooltip="dxy_macro" macro={macros.dxy} changeField="change_1y_pct" changeLabel="1Y change" />}
      </div>

      {/* 3 dual-axis charts */}
      <DualAxisChart
        title="BTC vs CPI (YoY %)"
        subtitle="Inflation regime · higher CPI = tighter real conditions"
        tooltipKey="btc_macro_chart"
        btcData={timeseries.btc_price}
        macroData={timeseries.cpi_yoy_pct}
        btcLabel="BTC price (USD)"
        macroLabel="CPI YoY %"
        btcColor="#f97316"   // orange
        macroColor="#a78bfa"  // violet
        btcFormatter={(v) => formatBigNum(v, '$')}
        macroFormatter={(v) => `${v.toFixed(1)}%`}
      />
      <DualAxisChart
        title="BTC vs Fed Funds Rate"
        subtitle="Rate cycle · cutting = historically bullish for BTC"
        tooltipKey="btc_macro_chart"
        btcData={timeseries.btc_price}
        macroData={timeseries.fedfunds}
        btcLabel="BTC price (USD)"
        macroLabel="Fed Funds (%)"
        btcColor="#f97316"
        macroColor="#60a5fa"  // blue
        btcFormatter={(v) => formatBigNum(v, '$')}
        macroFormatter={(v) => `${v.toFixed(2)}%`}
      />
      <DualAxisChart
        title="BTC vs Trade-Weighted USD"
        subtitle="Dollar strength · weaker USD = typically BTC tailwind"
        tooltipKey="btc_macro_chart"
        btcData={timeseries.btc_price}
        macroData={timeseries.dxy}
        btcLabel="BTC price (USD)"
        macroLabel="USD index"
        btcColor="#f97316"
        macroColor="#10b981"  // emerald
        btcFormatter={(v) => formatBigNum(v, '$')}
        macroFormatter={(v) => v.toFixed(1)}
      />

      {/* Correlations table */}
      <CorrelationTable correlations={correlations} />
    </div>
  );
}

// --- Sub-components --------------------------------------------------------

function RegimePanel({
  headline, verdict, tailwind, score, interpretation,
  fedStatus, inflationStatus, dollarStatus, btcPrice,
}: {
  headline: string;
  verdict: string;
  tailwind: string;
  score: number;
  interpretation: string;
  fedStatus: string;
  inflationStatus: string;
  dollarStatus: string;
  btcPrice: number;
}) {
  const color = TAILWIND_COLOR[tailwind] ?? '#94a3b8';
  const verdictLabel: Record<string, string> = {
    strong_tailwind: 'Strong macro tailwind',
    tailwind:        'Mild macro tailwind',
    neutral:         'Neutral macro mix',
    headwind:        'Mild macro headwind',
    strong_headwind: 'Strong macro headwind',
  };
  return (
    <div
      className="bg-slate-800 border rounded-lg p-5"
      style={{ borderColor: color, borderTopWidth: 3 }}
    >
      <div className="flex items-center gap-3 mb-2 flex-wrap">
        <Globe className="w-5 h-5" style={{ color }} />
        <h3 className="text-base font-bold text-slate-100">Macro Regime</h3>
        <span
          className="px-2.5 py-0.5 rounded-full text-xs font-semibold"
          style={{ backgroundColor: `${color}33`, color }}
        >
          {verdictLabel[verdict] ?? verdict}
        </span>
        <span className="ml-auto text-xs text-slate-400">
          BTC {formatBigNum(btcPrice, '$')} · regime score {score >= 0 ? '+' : ''}{score}
        </span>
      </div>
      <div className="text-sm text-slate-200 mb-3">{headline}</div>
      <div className="text-sm text-slate-300">{interpretation}</div>
      <div className="mt-3 grid grid-cols-3 gap-3 text-xs">
        <div className="bg-slate-900/50 rounded p-2">
          <div className="text-slate-500 mb-1">Fed stance</div>
          <div className="font-medium" style={{ color: STATUS_COLOR[fedStatus] ?? '#94a3b8' }}>
            {fedStatus.replace(/_/g, ' ')}
          </div>
        </div>
        <div className="bg-slate-900/50 rounded p-2">
          <div className="text-slate-500 mb-1">Inflation</div>
          <div className="font-medium" style={{ color: STATUS_COLOR[inflationStatus] ?? '#94a3b8' }}>
            {inflationStatus}
          </div>
        </div>
        <div className="bg-slate-900/50 rounded p-2">
          <div className="text-slate-500 mb-1">Dollar</div>
          <div className="font-medium" style={{ color: STATUS_COLOR[dollarStatus] ?? '#94a3b8' }}>
            {dollarStatus}
          </div>
        </div>
      </div>
    </div>
  );
}

function MacroKpiCard({
  icon, title, tooltip, macro, changeField, changeLabel,
}: {
  icon: React.ReactNode;
  title: string;
  tooltip: string;
  macro: any;
  changeField: 'change_1y_pct' | 'change_1y_pp';
  changeLabel: string;
}) {
  const change = macro[changeField] as number | null;
  const isUp = (change ?? 0) > 0;
  const ChangeIcon = isUp ? TrendingUp : change != null && change < 0 ? TrendingDown : Minus;
  const changeColor = change == null
    ? '#6b7280'
    : changeField === 'change_1y_pp'
      // For Fed Funds, cutting = good (green)
      ? (change < 0 ? '#34d399' : change > 0 ? '#fbbf24' : '#94a3b8')
      : (change > 0 ? '#fbbf24' : change < 0 ? '#34d399' : '#94a3b8');

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
      <div className="flex items-center justify-between mb-1">
        <div className="text-xs text-slate-400 inline-flex items-center gap-1">
          {icon}
          <span>{title}</span>
          <MetricInfo metric={tooltip} idSuffix="btc-macro-card" />
        </div>
        <span
          className="text-[10px] px-1.5 py-0.5 rounded font-semibold uppercase"
          style={{
            backgroundColor: `${STATUS_COLOR[macro.status] ?? '#6b7280'}33`,
            color: STATUS_COLOR[macro.status] ?? '#94a3b8',
          }}
        >
          {macro.status}
        </span>
      </div>
      <div className="text-2xl font-bold text-slate-100">{macro.latest_value_display}</div>
      <div className="text-xs text-slate-500 mt-1">as of {macro.latest_date}</div>
      <div className="mt-2 flex items-center gap-1.5 text-xs">
        <ChangeIcon className="w-3.5 h-3.5" style={{ color: changeColor }} />
        <span style={{ color: changeColor }}>
          {changeField === 'change_1y_pp' && change != null
            ? `${change >= 0 ? '+' : ''}${change.toFixed(2)}pp`
            : formatPct(change)}
        </span>
        <span className="text-slate-500">{changeLabel}</span>
      </div>
      {macro.yoy_pct != null && (
        <div className="mt-1 text-xs text-slate-400">
          YoY: <span className="text-slate-200">{macro.yoy_pct >= 0 ? '+' : ''}{macro.yoy_pct.toFixed(2)}%</span>
        </div>
      )}
    </div>
  );
}

function DualAxisChart({
  title, subtitle, tooltipKey, btcData, macroData,
  btcLabel, macroLabel, btcColor, macroColor,
  btcFormatter, macroFormatter,
}: {
  title: string;
  subtitle: string;
  tooltipKey: string;
  btcData: { date: string; value: number | null }[];
  macroData: { date: string; value: number | null }[];
  btcLabel: string;
  macroLabel: string;
  btcColor: string;
  macroColor: string;
  btcFormatter: (v: number) => string;
  macroFormatter: (v: number) => string;
}) {
  // Align both series by date — use intersection of non-null dates
  const btcMap = new Map(btcData.filter(p => p.value != null).map(p => [p.date, p.value as number]));
  const macroMap = new Map(macroData.filter(p => p.value != null).map(p => [p.date, p.value as number]));
  const commonDates = Array.from(btcMap.keys())
    .filter(d => macroMap.has(d))
    .sort();

  const chartData = {
    labels: commonDates,
    datasets: [
      {
        label: btcLabel,
        data: commonDates.map(d => btcMap.get(d) ?? null),
        borderColor: btcColor,
        backgroundColor: btcColor + '22',
        yAxisID: 'y',
        tension: 0.25,
        pointRadius: 0,
        borderWidth: 2,
      },
      {
        label: macroLabel,
        data: commonDates.map(d => macroMap.get(d) ?? null),
        borderColor: macroColor,
        backgroundColor: macroColor + '22',
        yAxisID: 'y1',
        tension: 0.25,
        pointRadius: 0,
        borderWidth: 2,
        borderDash: [4, 4],
      },
    ],
  };

  const options: ChartOptions<'line'> = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: { display: true, labels: { color: '#cbd5e1', boxWidth: 12 } },
      tooltip: {
        backgroundColor: '#0f172a',
        titleColor: '#e2e8f0',
        bodyColor: '#cbd5e1',
        borderColor: '#334155',
        borderWidth: 1,
        callbacks: {
          label: (ctx) => {
            const v = ctx.parsed.y;
            if (v == null) return `${ctx.dataset.label}: —`;
            const formatted = ctx.dataset.yAxisID === 'y' ? btcFormatter(v) : macroFormatter(v);
            return `${ctx.dataset.label}: ${formatted}`;
          },
        },
      },
    },
    scales: {
      x: {
        ticks: { color: '#94a3b8', maxTicksLimit: 8 },
        grid: { color: '#1e293b' },
      },
      y: {
        position: 'left' as const,
        ticks: { color: btcColor, callback: (v) => btcFormatter(Number(v)) },
        grid: { color: '#1e293b' },
      },
      y1: {
        position: 'right' as const,
        ticks: { color: macroColor, callback: (v) => macroFormatter(Number(v)) },
        grid: { display: false },
      },
    },
  };

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-5">
      <div className="flex items-center justify-between mb-3">
        <div>
          <h3 className="font-semibold inline-flex items-center gap-2">
            {title}
            <MetricInfo metric={tooltipKey} idSuffix="btc-macro-chart" />
          </h3>
          <div className="text-xs text-slate-500 mt-0.5">{subtitle}</div>
        </div>
        <div className="text-xs text-slate-400 inline-flex items-center gap-2">
          <span className="inline-flex items-center gap-1">
            <span className="w-3 h-0.5" style={{ backgroundColor: btcColor }} />
            BTC
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="w-3 h-0.5" style={{ backgroundColor: macroColor, borderTop: '1px dashed' }} />
            Macro
          </span>
        </div>
      </div>
      <div className="h-56">
        {commonDates.length > 1
          ? <Line data={chartData} options={options} />
          : <div className="text-slate-500 text-sm flex items-center justify-center h-full">Not enough overlapping data</div>
        }
      </div>
    </div>
  );
}

function CorrelationTable({ correlations }: { correlations: BTCMacroContextResponse['correlations'] }) {
  const rows: Array<{ label: string; key: 'btc_vs_cpi' | 'btc_vs_fedfunds' | 'btc_vs_dxy' }> = [
    { label: 'BTC vs CPI YoY %',     key: 'btc_vs_cpi' },
    { label: 'BTC vs Fed Funds',     key: 'btc_vs_fedfunds' },
    { label: 'BTC vs USD (DXY)',     key: 'btc_vs_dxy' },
  ];

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-5">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-semibold inline-flex items-center gap-2">
          BTC ↔ Macro Correlations
          <MetricInfo metric="btc_macro_correlation" idSuffix="btc-macro-corr" />
        </h3>
        <span className="text-xs text-slate-500">Pearson on monthly returns · −1=inverse, +1=parallel</span>
      </div>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-xs text-slate-500 border-b border-slate-700">
            <th className="text-left py-2 font-medium">Pair</th>
            <th className="text-right py-2 font-medium">3M</th>
            <th className="text-right py-2 font-medium">12M</th>
            <th className="text-right py-2 font-medium">Full period</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(row => {
            const c = correlations[row.key] as { '3m': number | null; '12m': number | null; full: number | null };
            const c3 = formatCorrelation(c['3m']);
            const c12 = formatCorrelation(c['12m']);
            const cF = formatCorrelation(c.full);
            return (
              <tr key={row.key} className="border-b border-slate-700/50 last:border-b-0">
                <td className="py-2 text-slate-200">{row.label}</td>
                <td className="py-2 text-right font-mono" style={{ color: c3.color }}>{c3.text}</td>
                <td className="py-2 text-right font-mono" style={{ color: c12.color }}>{c12.text}</td>
                <td className="py-2 text-right font-mono" style={{ color: cF.color }}>{cF.text}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <div className="mt-3 text-xs text-slate-500">
        Strong correlations (|r| ≥ 0.7) are highlighted in color. Mid-range (0.4–0.7) is also flagged.
        3M window is volatile with only ~3 monthly observations — treat with caution.
      </div>
    </div>
  );
}