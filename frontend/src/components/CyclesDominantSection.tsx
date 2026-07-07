import { useEffect, useMemo, useState } from 'react';
import { Bar, Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  LogarithmicScale,
  BarElement,
  PointElement,
  LineElement,
  Filler,
  Title,
  Tooltip,
  Legend,
  ChartOptions,
} from 'chart.js';
import {
  Activity, AlertCircle, RefreshCw, Waves, Sparkles,
} from 'lucide-react';
import {
  apiService,
  CycleDominantCyclesResponse,
} from '../api/api';
import { MetricInfo } from './tooltips';

ChartJS.register(
  CategoryScale,
  LinearScale,
  LogarithmicScale,
  BarElement,
  PointElement,
  LineElement,
  Filler,
  Title,
  Tooltip,
  Legend,
);

/**
 * Dominant cycles — FFT-based spectral decomposition.
 *
 * Backend applies a Hann-windowed FFT to log-prices on the supplied
 * yfinance ticker, returns a list of dominant cycle periods (in
 * trading days) and a downsampled power spectrum.
 *
 * Useful periods to cross-reference:
 *   ~28 d   — Lunar cycle
 *   ~252 d  — Annual seasonality
 *   ~1000 d  — Kitchin inventory cycle (~3.3 yr)
 *   ~1461 d  — BTC halving / presidential cycle
 *   ~2300 d  — Juglar business cycle (~9.2 yr)
 */
export default function CyclesDominantSection({
  symbol, period,
}: { symbol: string; period: string }) {
  const [data, setData] = useState<CycleDominantCyclesResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    apiService.getCycleDominantCycles(symbol, period)
      .then(setData)
      .catch((e) => setError(e?.response?.data?.detail || e?.message || 'Failed to load'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [symbol, period]);

  // Chart: bar of detected cycles
  const chartData = useMemo(() => {
    if (!data?.cycles) return null;
    return {
      labels: data.cycles.map((c) => c.period_label),
      datasets: [
        {
          label: 'Share of total cycle power (%)',
          data: data.cycles.map((c) => c.share_pct),
          backgroundColor: data.cycles.map((_, i) =>
            ['#22d3ee', '#a78bfa', '#fbbf24', '#34d399', '#fb7185', '#60a5fa', '#f472b6', '#facc15'][i] || '#94a3b8'
          ),
          borderRadius: 4,
        },
      ],
    };
  }, [data]);

  // --- Spectrum chart data (raw vs Gaussian-smoothed) ---
  // MUST stay before early returns (Rules of Hooks).
  const spectrumChart = useMemo(() => {
    if (!data?.spectrum || data.spectrum.length === 0) return null;
    // The spectrum is on a linear period axis; log axis is shown in
    // the chart options so the user can see the full 5d..10y range.
    const labels = data.spectrum.map((p) => p.period_days);
    const sigma = data.smoothing?.sigma ?? 2;
    return {
      labels,
      datasets: [
        {
          label: 'Raw periodogram',
          data: data.spectrum.map((p) => p.power_raw),
          borderColor: 'rgba(148, 163, 184, 0.55)', // slate-400
          backgroundColor: 'rgba(148, 163, 184, 0)',
          borderWidth: 1,
          pointRadius: 0,
          tension: 0,
          fill: false,
        },
        {
          label: `Gaussian-smoothed (σ=${sigma.toFixed(2)})`,
          data: data.spectrum.map((p) => p.power),
          borderColor: '#22d3ee', // cyan
          backgroundColor: 'rgba(34, 211, 238, 0.18)',
          borderWidth: 2,
          pointRadius: 0,
          tension: 0.25,
          fill: true,
        },
      ],
    };
  }, [data]);

  const spectrumOpts: ChartOptions<'line'> = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { intersect: false, mode: 'index' },
    plugins: {
      legend: { display: true, labels: { color: '#cbd5e1', font: { size: 10 } } },
      tooltip: {
        backgroundColor: '#0f172a',
        titleColor: '#e2e8f0',
        bodyColor: '#cbd5e1',
        borderColor: '#334155',
        borderWidth: 1,
        callbacks: {
          title: (items) => `Period ≈ ${items[0]?.label} d`,
          label: (ctx) => {
            const v = ctx.parsed.y as number;
            return `${ctx.dataset?.label}: ${v.toExponential(2)}`;
          },
        },
      },
    },
    scales: {
      x: {
        type: 'logarithmic',
        title: {
          display: true,
          text: 'Period (days, log scale)',
          color: '#94a3b8',
          font: { size: 11 },
        },
        ticks: {
          color: '#94a3b8',
          font: { size: 10 },
          callback: (val) => {
            const v = Number(val);
            if (!Number.isFinite(v)) return '';
            if (v >= 365) return (v / 365.25).toFixed(1) + ' yr';
            if (v >= 30)  return (v / 30).toFixed(0) + ' mo';
            return v.toFixed(0) + ' d';
          },
        },
        grid: { color: 'rgba(30, 41, 59, 0.5)' },
      },
      y: {
        type: 'logarithmic',
        title: {
          display: true,
          text: 'Power (log)',
          color: '#94a3b8',
          font: { size: 11 },
        },
        ticks: { color: '#94a3b8', font: { size: 10 } },
        grid: { color: 'rgba(30, 41, 59, 0.5)' },
      },
    },
  };

  const chartOpts: ChartOptions<'bar'> = {
    indexAxis: 'y',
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
          label: (ctx) => `${(ctx.parsed.x as number).toFixed(2)}% of cycle power`,
        },
      },
    },
    scales: {
      x: {
        ticks: {
          color: '#94a3b8',
          font: { size: 10 },
          callback: (v) => `${v}%`,
        },
        grid: { color: '#1e293b' },
        title: {
          display: true,
          text: 'Share of cycle power',
          color: '#94a3b8',
          font: { size: 11 },
        },
      },
      y: {
        ticks: { color: '#cbd5e1', font: { size: 11 } },
        grid: { display: false },
      },
    },
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12 text-slate-400">
        <Activity className="w-6 h-6 animate-spin mr-2" /> Running FFT…
      </div>
    );
  }
  if (error) {
    return (
      <div className="bg-red-900/40 border border-red-700 rounded p-4 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-red-300 flex-shrink-0 mt-0.5" />
        <div>
          <div className="font-medium text-red-200">FFT failed</div>
          <div className="text-sm text-red-300 mt-1">{error}</div>
          <button onClick={load} className="mt-2 text-xs underline text-red-200 hover:text-red-100">
            Retry
          </button>
        </div>
      </div>
    );
  }
  if (!data) return null;

  // Categorise cycles into "interesting" buckets (Kitchin/halving/Juglar/lunar/annual)
  const bucketiser = (days: number) => {
    if (days < 35)    return 'lunar';
    if (days < 280)   return 'seasonal';
    if (days < 1100)  return 'kitchin';
    if (days < 1700)  return 'halving';
    if (days < 2500)  return 'juglar';
    return 'long-term';
  };
  const BUCKET_LABEL: Record<string, { name: string; color: string }> = {
    lunar:     { name: 'Lunar / short',   color: '#60a5fa' },
    seasonal:  { name: 'Annual seasonal', color: '#fbbf24' },
    kitchin:   { name: 'Kitchin (3.3y)',  color: '#22d3ee' },
    halving:   { name: 'Halving / Pres (4y)', color: '#a78bfa' },
    juglar:    { name: 'Juglar (9.2y)',   color: '#34d399' },
    'long-term': { name: 'Long-term (>8y)',color: '#94a3b8' },
  };

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
          <h4 className="font-semibold inline-flex items-center gap-2">
            <Waves className="w-4 h-4 text-purple-400" />
            Dominant cycles (FFT) — {symbol}
            <MetricInfo metric="cycles_dominant" idSuffix="cycles" />
          </h4>
          <button onClick={load} className="text-slate-400 hover:text-slate-200" title="Refresh">
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        {/* Meta */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <MetaCard label="Symbol" value={data.symbol} />
          <MetaCard label="History" value={data.period} />
          <MetaCard label="Data points" value={String(data.data_points)} />
          <MetaCard label="Method" value="FFT + Gaussian σ smoothing" />
        </div>
        {/* Polish badge: shows the smoothing kernel that replaced the
            original boxcar-5 — explaining why peaks are now better isolated. */}
        {data.smoothing && (
          <div className="mt-3 flex items-start gap-2 bg-cyan-500/10 border border-cyan-500/30 rounded px-3 py-2">
            <Sparkles className="w-4 h-4 text-cyan-300 flex-shrink-0 mt-0.5" />
            <div className="text-xs text-cyan-100">
              <span className="font-semibold">Phase 10D polish:</span>{' '}
              <span className="font-mono">{data.smoothing.kernel} σ={data.smoothing.sigma.toFixed(2)}</span>
              {' '}/{' '}
              <span className="font-mono">width={data.smoothing.width_taps} taps</span>
              {' '}— zero side-lobe leakage (vs the previous 5-tap boxcar which
              bled power into neighbour bins). {data.smoothing.note}
            </div>
          </div>
        )}
      </div>

      {/* Bar chart */}
      {chartData && (
        <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
          <h5 className="font-semibold mb-3 text-sm">
            Detected cycles (top {data.cycles.length})
          </h5>
          <div className="h-72">
            <Bar
              id={`cycles-dominant-bar-${symbol}-${period}`}
              data={chartData}
              options={chartOpts}
            />
          </div>
        </div>
      )}

      {/* Power spectrum (raw vs smoothed) — proof of the polish */}
      {spectrumChart && (
        <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
          <h5 className="font-semibold mb-3 text-sm">
            Power spectrum (raw vs σ={data.smoothing?.sigma?.toFixed?.(2) ?? 2} Gaussian-smoothed)
          </h5>
          <div className="h-72">
            <Line
              id={`cycles-dominant-spectrum-${symbol}-${period}`}
              data={spectrumChart}
              options={spectrumOpts}
            />
          </div>
          <div className="text-[11px] text-slate-500 italic mt-2">
            Peaks in the smoothed (cyan) curve identify the dominant cycle periods
            listed above. Raw (grey) shows the raw periodogram — note how
            Gaussian smoothing isolates the dominant peak without leaking power
            into adjacent bins the way a rectangular kernel would.
          </div>
        </div>
      )}

      {/* Detailed list */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-slate-900 text-slate-400 text-xs">
            <tr>
              <th className="px-3 py-2 text-left">#</th>
              <th className="px-3 py-2 text-right">Period</th>
              <th className="px-3 py-2 text-right">Days</th>
              <th className="px-3 py-2 text-right">Power</th>
              <th className="px-3 py-2 text-right">Share</th>
              <th className="px-3 py-2 text-left">Bucket</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700">
            {data.cycles.map((c, i) => {
              const bucket = bucketiser(c.period_days);
              const b = BUCKET_LABEL[bucket];
              return (
                <tr key={i} className="hover:bg-slate-700/30">
                  <td className="px-3 py-2 text-slate-400 font-mono">{i + 1}</td>
                  <td className="px-3 py-2 text-right font-mono">{c.period_label}</td>
                  <td className="px-3 py-2 text-right font-mono">{c.period_days.toFixed(1)}</td>
                  <td className="px-3 py-2 text-right font-mono">{c.power.toFixed(2)}</td>
                  <td className="px-3 py-2 text-right font-mono">{c.share_pct.toFixed(2)}%</td>
                  <td className="px-3 py-2">
                    <span
                      className="text-xs px-2 py-0.5 rounded"
                      style={{ background: `${b.color}33`, color: b.color }}
                    >
                      {b.name}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Interpretation */}
      <div className="text-sm text-slate-400 italic">{data.interpretation}</div>
    </div>
  );
}

function MetaCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-slate-900/60 rounded border border-slate-700 p-3">
      <div className="text-xs text-slate-400 mb-1">{label}</div>
      <div className="text-sm font-mono text-slate-100">{value}</div>
    </div>
  );
}
