import { useState, useEffect } from 'react';
import { Bar } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ChartOptions,
} from 'chart.js';
import { apiService, BTCCycleResponse } from '../api/api';
import { Activity, AlertCircle, RefreshCw, TrendingUp, TrendingDown, BarChart3 } from 'lucide-react';
import { MetricInfo } from './tooltips';

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);

/**
 * Cycle Risk section — proprietary open-data fair-value & risk framework.
 *
 * Surfaces all the cycle-level metrics the /api/btc/cycle endpoint computes
 * in one place: Mayer Multiple, 200-week MA, Pi Cycle Top proximity,
 * ATH/ATL distance, and realised volatility across three windows.
 */

const MAYER_COLOR: Record<string, string> = {
  bottom_buy: '#10b981',   // emerald
  fair: '#60a5fa',         // blue
  expensive: '#fbbf24',    // amber
  top_warning: '#ef4444',  // red
  insufficient_data: '#6b7280',
  unknown: '#6b7280',
};

const MA200W_COLOR: Record<string, string> = {
  extreme_below: '#10b981',
  below_floor: '#34d399',
  normal: '#60a5fa',
  above_typical: '#fbbf24',
  extreme_above: '#ef4444',
  insufficient_data: '#6b7280',
  no_data: '#6b7280',
};

const PI_COLOR: Record<string, string> = {
  far: '#60a5fa',
  normal: '#34d399',
  approach: '#fbbf24',
  top_signal: '#ef4444',
  post_top: '#f97316',
  insufficient_data: '#6b7280',
  unknown: '#6b7280',
};

export default function CycleRiskSection() {
  const [data, setData] = useState<BTCCycleResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const d = await apiService.getBTCCycle('5y');
      setData(d);
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to load cycle data');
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
        <Activity className="w-6 h-6 animate-spin mr-2" /> Loading cycle risk metrics…
      </div>
    );
  }
  if (error) {
    return (
      <div className="bg-red-900/40 border border-red-700 rounded p-4 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-red-300 flex-shrink-0 mt-0.5" />
        <div>
          <div className="font-medium text-red-200">Failed to load cycle risk</div>
          <div className="text-sm text-red-300 mt-1">{error}</div>
          <button onClick={load} className="mt-2 text-xs underline text-red-200 hover:text-red-100">
            Retry
          </button>
        </div>
      </div>
    );
  }
  if (!data) return null;

  const vol = data.volatility;
  const dist = data.distance;

  return (
    <div className="space-y-6">
      {/* Header line */}
      <div className="flex items-center justify-between">
        <h3 className="font-semibold inline-flex items-center gap-2">
          <BarChart3 className="w-4 h-4 text-orange-400" />
          Cycle Risk Indicators
          <MetricInfo metric="btc_risk_overview" idSuffix="btc-risk" />
        </h3>
        <button
          onClick={load}
          className="text-slate-400 hover:text-slate-200"
          title="Refresh"
        >
          <RefreshCw className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* 4 KPI cards row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <CycleMetricCard
          title="Mayer Multiple"
          tooltip="mayer_multiple"
          value={data.mayer_multiple.value}
          format="x"
          status={data.mayer_multiple.status}
          colorMap={MAYER_COLOR}
          subtitle={data.mayer_multiple.status}
          secondary={`200d MA: $${formatBigNum(data.mayer_multiple.ma_200d)}`}
        />
        <CycleMetricCard
          title="200-Week MA"
          tooltip="ma_200w"
          value={data.ma_200w.distance_pct}
          format="pct"
          status={data.ma_200w.status}
          colorMap={MA200W_COLOR}
          subtitle={data.ma_200w.status.replace(/_/g, ' ')}
          secondary={`MA: $${formatBigNum(data.ma_200w.ma_200w)}`}
        />
        <CycleMetricCard
          title="Pi Cycle Proximity"
          tooltip="pi_cycle_top"
          value={data.pi_cycle.top_proximity_pct}
          format="pct_to_top"
          status={data.pi_cycle.status}
          colorMap={PI_COLOR}
          subtitle={data.pi_cycle.status.replace(/_/g, ' ')}
          secondary={`111d: $${formatBigNum(data.pi_cycle.ma_111d)}`}
        />
        <CycleDistanceCard
          title="From ATH"
          tooltip="distance_from_ath"
          value={dist.distance_from_ath_pct}
          ath={dist.ath}
          athDate={dist.ath_date}
        />
      </div>

      {/* Volatility windows chart */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-5">
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-semibold inline-flex items-center gap-2">
            Realized Volatility windows
            <MetricInfo metric="realized_volatility" idSuffix="btc-risk" />
          </h3>
          <span className="text-xs text-slate-400">annualised · over BTC {data.period} history</span>
        </div>
        <div className="h-40">
          <Bar
            data={{
              labels: ['30 day', '90 day', '365 day'],
              datasets: [
                {
                  label: 'Volatility',
                  data: [vol.vol_30d ?? 0, vol.vol_90d ?? 0, vol.vol_365d ?? 0],
                  backgroundColor: [
                    volVolColor(vol.vol_30d),
                    volVolColor(vol.vol_90d),
                    volVolColor(vol.vol_365d),
                  ],
                  borderColor: 'rgba(255,255,255,0.2)',
                  borderWidth: 1,
                  borderRadius: 4,
                },
              ],
            }}
            options={volBarOpts}
          />
        </div>
        <p className="text-xs text-slate-500 mt-2">
          30d rising while 365d steady → recent volatility regime is hotter than the long-run average.
        </p>
      </div>

      {/* 3 deep-dive interpretation panels */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <DeepDivePanel
          title="Mayer Multiple — what it tells you"
          tooltip="mayer_multiple"
          accent={MAYER_COLOR[data.mayer_multiple.status] ?? '#6b7280'}
          status={data.mayer_multiple.status.replace(/_/g, ' ')}
          interpretation={data.mayer_multiple.interpretation}
          facts={[
            { k: 'Current', v: data.mayer_multiple.value != null ? `${data.mayer_multiple.value.toFixed(2)}×` : '—' },
            { k: 'Price vs 200d MA', v: data.mayer_multiple.ma_200d != null ? `${(((data.mayer_multiple.price! / data.mayer_multiple.ma_200d) - 1) * 100).toFixed(1)}%` : '—' },
            { k: 'BTC price', v: `$${formatBigNum(data.mayer_multiple.price)}` },
          ]}
        />
        <DeepDivePanel
          title="200-Week MA — the floor"
          tooltip="ma_200w"
          accent={MA200W_COLOR[data.ma_200w.status] ?? '#6b7280'}
          status={data.ma_200w.status.replace(/_/g, ' ')}
          interpretation={data.ma_200w.interpretation}
          facts={[
            { k: 'Distance', v: data.ma_200w.distance_pct != null ? `${data.ma_200w.distance_pct >= 0 ? '+' : ''}${data.ma_200w.distance_pct.toFixed(1)}%` : '—' },
            { k: '200w MA', v: `$${formatBigNum(data.ma_200w.ma_200w)}` },
            { k: 'Weeks of data', v: String(data.ma_200w.weeks_of_data ?? '—') },
          ]}
        />
        <DeepDivePanel
          title="Pi Cycle Top — proximity to historical top signal"
          tooltip="pi_cycle_top"
          accent={PI_COLOR[data.pi_cycle.status] ?? '#6b7280'}
          status={data.pi_cycle.status.replace(/_/g, ' ')}
          interpretation={data.pi_cycle.interpretation}
          facts={[
            { k: '111d MA', v: `$${formatBigNum(data.pi_cycle.ma_111d)}` },
            { k: '350d MA', v: `$${formatBigNum(data.pi_cycle.ma_350d)}` },
            { k: '2× 350d MA', v: `$${formatBigNum(data.pi_cycle.ma_350d_x2)}` },
          ]}
        />
      </div>

      {/* Distance from extremes */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-slate-800 border border-slate-700 rounded-lg p-5">
          <h3 className="font-semibold mb-3 inline-flex items-center gap-2">
            <TrendingDown className="w-4 h-4 text-red-400" />
            From All-Time-High
            <MetricInfo metric="distance_from_ath" idSuffix="btc-risk-ath" />
          </h3>
          <div className="flex items-baseline gap-3">
            <div className="text-4xl font-bold text-red-300">
              {dist.distance_from_ath_pct != null ? `${dist.distance_from_ath_pct.toFixed(1)}%` : '—'}
            </div>
            <div className="text-sm text-slate-400">
              since {dist.ath_date ?? '—'}
            </div>
          </div>
          <div className="text-sm text-slate-400 mt-2">
            ATH was <span className="text-slate-200 font-medium">${formatBigNum(dist.ath)}</span>.
            Today BTC trades {Math.abs(dist.distance_from_ath_pct ?? 0).toFixed(1)}% below it.
          </div>
        </div>
        <div className="bg-slate-800 border border-slate-700 rounded-lg p-5">
          <h3 className="font-semibold mb-3 inline-flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-emerald-400" />
            From All-Time-Low
            <MetricInfo metric="distance_from_atl" idSuffix="btc-risk-atl" />
          </h3>
          <div className="flex items-baseline gap-3">
            <div className="text-4xl font-bold text-emerald-300">
              {dist.distance_from_atl_pct != null ? `+${dist.distance_from_atl_pct.toFixed(1)}%` : '—'}
            </div>
            <div className="text-sm text-slate-400">
              since {dist.atl_date ?? '—'}
            </div>
          </div>
          <div className="text-sm text-slate-400 mt-2">
            ATL was <span className="text-slate-200 font-medium">${formatBigNum(dist.atl)}</span>.
            Today BTC is {(dist.distance_from_atl_pct ?? 0).toFixed(1)}× the price at the cycle bottom.
          </div>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

interface CycleMetricCardProps {
  title: string;
  tooltip: string;
  value: number | null;
  format: 'x' | 'pct' | 'pct_to_top';
  status: string;
  colorMap: Record<string, string>;
  subtitle: string;
  secondary?: string;
}

function CycleMetricCard({
  title,
  tooltip,
  value,
  format,
  status,
  colorMap,
  subtitle,
  secondary,
}: CycleMetricCardProps) {
  const color = colorMap[status] ?? '#6b7280';

  let display: string;
  let displayColor: string;
  if (value == null) {
    display = '—';
    displayColor = '#94a3b8';
  } else if (format === 'x') {
    display = `${value.toFixed(2)}×`;
    displayColor = color;
  } else if (format === 'pct') {
    display = `${value >= 0 ? '+' : ''}${value.toFixed(1)}%`;
    displayColor = color;
  } else {
    // pct_to_top: smaller = closer to top. Map to a position: 100% = far, 0% = top signal.
    display = `${value.toFixed(1)}%`;
    // Use a tertiary "distance to top" framing — green when far, red when near
    if (value <= 5) displayColor = '#ef4444';
    else if (value <= 20) displayColor = '#fbbf24';
    else displayColor = '#60a5fa';
  }

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
      <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">
        {title}
        <MetricInfo metric={tooltip} idSuffix="btc-risk" />
      </div>
      <div className="text-2xl font-bold mb-1" style={{ color: displayColor }}>
        {display}
      </div>
      <div className="text-xs" style={{ color }}>
        {subtitle}
      </div>
      {secondary && <div className="text-xs text-slate-500 mt-2">{secondary}</div>}
    </div>
  );
}

function CycleDistanceCard({
  title,
  tooltip,
  value,
  ath,
  athDate,
}: {
  title: string;
  tooltip: string;
  value: number | null;
  ath: number | null;
  athDate: string | null;
}) {
  const isDown = (value ?? 0) < 0;
  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
      <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">
        {title}
        <MetricInfo metric={tooltip} idSuffix="btc-risk-ath" />
      </div>
      <div className={`text-2xl font-bold mb-1 ${isDown ? 'text-red-300' : 'text-emerald-300'}`}>
        {value != null ? `${isDown ? '' : '+'}${value.toFixed(1)}%` : '—'}
      </div>
      <div className={`text-xs ${isDown ? 'text-red-400' : 'text-emerald-400'}`}>
        {isDown ? 'below' : 'above'} ATH
      </div>
      <div className="text-xs text-slate-500 mt-2">
        ATH ${formatBigNum(ath)} · {athDate ?? '—'}
      </div>
    </div>
  );
}

function DeepDivePanel({
  title,
  tooltip,
  accent,
  status,
  interpretation,
  facts,
}: {
  title: string;
  tooltip: string;
  accent: string;
  status: string;
  interpretation: string;
  facts: Array<{ k: string; v: string }>;
}) {
  return (
    <div
      className="bg-slate-800 border border-slate-700 rounded-lg overflow-hidden"
      style={{ borderTopColor: accent, borderTopWidth: 3 }}
    >
      <div className="p-4">
        <div className="text-xs uppercase tracking-wide text-slate-400 mb-1 inline-flex items-center gap-1">
          {title}
          <MetricInfo metric={tooltip} idSuffix="btc-risk-deep" />
        </div>
        <div
          className="text-sm font-semibold mb-2 capitalize"
          style={{ color: accent }}
        >
          {status}
        </div>
        <p className="text-sm text-slate-300 leading-relaxed mb-3">
          {interpretation}
        </p>
        <div className="space-y-1 text-xs">
          {facts.map(f => (
            <div key={f.k} className="flex justify-between border-t border-slate-700 pt-1">
              <span className="text-slate-400">{f.k}</span>
              <span className="text-slate-100 font-medium">{f.v}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatBigNum(v: number | null | undefined): string {
  if (v == null) return '—';
  if (v >= 1e9) return `${(v / 1e9).toFixed(2)}B`;
  if (v >= 1e6) return `${(v / 1e6).toFixed(2)}M`;
  if (v >= 1e3) return `${(v / 1e3).toFixed(2)}k`;
  return v.toFixed(2);
}

function volVolColor(v: number | null | undefined): string {
  if (v == null) return 'rgba(107, 114, 128, 0.6)';
  if (v < 25) return 'rgba(16, 185, 129, 0.85)';      // emerald
  if (v < 45) return 'rgba(251, 191, 36, 0.85)';      // amber
  if (v < 70) return 'rgba(249, 115, 22, 0.85)';      // orange
  return 'rgba(239, 68, 68, 0.85)';                   // red
}

const volBarOpts: ChartOptions<'bar'> = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: false },
    tooltip: {
      backgroundColor: '#0f172a',
      titleColor: '#e2e8f0',
      bodyColor: '#cbd5e1',
      borderColor: '#334155',
      borderWidth: 1,
      callbacks: {
        label: (ctx) => `${(ctx.parsed.y ?? 0).toFixed(1)}% annualised`,
      },
    },
  },
  scales: {
    x: {
      ticks: { color: '#94a3b8' },
      grid: { display: false },
    },
    y: {
      beginAtZero: true,
      ticks: {
        color: '#94a3b8',
        callback: (v) => `${v}%`,
      },
      grid: { color: '#1e293b' },
    },
  },
};
