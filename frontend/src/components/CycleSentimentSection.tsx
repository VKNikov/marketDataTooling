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
import { apiService, BTCSentimentResponse, BTCSentimentZone } from '../api/api';
import { Activity, AlertCircle, RefreshCw } from 'lucide-react';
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

/** Map a Fear & Greed zone to Tailwind color classes for the gauge / badges. */
function zoneClasses(zone: string | null | undefined): { bg: string; text: string; ring: string } {
  switch (zone) {
    case 'extreme_fear':
      return { bg: 'bg-red-900/40', text: 'text-red-300', ring: 'ring-red-500' };
    case 'fear':
      return { bg: 'bg-orange-900/40', text: 'text-orange-300', ring: 'ring-orange-500' };
    case 'neutral':
      return { bg: 'bg-slate-700/40', text: 'text-slate-200', ring: 'ring-slate-400' };
    case 'greed':
      return { bg: 'bg-emerald-900/40', text: 'text-emerald-300', ring: 'ring-emerald-500' };
    case 'extreme_greed':
      return { bg: 'bg-emerald-700/50', text: 'text-emerald-200', ring: 'ring-emerald-300' };
    default:
      return { bg: 'bg-slate-800', text: 'text-slate-300', ring: 'ring-slate-600' };
  }
}

/** Map a numeric value (0-100) to a zone label, matching alternative.me bands. */
function valueToZone(v: number): BTCSentimentZone['zone'] {
  if (v <= 24) return 'extreme_fear';
  if (v <= 49) return 'fear';
  if (v <= 54) return 'neutral';
  if (v <= 74) return 'greed';
  return 'extreme_greed';
}

export default function CycleSentimentSection() {
  const [data, setData] = useState<BTCSentimentResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const d = await apiService.getBTCSentiment(180);
      setData(d);
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to load sentiment data');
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
        <Activity className="w-6 h-6 animate-spin mr-2" /> Loading sentiment…
      </div>
    );
  }
  if (error) {
    return (
      <div className="bg-red-900/40 border border-red-700 rounded p-4 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-red-300 flex-shrink-0 mt-0.5" />
        <div>
          <div className="font-medium text-red-200">Failed to load Fear & Greed</div>
          <div className="text-sm text-red-300 mt-1">{error}</div>
          <button
            onClick={load}
            className="mt-2 text-xs underline text-red-200 hover:text-red-100"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }
  if (!data) return null;

  const zone = data.current_zone;
  const cls = zoneClasses(zone.zone);

  // Chart data — last 180 days of daily Fear & Greed
  const chartData = {
    labels: data.history.map(h => h.date),
    datasets: [
      {
        label: 'Fear & Greed',
        data: data.history.map(h => h.value),
        borderColor: '#a78bfa',
        backgroundColor: 'rgba(167, 139, 250, 0.15)',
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
        min: 0,
        max: 100,
        ticks: {
          color: '#94a3b8',
          stepSize: 25,
          callback: (v) => `${v}`,
        },
        grid: { color: '#1e293b' },
      },
    },
  };

  // 30-day average zone
  const avg30 = data.averages['30d'];
  const avg30Zone = avg30 != null ? valueToZone(avg30) : null;

  // 4 quadrant info chips
  const stat = (label: string, value: string | null, hint?: string) => (
    <div className="bg-slate-800 rounded border border-slate-700 p-3">
      <div className="text-xs text-slate-400 mb-1">{label}</div>
      <div className="text-lg font-semibold">{value ?? '—'}</div>
      {hint && <div className="text-xs text-slate-500 mt-0.5">{hint}</div>}
    </div>
  );

  return (
    <div className="space-y-6">
      {/* Headline: today + 30d average side-by-side */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className={`rounded-lg border-2 ${cls.bg} ring-2 ${cls.ring} p-5`}>
          <div className="flex items-center gap-2 mb-2">
            <span className="text-xs uppercase tracking-wide text-slate-400 inline-flex items-center gap-1">
              Today <MetricInfo metric="fear_greed_today" idSuffix="btc-sentiment" />
            </span>
          </div>
          <div className="flex items-baseline gap-3">
            <div className={`text-5xl font-bold ${cls.text}`}>{data.current_value}</div>
            <div className={`text-lg font-medium ${cls.text}`}>/ 100</div>
          </div>
          <div className={`mt-1 font-semibold ${cls.text}`}>{zone.label}</div>
          <p className="text-sm text-slate-300 mt-2">{zone.description}</p>
        </div>

        <div className="bg-slate-800 border border-slate-700 rounded-lg p-5">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs uppercase tracking-wide text-slate-400 inline-flex items-center gap-1">
              30-day average <MetricInfo metric="fear_greed_30d" idSuffix="btc-sentiment" />
            </span>
            <button
              onClick={load}
              className="text-slate-400 hover:text-slate-200"
              title="Refresh"
            >
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="flex items-baseline gap-3">
            <div className="text-5xl font-bold text-slate-100">
              {avg30 != null ? avg30.toFixed(1) : '—'}
            </div>
            <div className="text-lg text-slate-400">/ 100</div>
          </div>
          {avg30Zone && data.averages.zone_30d && (
            <div className="mt-1 font-semibold text-slate-200">
              {data.averages.zone_30d.label}
            </div>
          )}
          <p className="text-sm text-slate-400 mt-2">
            When the 30-day average sits in Extreme Fear, history shows it's typically a slow-burn buying zone.
          </p>
        </div>
      </div>

      {/* Stat strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {stat('7d avg', data.averages['7d']?.toFixed(1) ?? '—')}
        {stat('30d avg', data.averages['30d']?.toFixed(1) ?? '—')}
        {stat('90d avg', data.averages['90d']?.toFixed(1) ?? '—')}
        {stat('365d avg', data.averages['365d']?.toFixed(1) ?? '—')}
      </div>

      {/* History chart */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-semibold inline-flex items-center gap-2">
            Fear & Greed — last 6 months
            <MetricInfo metric="fear_greed_history" idSuffix="btc-sentiment" />
          </h3>
          <span className="text-xs text-slate-400">
            {data.data_points} data points · source: {data.source}
          </span>
        </div>
        <div className="h-56">
          <Line data={chartData} options={chartOptions} />
        </div>

        {/* Zone legend */}
        <div className="mt-4 flex flex-wrap gap-2 text-xs">
          {[
            ['extreme_fear', '0–24 Extreme Fear'],
            ['fear', '25–49 Fear'],
            ['neutral', '50–54 Neutral'],
            ['greed', '55–74 Greed'],
            ['extreme_greed', '75–100 Extreme Greed'],
          ].map(([z, label]) => {
            const c = zoneClasses(z);
            return (
              <span key={z} className={`px-2 py-0.5 rounded ${c.bg} ${c.text}`}>
                {label}
              </span>
            );
          })}
        </div>
      </div>

      {/* One-liner interpretation */}
      <div className="text-sm text-slate-400 italic">{data.interpretation}</div>
    </div>
  );
}