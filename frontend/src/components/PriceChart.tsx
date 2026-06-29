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
import { apiService, PriceHistory } from '../api/api';
import { TrendingUp, Activity, BarChart3 } from 'lucide-react';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

interface PriceChartProps {
  symbol: string;
  period: string;
}

type ChartMode = 'line' | 'area';

export default function PriceChart({ symbol, period }: PriceChartProps) {
  const [history, setHistory] = useState<PriceHistory | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<ChartMode>('area');

  useEffect(() => {
    if (symbol && period) {
      loadHistory(symbol, period);
    }
  }, [symbol, period]);

  const loadHistory = async (sym: string, per: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiService.getPriceHistory(sym, per);
      setHistory(data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load price history');
      setHistory(null);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-slate-800 rounded-lg border border-slate-700 p-8 flex items-center justify-center">
        <Activity className="w-6 h-6 text-blue-500 animate-spin mr-3" />
        <span className="text-slate-400">Loading chart data...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-slate-800 rounded-lg border border-red-700 p-6">
        <div className="flex items-center gap-2 text-red-400">
          <Activity className="w-5 h-5" />
          <span>Error: {error}</span>
        </div>
      </div>
    );
  }

  if (!history || history.history.length === 0) {
    return null;
  }

  // Format dates for x-axis (smart skip based on data length)
  const dates = history.history.map(p => p.date);
  const skipFactor = Math.max(1, Math.floor(dates.length / 12));
  const labels = dates.map((d, i) => {
    if (i % skipFactor === 0) {
      // Short format
      const date = new Date(d);
      return `${date.getMonth() + 1}/${date.getFullYear().toString().slice(-2)}`;
    }
    return '';
  });

  const closes = history.history.map(p => p.close);
  const first = closes[0] || 0;
  const last = closes[closes.length - 1] || 0;
  const change = last - first;
  const changePct = first > 0 ? (change / first) * 100 : 0;
  const isPositive = change >= 0;

  // Color based on price change
  const lineColor = isPositive ? '#10b981' : '#ef4444'; // emerald-500 / red-500
  const fillColor = isPositive ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)';

  const chartData = {
    labels,
    datasets: [
      {
        label: `${symbol} Price`,
        data: closes,
        borderColor: lineColor,
        backgroundColor: mode === 'area' ? fillColor : 'transparent',
        borderWidth: 2,
        fill: mode === 'area',
        tension: 0.1,
        pointRadius: 0,
        pointHoverRadius: 5,
        pointHoverBackgroundColor: lineColor,
        pointHoverBorderColor: '#fff',
        pointHoverBorderWidth: 2,
      },
    ],
  };

  const options: ChartOptions<'line'> = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      mode: 'index',
      intersect: false,
    },
    plugins: {
      legend: {
        display: false,
      },
      tooltip: {
        backgroundColor: '#0f172a',
        titleColor: '#f1f5f9',
        bodyColor: '#cbd5e1',
        borderColor: '#334155',
        borderWidth: 1,
        padding: 12,
        displayColors: false,
        callbacks: {
          title: (items) => {
            const idx = items[0]?.dataIndex;
            if (idx !== undefined && history.history[idx]) {
              return new Date(history.history[idx].date).toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'short',
                day: 'numeric',
              });
            }
            return '';
          },
          label: (ctx) => {
            const value = ctx.parsed.y;
            return `Price: $${value?.toLocaleString(undefined, {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            })}`;
          },
        },
      },
    },
    scales: {
      x: {
        grid: {
          color: 'rgba(71, 85, 105, 0.3)',
          display: true,
        },
        ticks: {
          color: '#94a3b8',
          maxRotation: 0,
          autoSkip: false,
        },
      },
      y: {
        position: 'right',
        grid: {
          color: 'rgba(71, 85, 105, 0.3)',
        },
        ticks: {
          color: '#94a3b8',
          callback: (value) => {
            const num = Number(value);
            if (num >= 1000) return `$${(num / 1000).toFixed(1)}k`;
            return `$${num.toFixed(2)}`;
          },
        },
      },
    },
  };

  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-700 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <BarChart3 className="w-5 h-5 text-blue-500" />
          <div>
            <h3 className="font-semibold">{symbol}</h3>
            <div className="flex items-center gap-2 text-sm">
              <span className="text-slate-400">
                ${last.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              </span>
              <span
                className={`flex items-center gap-1 font-medium ${
                  isPositive ? 'text-emerald-400' : 'text-red-400'
                }`}
              >
                {isPositive ? (
                  <TrendingUp className="w-3 h-3" />
                ) : (
                  <TrendingUp className="w-3 h-3 rotate-180" />
                )}
                {isPositive ? '+' : ''}{changePct.toFixed(2)}%
              </span>
              <span className="text-slate-500 text-xs">
                ({period})
              </span>
            </div>
          </div>
        </div>

        {/* Mode toggle */}
        <div className="flex gap-1 bg-slate-900 rounded p-1">
          <button
            onClick={() => setMode('area')}
            className={`px-2 py-1 rounded text-xs ${
              mode === 'area'
                ? 'bg-blue-600 text-white'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            Area
          </button>
          <button
            onClick={() => setMode('line')}
            className={`px-2 py-1 rounded text-xs ${
              mode === 'line'
                ? 'bg-blue-600 text-white'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            Line
          </button>
        </div>
      </div>

      {/* Chart */}
      <div className="p-4">
        <div className="h-80">
          <Line data={chartData} options={options} />
        </div>
      </div>

      {/* Footer stats */}
      <div className="px-4 py-2 border-t border-slate-700 grid grid-cols-4 gap-4 text-xs">
        <div>
          <span className="text-slate-500">Period Start</span>
          <div className="text-slate-300 font-medium">
            ${first.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </div>
        </div>
        <div>
          <span className="text-slate-500">Period End</span>
          <div className="text-slate-300 font-medium">
            ${last.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </div>
        </div>
        <div>
          <span className="text-slate-500">Change</span>
          <div className={`font-medium ${isPositive ? 'text-emerald-400' : 'text-red-400'}`}>
            {isPositive ? '+' : ''}${change.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </div>
        </div>
        <div>
          <span className="text-slate-500">Data Points</span>
          <div className="text-slate-300 font-medium">{history.data_points}</div>
        </div>
      </div>
    </div>
  );
}