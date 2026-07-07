import { useState, useEffect } from 'react';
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
  Filler,
  ChartOptions,
} from 'chart.js';
import { apiService, BTCOnchainResponse, BTCOnchainMetric } from '../api/api';
import { Activity, AlertCircle, RefreshCw, Cpu, Layers as LayersIcon, Coins } from 'lucide-react';
import { MetricInfo } from './tooltips';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler,
);

/**
 * Network Health section — Bitcoin's on-chain state.
 *
 * Three series from blockchain.com (free public charts):
 *   - hash-rate       (TH/s)        network security
 *   - difficulty      (block diff)  mining competition (halving-driven)
 *   - miners-revenue  (USD)         miner profitability proxy
 *
 * Plus live block height from mempool.space.
 */

interface MetricDisplay {
  title: string;
  icon: React.ReactNode;
  tooltip: string;
  accent: string;
  formatLatest: (v: number | null) => string;
  axisLabel: string;
  formatTick: (v: number) => string;
}

const METRICS: Record<string, MetricDisplay> = {
  'hash-rate': {
    title: 'Hash Rate',
    icon: <Cpu className="w-4 h-4" />,
    tooltip: 'hash_rate',
    accent: '#60a5fa',
    formatLatest: (v) => v == null ? '—' : `${(v / 1e6).toFixed(2)} EH/s`,
    axisLabel: 'EH/s',
    formatTick: (v) => `${(v / 1e6).toFixed(0)}`,
  },
  'difficulty': {
    title: 'Difficulty',
    icon: <LayersIcon className="w-4 h-4" />,
    tooltip: 'difficulty',
    accent: '#a78bfa',
    formatLatest: (v) => v == null ? '—' : `${(v / 1e12).toFixed(2)} T`,
    axisLabel: 'T',
    formatTick: (v) => `${(v / 1e12).toFixed(0)}`,
  },
  'miners-revenue': {
    title: 'Miners Revenue',
    icon: <Coins className="w-4 h-4" />,
    tooltip: 'miners_revenue',
    accent: '#34d399',
    formatLatest: (v) => v == null ? '—' : `$${(v / 1e6).toFixed(2)}M / day`,
    axisLabel: 'M$',
    formatTick: (v) => `${(v / 1e6).toFixed(0)}`,
  },
};

export default function NetworkHealthSection() {
  const [data, setData] = useState<BTCOnchainResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const d = await apiService.getBTCOnchain('5years');
      setData(d);
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to load on-chain data');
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
        <Activity className="w-6 h-6 animate-spin mr-2" /> Loading on-chain data…
      </div>
    );
  }
  if (error) {
    return (
      <div className="bg-red-900/40 border border-red-700 rounded p-4 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-red-300 flex-shrink-0 mt-0.5" />
        <div>
          <div className="font-medium text-red-200">Failed to load on-chain data</div>
          <div className="text-sm text-red-300 mt-1">{error}</div>
          <button onClick={load} className="mt-2 text-xs underline text-red-200 hover:text-red-100">
            Retry
          </button>
        </div>
      </div>
    );
  }
  if (!data) return null;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h3 className="font-semibold inline-flex items-center gap-2">
          Network Health
          <MetricInfo metric="network_health_overview" idSuffix="btc-network" />
        </h3>
        <div className="flex items-center gap-3">
          <span className="text-xs text-slate-400">
            block height: <span className="text-slate-200 font-medium">{data.current_block_height?.toLocaleString() ?? '—'}</span>
          </span>
          <button onClick={load} className="text-slate-400 hover:text-slate-200" title="Refresh">
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* 3 snapshot cards row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {(['hash-rate', 'difficulty', 'miners-revenue'] as const).map(key => {
          const m = METRICS[key];
          const s = data.series[key];
          return (
            <div key={key} className="bg-slate-800 border border-slate-700 rounded-lg p-4">
              <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">
                {m.icon}
                {m.title}
                <MetricInfo metric={m.tooltip} idSuffix="btc-network" />
              </div>
              <div className="text-2xl font-bold" style={{ color: m.accent }}>
                {m.formatLatest(s.latest_value)}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                as of {s.latest_date ?? '—'} · source: {data.source}
              </div>
              {s.error && (
                <div className="text-xs text-red-400 mt-1">⚠ {s.error}</div>
              )}
            </div>
          );
        })}
      </div>

      {/* 3 Line charts */}
      {(['hash-rate', 'difficulty', 'miners-revenue'] as const).map(key => {
        const m = METRICS[key];
        const s = data.series[key];
        return (
          <ChartPanel
            key={key}
            title={m.title}
            subtitle={`${m.axisLabel} over ${data.timespan}`}
            tooltip={m.tooltip}
            accent={m.accent}
            series={s}
            formatTick={m.formatTick}
          />
        );
      })}

      {/* Footer interpretation */}
      <div className="text-sm text-slate-400 italic">
        Hash rate and difficulty tend to rise over time (more miners, more competition).
        Spikes in miners revenue often coincide with bull runs (high fees). Sharp drops in
        hash rate can signal miner capitulation — historically a bottom signal.
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

interface ChartPanelProps {
  title: string;
  subtitle: string;
  tooltip: string;
  accent: string;
  series: BTCOnchainMetric;
  formatTick: (v: number) => string;
}

function ChartPanel({ title, subtitle, tooltip, accent, series, formatTick }: ChartPanelProps) {
  const chartData = {
    labels: series.history.map(h => h.date),
    datasets: [
      {
        label: title,
        data: series.history.map(h => h.value),
        borderColor: accent,
        backgroundColor: hexToRgba(accent, 0.12),
        fill: true,
        tension: 0.25,
        pointRadius: 0,
        borderWidth: 2,
      },
    ],
  };

  const chartOptions: ChartOptions<'line'> = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: { display: false },
      tooltip: {
        backgroundColor: '#0f172a',
        titleColor: '#e2e8f0',
        bodyColor: '#cbd5e1',
        borderColor: '#334155',
        borderWidth: 1,
      },
    },
    scales: {
      x: {
        ticks: { color: '#94a3b8', maxTicksLimit: 8 },
        grid: { color: '#1e293b' },
      },
      y: {
        ticks: {
          color: '#94a3b8',
          callback: (v) => formatTick(Number(v)),
        },
        grid: { color: '#1e293b' },
      },
    },
  };

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
      <div className="flex items-center justify-between mb-3">
        <h4 className="font-semibold inline-flex items-center gap-2">
          {title}
          <MetricInfo metric={tooltip} idSuffix="btc-network" />
        </h4>
        <span className="text-xs text-slate-400">{subtitle} · {series.history.length} pts</span>
      </div>
      <div className="h-48">
        {series.history.length === 0 ? (
          <div className="h-full flex items-center justify-center text-slate-500 text-sm">
            no data
          </div>
        ) : (
          <Line data={chartData} options={chartOptions} />
        )}
      </div>
    </div>
  );
}

function hexToRgba(hex: string, alpha: number): string {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}