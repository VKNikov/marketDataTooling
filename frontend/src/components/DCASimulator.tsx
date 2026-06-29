import { useState, useEffect, useMemo } from 'react';
import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler,
  ChartOptions,
} from 'chart.js';
import {
  apiService,
  Asset,
  DCAResponse,
  DCAFrequency,
} from '../api/api';
import {
  Activity,
  TrendingUp,
  TrendingDown,
  Wallet,
  Calendar,
  DollarSign,
  BarChart3,
  AlertTriangle,
  Sparkles,
  Play,
  Info,
} from 'lucide-react';
import { MetricInfo } from './tooltips';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler,
);

interface DCASimulatorProps {
  defaultSymbol?: string;
  defaultPeriod?: string;
}

const FREQUENCIES: { value: DCAFrequency; label: string; description: string }[] = [
  { value: 'daily',     label: 'Daily',     description: 'Every trading day' },
  { value: 'weekly',    label: 'Weekly',    description: 'First trading day of each week' },
  { value: 'biweekly',  label: 'Bi-weekly', description: 'Every 2 weeks' },
  { value: 'monthly',   label: 'Monthly',   description: 'First trading day of each month' },
  { value: 'quarterly', label: 'Quarterly', description: 'First trading day of each quarter' },
];

const PERIOD_OPTIONS = [
  { value: '1y',  label: '1Y' },
  { value: '2y',  label: '2Y' },
  { value: '3y',  label: '3Y' },
  { value: '5y',  label: '5Y' },
  { value: '10y', label: '10Y' },
  { value: 'max', label: 'MAX' },
];

// Helpers
function fmtMoney(x: number | null | undefined, decimals = 2): string {
  if (x === null || x === undefined || Number.isNaN(x)) return 'N/A';
  return `$${x.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`;
}

function fmtPct(x: number | null | undefined, decimals = 2, withSign = true): string {
  if (x === null || x === undefined || Number.isNaN(x)) return 'N/A';
  const sign = withSign && x > 0 ? '+' : '';
  return `${sign}${x.toFixed(decimals)}%`;
}

function fmtUnits(x: number | null | undefined, decimals = 6): string {
  if (x === null || x === undefined || Number.isNaN(x)) return 'N/A';
  return x.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

function fmtDate(iso: string | null): string {
  if (!iso) return 'N/A';
  return iso;
}

function returnColor(pct: number | null): string {
  if (pct === null || pct === undefined) return 'text-slate-300';
  if (pct > 0) return 'text-emerald-400';
  if (pct < 0) return 'text-red-400';
  return 'text-yellow-400';
}

function returnIcon(pct: number | null) {
  if (pct === null || pct === undefined) return null;
  if (pct > 0) return <TrendingUp className="w-4 h-4" />;
  if (pct < 0) return <TrendingDown className="w-4 h-4" />;
  return null;
}

export default function DCASimulator({
  defaultSymbol = 'BTC-USD',
  defaultPeriod = '2y',
}: DCASimulatorProps) {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [symbol, setSymbol] = useState<string>(defaultSymbol);
  const [amount, setAmount] = useState<number>(100);
  const [frequency, setFrequency] = useState<DCAFrequency>('monthly');
  const [period, setPeriod] = useState<string>(defaultPeriod);
  const [startDate, setStartDate] = useState<string>('');
  const [endDate, setEndDate] = useState<string>('');

  const [result, setResult] = useState<DCAResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasRun, setHasRun] = useState(false);

  // Load assets list on mount
  useEffect(() => {
    (async () => {
      try {
        const data = await apiService.getAssets();
        setAssets(data);
      } catch (err) {
        console.error('Failed to load assets:', err);
      }
    })();
  }, []);

  // Auto-run on first load with sensible defaults
  useEffect(() => {
    runSimulation();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function runSimulation() {
    setLoading(true);
    setError(null);
    setHasRun(true);
    try {
      const data = await apiService.simulateDCA({
        symbol,
        amount_per_period: amount,
        frequency,
        period,
        start_date: startDate || null,
        end_date: endDate || null,
      });
      setResult(data);
    } catch (err: any) {
      const detail = err?.response?.data?.detail || 'DCA simulation failed';
      setError(detail);
      setResult(null);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    runSimulation();
  }

  // Chart: portfolio value vs cumulative invested + average cost line
  const chartData = useMemo(() => {
    if (!result) return null;
    return {
      labels: result.timeseries.map(p => p.date),
      datasets: [
        {
          label: 'Portfolio Value',
          data: result.timeseries.map(p => p.value),
          borderColor: 'rgb(34, 197, 94)',
          backgroundColor: 'rgba(34, 197, 94, 0.12)',
          borderWidth: 2,
          pointRadius: 0,
          pointHoverRadius: 4,
          tension: 0.15,
          fill: true,
          yAxisID: 'y',
        },
        {
          label: 'Cumulative Invested',
          data: result.timeseries.map(p => p.invested),
          borderColor: 'rgb(59, 130, 246)',
          backgroundColor: 'rgba(59, 130, 246, 0.08)',
          borderWidth: 2,
          borderDash: [4, 4],
          pointRadius: 0,
          pointHoverRadius: 3,
          tension: 0,
          fill: false,
          yAxisID: 'y',
        },
        {
          label: 'Average Cost / unit',
          data: result.timeseries.map(p => p.avg_cost),
          borderColor: 'rgb(249, 115, 22)',
          backgroundColor: 'transparent',
          borderWidth: 1.5,
          borderDash: [2, 4],
          pointRadius: 0,
          pointHoverRadius: 3,
          tension: 0,
          fill: false,
          yAxisID: 'y2',
        },
      ],
    };
  }, [result]);

  const chartOptions: ChartOptions<'line'> = useMemo(() => ({
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: {
        position: 'top',
        labels: { color: '#cbd5e1', boxWidth: 14, font: { size: 12 } },
      },
      tooltip: {
        callbacks: {
          label: (ctx: any) => {
            const v = ctx.parsed.y ?? 0;
            return ` ${ctx.dataset.label}: $${v.toLocaleString(undefined, { maximumFractionDigits: 0 })}`;
          },
        },
      },
    },
    scales: {
      x: {
        ticks: { color: '#94a3b8', maxTicksLimit: 8 },
        grid: { color: 'rgba(148, 163, 184, 0.05)' },
      },
      y: {
        position: 'left',
        ticks: {
          color: '#94a3b8',
          callback: (v) => `$${Number(v).toLocaleString(undefined, { maximumFractionDigits: 0 })}`,
        },
        grid: { color: 'rgba(148, 163, 184, 0.1)' },
        title: { display: true, text: 'USD ($)', color: '#94a3b8' },
      },
      y2: {
        position: 'right',
        ticks: {
          color: '#94a3b8',
          callback: (v) => `$${Number(v).toLocaleString(undefined, { maximumFractionDigits: 0 })}`,
        },
        grid: { display: false },
        title: { display: true, text: 'Avg Cost', color: '#fb923c' },
      },
    },
  }), []);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-slate-800 rounded-lg border border-slate-700 px-4 py-3 flex items-center gap-3">
        <Wallet className="w-5 h-5 text-emerald-400" />
        <div className="flex-1">
          <h3 className="font-semibold">DCA Simulator</h3>
          <p className="text-xs text-slate-400">
            Dollar-Cost Averaging: invest a fixed amount at regular intervals and compare to lump-sum.
          </p>
        </div>
      </div>

      {/* Config panel */}
      <form onSubmit={handleSubmit} className="bg-slate-800 rounded-lg border border-slate-700 p-4">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Symbol */}
          <div>
            <label className="block text-xs text-slate-400 mb-1 flex items-center gap-1">
              <BarChart3 className="w-3 h-3" /> Asset
            </label>
            <select
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-white focus:outline-none focus:border-emerald-500"
            >
              {assets.map(asset => (
                <option key={asset.symbol} value={asset.symbol}>
                  {asset.symbol} ({asset.name})
                </option>
              ))}
            </select>
          </div>

          {/* Amount */}
          <div>
            <label className="block text-xs text-slate-400 mb-1 flex items-center gap-1">
              <DollarSign className="w-3 h-3" /> Amount per period (USD)
            </label>
            <input
              type="number"
              min={1}
              step={1}
              value={amount}
              onChange={(e) => setAmount(Math.max(1, Number(e.target.value) || 0))}
              className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-white focus:outline-none focus:border-emerald-500"
            />
          </div>

          {/* Frequency */}
          <div>
            <label className="block text-xs text-slate-400 mb-1 flex items-center gap-1">
              <Calendar className="w-3 h-3" /> Frequency
            </label>
            <select
              value={frequency}
              onChange={(e) => setFrequency(e.target.value as DCAFrequency)}
              className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-white focus:outline-none focus:border-emerald-500"
            >
              {FREQUENCIES.map(f => (
                <option key={f.value} value={f.value}>
                  {f.label} — {f.description}
                </option>
              ))}
            </select>
          </div>

          {/* Period (or custom dates) */}
          <div>
            <label className="block text-xs text-slate-400 mb-1">
              Period
            </label>
            <div className="flex gap-1 mb-2">
              {PERIOD_OPTIONS.map(p => (
                <button
                  key={p.value}
                  type="button"
                  onClick={() => { setPeriod(p.value); setStartDate(''); setEndDate(''); }}
                  className={`flex-1 px-2 py-1 rounded text-xs font-medium transition-colors ${
                    period === p.value && !startDate && !endDate
                      ? 'bg-emerald-600 text-white'
                      : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                  }`}
                >
                  {p.label}
                </button>
              ))}
            </div>
            <div className="grid grid-cols-2 gap-1">
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="bg-slate-900 border border-slate-600 rounded px-2 py-1 text-xs text-white focus:outline-none focus:border-emerald-500"
                placeholder="Start"
              />
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="bg-slate-900 border border-slate-600 rounded px-2 py-1 text-xs text-white focus:outline-none focus:border-emerald-500"
                placeholder="End"
              />
            </div>
          </div>
        </div>

        <div className="mt-4 flex items-center justify-between">
          <div className="text-xs text-slate-500">
            {startDate && endDate ? `Custom: ${startDate} → ${endDate}` : `Period: ${period}`}
          </div>
          <button
            type="submit"
            disabled={loading}
            className="flex items-center gap-2 bg-emerald-600 hover:bg-emerald-700 disabled:bg-slate-600 text-white px-4 py-2 rounded text-sm font-medium transition-colors"
          >
            <Play className="w-4 h-4" />
            {loading ? 'Running…' : 'Run Simulation'}
          </button>
        </div>
      </form>

      {/* Error */}
      {error && (
        <div className="bg-red-900/50 border border-red-700 rounded-lg p-4 flex items-center gap-3">
          <AlertTriangle className="w-5 h-5 text-red-400" />
          <span className="text-red-200">{error}</span>
        </div>
      )}

      {/* Loading */}
      {loading && !result && (
        <div className="bg-slate-800 rounded-lg border border-slate-700 p-12 flex items-center justify-center">
          <Activity className="w-6 h-6 text-emerald-500 animate-spin mr-3" />
          <span className="text-slate-400">Simulating DCA strategy…</span>
        </div>
      )}

      {/* Results */}
      {result && !loading && (
        <>
          {/* Headline result card */}
          <div className={`bg-slate-800 rounded-lg border p-4 ${
            result.total_return_pct >= 0
              ? 'border-emerald-500/30'
              : 'border-red-500/30'
          }`}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-xs text-slate-400 mb-1">
                  {result.symbol} · {result.frequency} · {fmtDate(result.first_purchase_date)} → {fmtDate(result.last_purchase_date)}
                </div>
                <div className="flex items-baseline gap-3">
                  <div className={`text-3xl font-bold flex items-center gap-2 ${returnColor(result.total_return_pct)}`}>
                    {returnIcon(result.total_return_pct)}
                    {fmtPct(result.total_return_pct)}
                  </div>
                  <div className="text-sm text-slate-400">
                    {result.interpretation.return_label}
                  </div>
                </div>
              </div>
              <div className="text-right text-xs text-slate-400">
                <div>{result.n_purchases} purchases · {result.data_points} data points</div>
                <div>{result.interpretation.dca_vs_lump_label}</div>
              </div>
            </div>
          </div>

          {/* Stat cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <StatCard
              title={<span className="inline-flex items-center gap-1"><DollarSign className="w-3 h-3" /> Total Invested <MetricInfo metric="total_invested" idSuffix="dca" /></span>}
              value={fmtMoney(result.total_invested, 0)}
              subtitle={`${result.n_purchases} × ${fmtMoney(result.amount_per_period, 0)}`}
            />
            <StatCard
              title={<span className="inline-flex items-center gap-1"><Wallet className="w-3 h-3" /> Final Value <MetricInfo metric="final_value" idSuffix="dca" /></span>}
              value={fmtMoney(result.final_value, 2)}
              subtitle={`@ ${fmtMoney(result.final_price, 2)}/unit`}
              valueClass={returnColor(result.total_return_pct)}
            />
            <StatCard
              title={<span className="inline-flex items-center gap-1"><BarChart3 className="w-3 h-3" /> Average Cost <MetricInfo metric="average_cost" idSuffix="dca" /></span>}
              value={fmtMoney(result.average_cost, 2)}
              subtitle={`vs ${fmtMoney(result.final_price, 2)} now`}
              valueClass={result.average_cost < result.final_price ? 'text-emerald-400' : 'text-red-400'}
            />
            <StatCard
              title={<span className="inline-flex items-center gap-1"><Sparkles className="w-3 h-3" /> CAGR <MetricInfo metric="cagr_pct" idSuffix="dca" /></span>}
              value={fmtPct(result.cagr_pct)}
              subtitle="annualised"
              valueClass={returnColor(result.cagr_pct)}
            />
          </div>

          {/* Secondary metrics */}
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            <SimpleStat
              label={<span className="inline-flex items-center gap-1">Total Units Acquired <MetricInfo metric="total_units" idSuffix="dca" /></span>}
              value={fmtUnits(result.total_units, 6)}
            />
            <SimpleStat
              label={<span className="inline-flex items-center gap-1">Max Portfolio Drawdown <MetricInfo metric="max_drawdown_pct" idSuffix="dca" /></span>}
              value={fmtPct(result.max_drawdown_pct)}
              subValue={result.max_drawdown_date ? `on ${result.max_drawdown_date}` : ''}
              valueClass={returnColor(result.max_drawdown_pct)}
            />
            <SimpleStat
              label="Lump-Sum Comparison"
              value={fmtPct(result.lump_sum.total_return_pct)}
              subValue={`entry @ ${fmtMoney(result.lump_sum.entry_price, 2)}`}
              valueClass={returnColor(result.lump_sum.total_return_pct)}
            />
          </div>

          {/* Chart */}
          <div className="bg-slate-800 rounded-lg border border-slate-700 p-4">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-blue-400" />
                <h3 className="text-sm font-semibold">Portfolio Value vs Cumulative Invested</h3>
              </div>
              <div className="text-xs text-slate-500">
                {result.timeseries.length} points
              </div>
            </div>
            <div className="h-80">
              {chartData && <Line data={chartData} options={chartOptions} />}
            </div>
            <div className="mt-2 flex items-start gap-2 text-xs text-slate-500">
              <Info className="w-3 h-3 mt-0.5 flex-shrink-0" />
              <div>
                Green = your portfolio value at each point. Blue dashed = total cash deployed.
                Orange dashed (right axis) = average cost per unit over time. If green stays above blue, you're in profit.
              </div>
            </div>
          </div>
        </>
      )}

      {!hasRun && !loading && (
        <div className="bg-slate-800 rounded-lg border border-slate-700 p-12 text-center">
          <Wallet className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <h3 className="text-lg font-semibold text-slate-300 mb-2">No simulation yet</h3>
          <p className="text-sm text-slate-400">
            Configure the parameters above and click "Run Simulation".
          </p>
        </div>
      )}
    </div>
  );
}

// ----- Sub-components -----

interface StatCardProps {
  title: React.ReactNode;
  value: string;
  subtitle?: string;
  icon?: React.ReactNode;
  valueClass?: string;
}

function StatCard({ title, value, subtitle, icon, valueClass }: StatCardProps) {
  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 p-4">
      <div className="flex items-center justify-between mb-1">
        <span className="text-xs text-slate-400">{title}</span>
        {icon && <span className="text-slate-500">{icon}</span>}
      </div>
      <div className={`text-xl font-bold ${valueClass ?? 'text-slate-100'}`}>{value}</div>
      {subtitle && <div className="text-xs text-slate-500 mt-1">{subtitle}</div>}
    </div>
  );
}

interface SimpleStatProps {
  label: React.ReactNode;
  value: string;
  subValue?: string;
  valueClass?: string;
}

function SimpleStat({ label, value, subValue, valueClass }: SimpleStatProps) {
  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 p-3">
      <div className="text-xs text-slate-400 mb-1">{label}</div>
      <div className={`text-base font-semibold ${valueClass ?? 'text-slate-100'}`}>{value}</div>
      {subValue && <div className="text-xs text-slate-500 mt-0.5">{subValue}</div>}
    </div>
  );
}