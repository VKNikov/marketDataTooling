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
  BacktestResponse,
  RebalanceFrequency,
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
  Plus,
  X,
} from 'lucide-react';
import { MetricInfo, METRIC_EXPLANATIONS } from './tooltips';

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

interface BacktestSimulatorProps {
  defaultSymbols?: string[];
  defaultPeriod?: string;
}

const REBALANCE_OPTIONS: { value: RebalanceFrequency; label: string; description: string }[] = [
  { value: 'none',      label: 'Buy & hold',     description: 'No rebalancing — let weights drift' },
  { value: 'monthly',   label: 'Monthly',        description: 'Rebalance every month' },
  { value: 'quarterly', label: 'Quarterly',      description: 'Rebalance every quarter' },
];

const PERIOD_OPTIONS = [
  { value: '1y',  label: '1Y' },
  { value: '2y',  label: '2Y' },
  { value: '3y',  label: '3Y' },
  { value: '5y',  label: '5Y' },
  { value: '10y', label: '10Y' },
  { value: 'max', label: 'MAX' },
];

const ASSET_COLORS = [
  'rgb(59, 130, 246)',   // blue
  'rgb(249, 115, 22)',   // orange
  'rgb(34, 197, 94)',    // green
  'rgb(168, 85, 247)',   // purple
  'rgb(236, 72, 153)',   // pink
  'rgb(234, 179, 8)',    // yellow
  'rgb(20, 184, 166)',   // teal
  'rgb(239, 68, 68)',    // red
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

function fmtRatio(x: number | null | undefined, decimals = 2): string {
  if (x === null || x === undefined || Number.isNaN(x)) return 'N/A';
  return x.toFixed(decimals);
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

function assetColor(idx: number): string {
  return ASSET_COLORS[idx % ASSET_COLORS.length];
}

export default function BacktestSimulator({
  defaultSymbols = ['BTC-USD', 'SPY'],
  defaultPeriod = '2y',
}: BacktestSimulatorProps) {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [selectedSymbols, setSelectedSymbols] = useState<string[]>(defaultSymbols);
  const [weights, setWeights] = useState<Record<string, number>>(() => {
    // Equal weights by default
    const w = 1 / defaultSymbols.length;
    return Object.fromEntries(defaultSymbols.map(s => [s, w]));
  });
  const [rebalance, setRebalance] = useState<RebalanceFrequency>('monthly');
  const [period, setPeriod] = useState<string>(defaultPeriod);
  const [initialCapital, setInitialCapital] = useState<number>(10000);
  const [txCostPct, setTxCostPct] = useState<number>(0);  // basis points
  const [benchmark, setBenchmark] = useState<string>('SPY');
  const [riskFreeRate, setRiskFreeRate] = useState<number>(2);  // %

  const [result, setResult] = useState<BacktestResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasRun, setHasRun] = useState(false);

  // Load assets on mount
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

  const weightSum = useMemo(
    () => Object.values(weights).reduce((s, v) => s + (v || 0), 0),
    [weights]
  );
  const weightsValid = Math.abs(weightSum - 1.0) < 0.005;

  function addAsset(symbol: string) {
    if (selectedSymbols.includes(symbol)) return;
    const next = [...selectedSymbols, symbol];
    setSelectedSymbols(next);
    // Assign equal weight to the new symbol, renormalising existing ones
    const equalW = 1 / next.length;
    setWeights(Object.fromEntries(next.map(s => [s, equalW])));
  }

  function removeAsset(symbol: string) {
    if (selectedSymbols.length <= 2) return;  // need ≥ 2
    const next = selectedSymbols.filter(s => s !== symbol);
    setSelectedSymbols(next);
    setWeights(prev => {
      const w = { ...prev };
      delete w[symbol];
      return w;
    });
  }

  function setWeight(symbol: string, value: number) {
    setWeights(prev => ({ ...prev, [symbol]: value }));
  }

  function equalizeWeights() {
    const w = 1 / selectedSymbols.length;
    setWeights(Object.fromEntries(selectedSymbols.map(s => [s, w])));
  }

  function normalizeWeights() {
    if (weightSum <= 0) return;
    const factor = 1 / weightSum;
    const normalized: Record<string, number> = {};
    for (const sym of selectedSymbols) {
      normalized[sym] = (weights[sym] || 0) * factor;
    }
    setWeights(normalized);
  }

  async function runBacktest() {
    if (!weightsValid) {
      setError(`Weights must sum to 100%. Currently ${(weightSum * 100).toFixed(1)}%.`);
      return;
    }
    setLoading(true);
    setError(null);
    setHasRun(true);
    try {
      const data = await apiService.backtestPortfolio({
        symbols: selectedSymbols,
        weights,
        period,
        rebalance_frequency: rebalance,
        initial_capital: initialCapital,
        transaction_cost_pct: txCostPct / 10000,  // bps → fraction
        benchmark: benchmark || null,
        risk_free_rate: riskFreeRate / 100,
      });
      setResult(data);
    } catch (err: any) {
      const detail = err?.response?.data?.detail || 'Backtest failed';
      setError(detail);
      setResult(null);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    runBacktest();
  }

  // Portfolio value chart
  const valueChartData = useMemo(() => {
    if (!result) return null;
    const datasets: any[] = [
      {
        label: 'Portfolio Value',
        data: result.timeseries.map(p => p.portfolio_value),
        borderColor: 'rgb(34, 197, 94)',
        backgroundColor: 'rgba(34, 197, 94, 0.08)',
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 3,
        tension: 0.1,
        fill: true,
        yAxisID: 'y',
      },
    ];
    if (result.benchmark_timeseries && result.benchmark_timeseries.length > 0) {
      datasets.push({
        label: result.benchmark?.name ?? 'Benchmark',
        data: result.benchmark_timeseries.map(p => p.value),
        borderColor: 'rgb(148, 163, 184)',
        backgroundColor: 'transparent',
        borderWidth: 1.5,
        borderDash: [4, 4],
        pointRadius: 0,
        pointHoverRadius: 3,
        tension: 0.1,
        fill: false,
        yAxisID: 'y',
      });
    }
    return {
      labels: result.timeseries.map(p => p.date),
      datasets,
    };
  }, [result]);

  const valueChartOptions: ChartOptions<'line'> = useMemo(() => ({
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
          label: (ctx: any) => ` ${ctx.dataset.label}: $${Number(ctx.parsed.y ?? 0).toLocaleString(undefined, { maximumFractionDigits: 0 })}`,
        },
      },
    },
    scales: {
      x: {
        ticks: { color: '#94a3b8', maxTicksLimit: 8 },
        grid: { color: 'rgba(148, 163, 184, 0.05)' },
      },
      y: {
        ticks: {
          color: '#94a3b8',
          callback: (v) => `$${Number(v).toLocaleString(undefined, { maximumFractionDigits: 0 })}`,
        },
        grid: { color: 'rgba(148, 163, 184, 0.1)' },
        title: { display: true, text: 'Value (USD)', color: '#94a3b8' },
      },
    },
  }), []);

  // Weights drift chart (line per asset)
  const weightsChartData = useMemo(() => {
    if (!result || !result.timeseries.length) return null;
    return {
      labels: result.timeseries.map(p => p.date),
      datasets: result.symbols.map((sym, idx) => {
        const color = assetColor(idx);
        return {
          label: sym,
          data: result.timeseries.map(p => (p.weights[sym] || 0) * 100),
          borderColor: color,
          backgroundColor: 'transparent',
          borderWidth: 1.5,
          pointRadius: 0,
          pointHoverRadius: 3,
          tension: 0.05,
          fill: false,
        };
      }),
    };
  }, [result]);

  const weightsChartOptions: ChartOptions<'line'> = useMemo(() => ({
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: {
        position: 'top',
        labels: { color: '#cbd5e1', boxWidth: 12, font: { size: 11 } },
      },
      tooltip: {
        callbacks: {
          label: (ctx: any) => ` ${ctx.dataset.label}: ${(ctx.parsed.y ?? 0).toFixed(1)}%`,
        },
      },
    },
    scales: {
      x: {
        ticks: { color: '#94a3b8', maxTicksLimit: 8 },
        grid: { color: 'rgba(148, 163, 184, 0.05)' },
      },
      y: {
        ticks: { color: '#94a3b8', callback: (v) => `${v}%` },
        grid: { color: 'rgba(148, 163, 184, 0.1)' },
        title: { display: true, text: 'Weight (%)', color: '#94a3b8' },
        stacked: false,
      },
    },
  }), []);

  const availableAssetsToAdd = assets.filter(a => !selectedSymbols.includes(a.symbol));

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-slate-800 rounded-lg border border-slate-700 px-4 py-3 flex items-center gap-3">
        <BarChart3 className="w-5 h-5 text-blue-400" />
        <div className="flex-1">
          <h3 className="font-semibold">Portfolio Backtester</h3>
          <p className="text-xs text-slate-400">
            Test a target allocation over historical data with optional rebalancing and benchmark comparison.
            Hover the <Info className="w-3 h-3 inline" /> icons for explanations of each metric.
          </p>
        </div>
      </div>

      {/* Config form */}
      <form onSubmit={handleSubmit} className="bg-slate-800 rounded-lg border border-slate-700 p-4">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Left: Assets & weights */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <label className="text-xs text-slate-400 flex items-center gap-1">
                <Wallet className="w-3 h-3" /> Assets &amp; weights
                <MetricInfo metric="weights" />
              </label>
              <div className="flex gap-2">
                <button type="button" onClick={equalizeWeights} className="text-xs text-blue-400 hover:text-blue-300">
                  Equal
                </button>
                {Math.abs(weightSum - 1.0) > 0.005 && weightSum > 0 && (
                  <button type="button" onClick={normalizeWeights} className="text-xs text-yellow-400 hover:text-yellow-300">
                    Normalize
                  </button>
                )}
              </div>
            </div>

            <div className="space-y-2">
              {selectedSymbols.map((sym, idx) => (
                <div key={sym} className="flex items-center gap-2 bg-slate-900/50 rounded px-3 py-2">
                  <div className="w-2 h-2 rounded-full flex-shrink-0" style={{ backgroundColor: assetColor(idx) }} />
                  <span className="text-sm font-medium flex-1">{sym}</span>
                  <input
                    type="number"
                    min={0}
                    max={100}
                    step={1}
                    value={Math.round((weights[sym] || 0) * 100)}
                    onChange={(e) => setWeight(sym, Math.max(0, Number(e.target.value) || 0) / 100)}
                    className="w-20 bg-slate-900 border border-slate-600 rounded px-2 py-1 text-sm text-right focus:outline-none focus:border-blue-500"
                  />
                  <span className="text-slate-500 text-xs w-3">%</span>
                  {selectedSymbols.length > 2 && (
                    <button
                      type="button"
                      onClick={() => removeAsset(sym)}
                      className="text-slate-500 hover:text-red-400"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  )}
                </div>
              ))}
            </div>

            {availableAssetsToAdd.length > 0 && (
              <div className="flex items-center gap-2">
                <Plus className="w-3 h-3 text-slate-500" />
                <select
                  value=""
                  onChange={(e) => e.target.value && addAsset(e.target.value)}
                  className="flex-1 bg-slate-900 border border-slate-600 rounded px-2 py-1 text-sm focus:outline-none focus:border-blue-500"
                >
                  <option value="">+ Add asset…</option>
                  {availableAssetsToAdd.map(a => (
                    <option key={a.symbol} value={a.symbol}>{a.symbol} ({a.name})</option>
                  ))}
                </select>
              </div>
            )}

            <div className="text-xs flex items-center justify-between">
              <span className="text-slate-500">Sum:</span>
              <span className={weightsValid ? 'text-emerald-400' : 'text-yellow-400'}>
                {(weightSum * 100).toFixed(1)}% {weightsValid ? '✓' : '⚠ must equal 100%'}
              </span>
            </div>
          </div>

          {/* Right: Config */}
          <div className="space-y-3">
            {/* Initial capital */}
            <div>
              <label className="block text-xs text-slate-400 mb-1 flex items-center gap-1">
                <DollarSign className="w-3 h-3" /> Initial capital (USD)
                <MetricInfo metric="initial_capital" />
              </label>
              <input
                type="number"
                min={100}
                step={100}
                value={initialCapital}
                onChange={(e) => setInitialCapital(Math.max(100, Number(e.target.value) || 0))}
                className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500"
              />
            </div>

            {/* Rebalance frequency */}
            <div>
              <label className="block text-xs text-slate-400 mb-1 flex items-center gap-1">
                <Calendar className="w-3 h-3" /> Rebalance frequency
                <MetricInfo metric="rebalance_frequency" text={METRIC_EXPLANATIONS.rebalance_frequency[rebalance]} />
              </label>
              <select
                value={rebalance}
                onChange={(e) => setRebalance(e.target.value as RebalanceFrequency)}
                className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500"
              >
                {REBALANCE_OPTIONS.map(r => (
                  <option key={r.value} value={r.value}>{r.label} — {r.description}</option>
                ))}
              </select>
            </div>

            {/* Period */}
            <div>
              <label className="block text-xs text-slate-400 mb-1 flex items-center gap-1">
                Period
                <MetricInfo metric="period" />
              </label>
              <div className="flex gap-1">
                {PERIOD_OPTIONS.map(p => (
                  <button
                    key={p.value}
                    type="button"
                    onClick={() => setPeriod(p.value)}
                    className={`flex-1 px-2 py-1 rounded text-xs font-medium transition-colors ${
                      period === p.value ? 'bg-blue-600 text-white' : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                    }`}
                  >
                    {p.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Transaction cost + Risk-free rate */}
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs text-slate-400 mb-1 flex items-center gap-1">
                  Tx cost (bps)
                  <MetricInfo metric="transaction_cost_pct" />
                </label>
                <input
                  type="number"
                  min={0}
                  step={1}
                  value={txCostPct}
                  onChange={(e) => setTxCostPct(Math.max(0, Number(e.target.value) || 0))}
                  className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1 flex items-center gap-1">
                  Risk-free (%)
                  <MetricInfo metric="risk_free_rate" />
                </label>
                <input
                  type="number"
                  step={0.1}
                  value={riskFreeRate}
                  onChange={(e) => setRiskFreeRate(Number(e.target.value) || 0)}
                  className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500"
                />
              </div>
            </div>

            {/* Benchmark */}
            <div>
              <label className="block text-xs text-slate-400 mb-1 flex items-center gap-1">
                Benchmark
                <MetricInfo metric="benchmark" />
              </label>
              <select
                value={benchmark}
                onChange={(e) => setBenchmark(e.target.value)}
                className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-sm focus:outline-none focus:border-blue-500"
              >
                <option value="">— No benchmark —</option>
                {assets.map(a => (
                  <option key={a.symbol} value={a.symbol}>{a.symbol} ({a.name})</option>
                ))}
              </select>
            </div>
          </div>
        </div>

        <div className="mt-4 flex items-center justify-between border-t border-slate-700 pt-4">
          <div className="text-xs text-slate-500">
            {selectedSymbols.length} assets · {result?.interpretation?.rebalance_label ?? REBALANCE_OPTIONS.find(r => r.value === rebalance)?.label}
          </div>
          <button
            type="submit"
            disabled={loading || !weightsValid}
            className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-600 text-white px-4 py-2 rounded text-sm font-medium transition-colors"
          >
            <Play className="w-4 h-4" />
            {loading ? 'Running…' : 'Run Backtest'}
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
          <Activity className="w-6 h-6 text-blue-500 animate-spin mr-3" />
          <span className="text-slate-400">Running backtest…</span>
        </div>
      )}

      {/* Results */}
      {result && !loading && (
        <>
          {/* Headline result */}
          <div className={`bg-slate-800 rounded-lg border p-4 ${
            result.total_return_pct >= 0 ? 'border-emerald-500/30' : 'border-red-500/30'
          }`}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-xs text-slate-400 mb-1">
                  {result.symbols.join(' / ')} · {result.interpretation.rebalance_label} · {result.start_date} → {result.end_date}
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
                <div>{result.data_points} data points · {result.n_rebalances} rebalances</div>
                {result.comparison && (
                  <div className={result.comparison.beat_benchmark ? 'text-emerald-400' : 'text-red-400'}>
                    α {fmtPct(result.comparison.alpha_return_pct, 2, true)}pp vs {result.benchmark?.name}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Stat cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <StatCard
              title={<span className="inline-flex items-center gap-1"><Wallet className="w-3 h-3" /> Final Value <MetricInfo metric="final_value" idSuffix="card" /></span>}
              value={fmtMoney(result.final_value, 0)}
              subtitle={`from ${fmtMoney(result.initial_capital, 0)}`}
              valueClass={returnColor(result.total_return_pct)}
            />
            <StatCard
              title={<span className="inline-flex items-center gap-1"><Sparkles className="w-3 h-3" /> CAGR <MetricInfo metric="cagr_pct" idSuffix="card" /></span>}
              value={fmtPct(result.cagr_pct)}
              subtitle="annualised"
              valueClass={returnColor(result.cagr_pct)}
            />
            <StatCard
              title={<span className="inline-flex items-center gap-1"><BarChart3 className="w-3 h-3" /> Sharpe <MetricInfo metric="sharpe_ratio" idSuffix="card" /></span>}
              value={fmtRatio(result.sharpe_ratio)}
              subtitle={result.interpretation.sharpe_label}
              valueClass={result.sharpe_ratio >= 1 ? 'text-emerald-400' : result.sharpe_ratio >= 0 ? 'text-yellow-400' : 'text-red-400'}
            />
            <StatCard
              title={<span className="inline-flex items-center gap-1"><TrendingDown className="w-3 h-3" /> Max DD <MetricInfo metric="max_drawdown_pct" idSuffix="card" /></span>}
              value={fmtPct(result.max_drawdown_pct)}
              subtitle="peak-to-trough"
              valueClass={returnColor(result.max_drawdown_pct)}
            />
          </div>

          {/* Secondary stats */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <SimpleStat label="Volatility"   value={`${result.volatility_pct.toFixed(1)}%`} tooltip="volatility_pct" />
            <SimpleStat label="Sortino"      value={fmtRatio(result.sortino_ratio)} tooltip="sortino_ratio" />
            <SimpleStat label="Rebalances"   value={String(result.n_rebalances)} tooltip="n_rebalances" />
            <SimpleStat label="Tx cost"      value={`${(result.transaction_cost_pct * 10000).toFixed(1)} bps`} tooltip="transaction_cost_pct" />
          </div>

          {/* Benchmark comparison */}
          {result.benchmark && result.comparison && (
            <div className="bg-slate-800 rounded-lg border border-slate-700 p-4">
              <div className="flex items-center gap-2 mb-3">
                <BarChart3 className="w-4 h-4 text-blue-400" />
                <h3 className="text-sm font-semibold">vs {result.benchmark.name}</h3>
                <MetricInfo metric="benchmark" idSuffix="panel" />
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                <div>
                  <div className="text-xs text-slate-400 mb-1">Portfolio</div>
                  <div>Return: <span className={returnColor(result.total_return_pct)}>{fmtPct(result.total_return_pct)}</span></div>
                  <div>CAGR:    <span className={returnColor(result.cagr_pct)}>{fmtPct(result.cagr_pct)}</span></div>
                  <div>Sharpe:  <span>{fmtRatio(result.sharpe_ratio)}</span></div>
                  <div>Max DD:  <span className={returnColor(result.max_drawdown_pct)}>{fmtPct(result.max_drawdown_pct)}</span></div>
                </div>
                <div>
                  <div className="text-xs text-slate-400 mb-1">{result.benchmark.name}</div>
                  <div>Return: <span className={returnColor(result.benchmark.total_return_pct)}>{fmtPct(result.benchmark.total_return_pct)}</span></div>
                  <div>CAGR:    <span className={returnColor(result.benchmark.cagr_pct)}>{fmtPct(result.benchmark.cagr_pct)}</span></div>
                  <div>Sharpe:  <span>{fmtRatio(result.benchmark.sharpe_ratio)}</span></div>
                  <div>Max DD:  <span className={returnColor(result.benchmark.max_drawdown_pct)}>{fmtPct(result.benchmark.max_drawdown_pct)}</span></div>
                </div>
              </div>
              <div className="mt-3 pt-3 border-t border-slate-700 grid grid-cols-3 gap-3 text-xs">
                <div>
                  <span className="inline-flex items-center gap-1 text-slate-500">
                    Alpha return
                    <MetricInfo metric="alpha_return_pct" idSuffix="cmp" />
                  </span>{' '}
                  <span className={result.comparison.alpha_return_pct > 0 ? 'text-emerald-400' : 'text-red-400'}>
                    {fmtPct(result.comparison.alpha_return_pct, 2, true)}pp
                  </span>
                </div>
                <div>
                  <span className="inline-flex items-center gap-1 text-slate-500">
                    Alpha Sharpe
                    <MetricInfo metric="alpha_sharpe" idSuffix="cmp" />
                  </span>{' '}
                  <span className={result.comparison.alpha_sharpe > 0 ? 'text-emerald-400' : 'text-red-400'}>
                    {fmtRatio(result.comparison.alpha_sharpe)}
                  </span>
                </div>
                <div>
                  <span className="inline-flex items-center gap-1 text-slate-500">
                    Lower DD
                    <MetricInfo metric="drawdown_difference_pct" idSuffix="cmp" />
                  </span>{' '}
                  <span className={result.comparison.lower_drawdown ? 'text-emerald-400' : 'text-slate-400'}>
                    {result.comparison.lower_drawdown ? 'Yes' : 'No'}
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Value chart */}
          <div className="bg-slate-800 rounded-lg border border-slate-700 p-4">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <Wallet className="w-4 h-4 text-emerald-400" />
                <h3 className="text-sm font-semibold">Portfolio Value Over Time</h3>
              </div>
              <div className="text-xs text-slate-500">{result.timeseries.length} points</div>
            </div>
            <div className="h-72">
              {valueChartData && <Line data={valueChartData} options={valueChartOptions} />}
            </div>
          </div>

          {/* Weights drift chart */}
          <div className="bg-slate-800 rounded-lg border border-slate-700 p-4">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-blue-400" />
                <h3 className="text-sm font-semibold">Weights Drift</h3>
              </div>
              <div className="text-xs text-slate-500">target vs current</div>
            </div>
            <div className="h-64">
              {weightsChartData && <Line data={weightsChartData} options={weightsChartOptions} />}
            </div>
            <div className="mt-2 flex items-start gap-2 text-xs text-slate-500">
              <Info className="w-3 h-3 mt-0.5 flex-shrink-0" />
              <div>
                {rebalance === 'none'
                  ? 'No rebalancing — weights drift naturally with returns. Stocks that outperformed take a larger share.'
                  : `Rebalancing restores target weights ${result.interpretation.rebalance_label.toLowerCase()}. Spikes show target restorings.`}
              </div>
            </div>
          </div>
        </>
      )}

      {!hasRun && !loading && (
        <div className="bg-slate-800 rounded-lg border border-slate-700 p-12 text-center">
          <BarChart3 className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <h3 className="text-lg font-semibold text-slate-300 mb-2">No backtest yet</h3>
          <p className="text-sm text-slate-400">
            Configure your portfolio above and click "Run Backtest".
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
  label: string;
  value: string;
  tooltip?: string;
}

function SimpleStat({ label, value, tooltip }: SimpleStatProps) {
  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 p-3">
      <div className="text-xs text-slate-400 mb-1 flex items-center gap-1">
        {label}
        {tooltip && <MetricInfo metric={tooltip} />}
      </div>
      <div className="text-base font-semibold text-slate-100">{value}</div>
    </div>
  );
}


