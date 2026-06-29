import { useState, useEffect, useMemo } from 'react';
import { Bar, Scatter } from 'react-chartjs-2';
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
  OptimizeMode,
  OptimizeResponse,
  EfficientFrontierResponse,
} from '../api/api';
import { MetricInfo, METRIC_EXPLANATIONS } from './tooltips';
import {
  Activity,
  PieChart,
  ScatterChart,
  TrendingUp,
  Sparkles,
  AlertTriangle,
  Play,
  Target,
  Shield,
  Info,
} from 'lucide-react';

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

interface PortfolioOptimizerProps {
  defaultSymbols?: string[];
  defaultPeriod?: string;
}

// Asset color palette (consistent across charts)
const ASSET_COLORS: Record<string, string> = {
  'BTC-USD': 'rgb(247, 147, 26)',  // bitcoin orange
  'ETH-USD': 'rgb(98, 126, 234)',  // ethereum blue/purple
  'SPY':     'rgb(34, 197, 94)',   // green
  'QQQ':     'rgb(168, 85, 247)',  // purple
  'DXY':     'rgb(239, 68, 68)',   // red
  'GLD':     'rgb(234, 179, 8)',   // gold
  'TLT':     'rgb(14, 165, 233)',  // sky
  'EURUSD=X':'rgb(20, 184, 166)',  // teal
};

const DEFAULT_PALETTE = [
  'rgb(59, 130, 246)',   // blue
  'rgb(236, 72, 153)',   // pink
  'rgb(34, 197, 94)',    // green
  'rgb(168, 85, 247)',   // purple
  'rgb(234, 179, 8)',    // yellow
  'rgb(239, 68, 68)',    // red
  'rgb(14, 165, 233)',   // sky
  'rgb(249, 115, 22)',   // orange
];

function colorForSymbol(symbol: string, index: number): string {
  return ASSET_COLORS[symbol] || DEFAULT_PALETTE[index % DEFAULT_PALETTE.length];
}

function fmtSym(s: string): string {
  return s.replace('-USD', '').replace('=X', '').slice(0, 6);
}

function fmtPct(x: number, digits = 2): string {
  return `${(x * 100).toFixed(digits)}%`;
}

export default function PortfolioOptimizer({
  defaultSymbols = ['BTC-USD', 'ETH-USD', 'SPY', 'QQQ'],
  defaultPeriod = '1y',
}: PortfolioOptimizerProps) {
  // Inputs
  const [symbols, setSymbols] = useState<string[]>(defaultSymbols);
  const [period, setPeriod] = useState<string>(defaultPeriod);
  const [mode, setMode] = useState<OptimizeMode>('max_sharpe');
  const [targetReturn, setTargetReturn] = useState<number>(0.20);
  const [targetRisk, setTargetRisk] = useState<number>(0.20);
  const [riskFreeRate, setRiskFreeRate] = useState<number>(0.02);

  // Results
  const [optimResult, setOptimResult] = useState<OptimizeResponse | null>(null);
  const [frontier, setFrontier] = useState<EfficientFrontierResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showSettings, setShowSettings] = useState(false);

  // Auto-run on first mount and when key inputs change
  useEffect(() => {
    if (symbols.length >= 2) {
      run();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [symbols, period]);

  const toggleSymbol = (sym: string) => {
    setSymbols(prev =>
      prev.includes(sym) ? prev.filter(s => s !== sym) : [...prev, sym],
    );
  };

  const run = async () => {
    if (symbols.length < 2) {
      setError('Select at least 2 assets.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [optim, front] = await Promise.all([
        apiService.optimizePortfolio({
          symbols,
          period,
          mode,
          target_return: mode === 'target_return' ? targetReturn : null,
          target_risk: mode === 'target_risk' ? targetRisk : null,
          risk_free_rate: riskFreeRate,
        }),
        apiService.getEfficientFrontier(symbols, period, 50, riskFreeRate),
      ]);
      setOptimResult(optim);
      setFrontier(front);
    } catch (err: any) {
      const detail = err?.response?.data?.detail || 'Optimization failed';
      setError(typeof detail === 'string' ? detail : JSON.stringify(detail));
      setOptimResult(null);
      setFrontier(null);
    } finally {
      setLoading(false);
    }
  };

  // ----- Bar chart for weights -----
  const weightsBarData = useMemo(() => {
    if (!optimResult) return null;
    const entries = Object.entries(optimResult.weights).sort((a, b) => b[1] - a[1]);
    return {
      labels: entries.map(([s]) => fmtSym(s)),
      datasets: [
        {
          label: 'Weight',
          data: entries.map(([, w]) => +(w * 100).toFixed(2)),
          backgroundColor: entries.map(([s], i) => colorForSymbol(s, i)),
          borderColor: entries.map(([s], i) => colorForSymbol(s, i)),
          borderWidth: 1,
        },
      ],
    };
  }, [optimResult]);

  const weightsBarOptions: ChartOptions<'bar'> = {
    responsive: true,
    maintainAspectRatio: false,
    indexAxis: 'y' as const,
    plugins: {
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: (ctx: any) => {
            const x = ctx.parsed.x ?? 0;
            return ` ${x.toFixed(2)}%`;
          },
        },
      },
    },
    scales: {
      x: {
        beginAtZero: true,
        max: 100,
        ticks: { color: '#94a3b8', callback: (v) => `${v}%` },
        grid: { color: 'rgba(148, 163, 184, 0.1)' },
      },
      y: {
        ticks: { color: '#cbd5e1' },
        grid: { display: false },
      },
    },
  };

  // ----- Efficient frontier scatter -----
  const frontierData = useMemo(() => {
    if (!frontier) return null;
    const datasets: any[] = [
      {
        label: 'Efficient Frontier',
        data: frontier.frontier.map(p => ({ x: p.volatility * 100, y: p.expected_return * 100 })),
        borderColor: 'rgb(59, 130, 246)',
        backgroundColor: 'rgba(59, 130, 246, 0.15)',
        showLine: true,
        pointRadius: 3,
        pointHoverRadius: 5,
        tension: 0.2,
      },
    ];

    if (frontier.highlights.max_sharpe) {
      datasets.push({
        label: 'Max Sharpe',
        data: [{ x: frontier.highlights.max_sharpe.volatility * 100, y: frontier.highlights.max_sharpe.expected_return * 100 }],
        backgroundColor: 'rgb(34, 197, 94)',
        borderColor: 'white',
        borderWidth: 2,
        pointRadius: 10,
        pointHoverRadius: 12,
        showLine: false,
      });
    }
    if (frontier.highlights.min_volatility) {
      datasets.push({
        label: 'Min Volatility',
        data: [{ x: frontier.highlights.min_volatility.volatility * 100, y: frontier.highlights.min_volatility.expected_return * 100 }],
        backgroundColor: 'rgb(234, 179, 8)',
        borderColor: 'white',
        borderWidth: 2,
        pointRadius: 10,
        pointHoverRadius: 12,
        showLine: false,
      });
    }
    if (frontier.highlights.equal_weight) {
      datasets.push({
        label: 'Equal Weight',
        data: [{ x: frontier.highlights.equal_weight.volatility * 100, y: frontier.highlights.equal_weight.expected_return * 100 }],
        backgroundColor: 'rgb(168, 85, 247)',
        borderColor: 'white',
        borderWidth: 2,
        pointRadius: 9,
        pointHoverRadius: 11,
        showLine: false,
      });
    }
    if (optimResult) {
      datasets.push({
        label: 'Current Selection',
        data: [{ x: optimResult.volatility * 100, y: optimResult.expected_return * 100 }],
        backgroundColor: 'rgb(239, 68, 68)',
        borderColor: 'white',
        borderWidth: 2,
        pointRadius: 11,
        pointHoverRadius: 13,
        pointStyle: 'rectRot',
        showLine: false,
      });
    }

    return { datasets };
  }, [frontier, optimResult]);

  const frontierOptions: ChartOptions<'scatter'> = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'bottom',
        labels: { color: '#cbd5e1', boxWidth: 12, font: { size: 11 } },
      },
      tooltip: {
        callbacks: {
          label: (ctx: any) => {
            const x = ctx.parsed.x ?? 0;
            const y = ctx.parsed.y ?? 0;
            return ` Vol: ${x.toFixed(2)}%, Return: ${y.toFixed(2)}%`;
          },
        },
      },
    },
    scales: {
      x: {
        title: { display: true, text: 'Volatility (annualized)', color: '#94a3b8' },
        ticks: { color: '#94a3b8', callback: (v) => `${v}%` },
        grid: { color: 'rgba(148, 163, 184, 0.1)' },
      },
      y: {
        title: { display: true, text: 'Expected Return (annualized)', color: '#94a3b8' },
        ticks: { color: '#94a3b8', callback: (v) => `${v}%` },
        grid: { color: 'rgba(148, 163, 184, 0.1)' },
      },
    },
  };

  const sharpeColor = (s: number) =>
    s >= 1 ? 'text-emerald-400' : s >= 0 ? 'text-yellow-400' : 'text-red-400';
  const returnColor = (r: number) =>
    r >= 0.10 ? 'text-emerald-400' : r >= 0 ? 'text-yellow-400' : 'text-red-400';

  const canRun = symbols.length >= 2 && !loading;

  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-700 flex items-center justify-between flex-wrap gap-2">
        <div className="flex items-center gap-3">
          <Sparkles className="w-5 h-5 text-purple-400" />
          <div>
            <h3 className="font-semibold">Portfolio Optimizer (Markowitz MPT)</h3>
            <p className="text-xs text-slate-400">
              Mean-Variance optimization · Efficient Frontier · Risk decomposition
            </p>
          </div>
        </div>
        <button
          onClick={() => setShowSettings(s => !s)}
          className="text-xs text-slate-400 hover:text-slate-200 px-2 py-1 rounded border border-slate-700"
        >
          {showSettings ? 'Hide' : 'Show'} settings
        </button>
      </div>

      {/* Controls */}
      <div className="p-4 space-y-4">
        {/* Symbol multi-select */}
        <div>
          <label className="block text-xs font-medium text-slate-400 mb-2">
            Asset Universe ({symbols.length} selected)
          </label>
          <div className="flex flex-wrap gap-2">
            {Object.keys(ASSET_COLORS).map(sym => {
              const isSel = symbols.includes(sym);
              return (
                <button
                  key={sym}
                  onClick={() => toggleSymbol(sym)}
                  className={`px-3 py-1.5 rounded text-xs font-medium transition-colors border ${
                    isSel
                      ? 'bg-slate-700 text-white border-transparent'
                      : 'bg-slate-900 text-slate-400 border-slate-700 hover:border-slate-500'
                  }`}
                  style={
                    isSel
                      ? { borderLeft: `4px solid ${ASSET_COLORS[sym] || '#64748b'}` }
                      : undefined
                  }
                >
                  {fmtSym(sym)}
                </button>
              );
            })}
          </div>
        </div>

        {/* Period + Mode */}
        <div className="flex flex-wrap gap-4 items-end">
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Period</label>
            <div className="flex gap-1">
              {['3mo', '6mo', '1y', '2y', '5y'].map(p => (
                <button
                  key={p}
                  onClick={() => setPeriod(p)}
                  className={`px-3 py-1.5 rounded text-xs font-medium transition-colors ${
                    period === p
                      ? 'bg-blue-600 text-white'
                      : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>

          <div className="flex-1 min-w-[260px]">
            <label className="block text-xs font-medium text-slate-400 mb-1 inline-flex items-center gap-1">
              Optimization Mode
              <MetricInfo metric={`optimize_mode.${mode}`} text={METRIC_EXPLANATIONS.optimize_mode[mode]} idSuffix="mode" />
            </label>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-1">
              {(
                [
                  { key: 'max_sharpe',     label: 'Max Sharpe',     icon: <TrendingUp className="w-3 h-3" /> },
                  { key: 'min_volatility', label: 'Min Volatility', icon: <Shield className="w-3 h-3" /> },
                  { key: 'target_return',  label: 'Target Return',  icon: <Target className="w-3 h-3" /> },
                  { key: 'target_risk',    label: 'Target Risk',    icon: <Activity className="w-3 h-3" /> },
                ] as { key: OptimizeMode; label: string; icon: JSX.Element }[]
              ).map(({ key, label, icon }) => (
                <button
                  key={key}
                  onClick={() => setMode(key)}
                  className={`flex items-center justify-center gap-1.5 px-2 py-1.5 rounded text-xs font-medium transition-colors ${
                    mode === key
                      ? 'bg-purple-600 text-white'
                      : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                  }`}
                >
                  {icon}
                  {label}
                </button>
              ))}
            </div>
          </div>

          <button
            onClick={run}
            disabled={!canRun}
            className={`flex items-center gap-2 px-4 py-2 rounded font-medium text-sm transition-colors ${
              canRun
                ? 'bg-blue-600 hover:bg-blue-500 text-white'
                : 'bg-slate-700 text-slate-500 cursor-not-allowed'
            }`}
          >
            <Play className="w-4 h-4" />
            {loading ? 'Optimizing...' : 'Optimize'}
          </button>
        </div>

        {/* Conditional inputs for target modes */}
        {(mode === 'target_return' || mode === 'target_risk') && (
          <div className="bg-slate-900/50 rounded p-3 border border-slate-700">
            {mode === 'target_return' && (
              <div className="flex items-center gap-3">
                <label className="text-xs text-slate-400 whitespace-nowrap">
                  Target Return (annualized):
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="-1"
                  max="5"
                  value={targetReturn}
                  onChange={e => setTargetReturn(parseFloat(e.target.value) || 0)}
                  className="bg-slate-800 border border-slate-600 rounded px-2 py-1 text-white text-sm w-24 focus:outline-none focus:border-blue-500"
                />
                <span className="text-xs text-slate-400">
                  = {fmtPct(targetReturn, 1)} · Min-vol portfolio achieving this return
                </span>
              </div>
            )}
            {mode === 'target_risk' && (
              <div className="flex items-center gap-3">
                <label className="text-xs text-slate-400 whitespace-nowrap">
                  Target Volatility (max, annualized):
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  max="5"
                  value={targetRisk}
                  onChange={e => setTargetRisk(parseFloat(e.target.value) || 0)}
                  className="bg-slate-800 border border-slate-600 rounded px-2 py-1 text-white text-sm w-24 focus:outline-none focus:border-blue-500"
                />
                <span className="text-xs text-slate-400">
                  = {fmtPct(targetRisk, 1)} · Max-return portfolio at this risk cap
                </span>
              </div>
            )}
          </div>
        )}

        {/* Optional settings */}
        {showSettings && (
          <div className="bg-slate-900/50 rounded p-3 border border-slate-700 flex items-center gap-3">
            <label className="text-xs text-slate-400 whitespace-nowrap inline-flex items-center gap-1">
              Risk-free rate (annualized):
              <MetricInfo metric="risk_free_rate_portfolio" idSuffix="settings" />
            </label>
            <input
              type="number"
              step="0.001"
              min="0"
              max="0.20"
              value={riskFreeRate}
              onChange={e => setRiskFreeRate(parseFloat(e.target.value) || 0)}
              className="bg-slate-800 border border-slate-600 rounded px-2 py-1 text-white text-sm w-24 focus:outline-none focus:border-blue-500"
            />
            <span className="text-xs text-slate-500">
              = {fmtPct(riskFreeRate, 2)} (default 2%, used for Sharpe ratio)
            </span>
          </div>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="px-4 pb-4">
          <div className="bg-red-900/50 border border-red-700 rounded p-3 flex items-center gap-2 text-red-200 text-sm">
            <AlertTriangle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="p-8 flex items-center justify-center">
          <Activity className="w-6 h-6 text-purple-500 animate-spin mr-3" />
          <span className="text-slate-400">Running optimization + efficient frontier...</span>
        </div>
      )}

      {/* Results */}
      {!loading && optimResult && frontier && (
        <div className="border-t border-slate-700">
          {/* Stats cards */}
          <div className="p-4 grid grid-cols-2 md:grid-cols-4 gap-3">
            <StatCard
              title={<span className="inline-flex items-center gap-1"><TrendingUp className="w-3 h-3" /> Expected Return <MetricInfo metric="expected_return" idSuffix="portfolio" /></span>}
              value={fmtPct(optimResult.expected_return, 2)}
              color={returnColor(optimResult.expected_return)}
            />
            <StatCard
              title={<span className="inline-flex items-center gap-1"><Activity className="w-3 h-3" /> Volatility <MetricInfo metric="volatility" idSuffix="portfolio" /></span>}
              value={fmtPct(optimResult.volatility, 2)}
              color="text-yellow-400"
            />
            <StatCard
              title={<span className="inline-flex items-center gap-1"><Sparkles className="w-3 h-3" /> Sharpe Ratio <MetricInfo metric="sharpe_ratio" idSuffix="portfolio" /></span>}
              value={optimResult.sharpe_ratio.toFixed(3)}
              color={sharpeColor(optimResult.sharpe_ratio)}
            />
            <StatCard
              title={<span className="inline-flex items-center gap-1"><PieChart className="w-3 h-3" /> Diversification <MetricInfo metric="diversification" idSuffix="portfolio" /></span>}
              value={optimResult.diversification.category}
              color={
                optimResult.diversification.score >= 0.8
                  ? 'text-emerald-400'
                  : optimResult.diversification.score >= 0.4
                  ? 'text-yellow-400'
                  : 'text-red-400'
              }
              small
            />
          </div>

          {/* Weights + Risk Contributions */}
          <div className="px-4 pb-4 grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* Weights bar chart */}
            <div className="bg-slate-900/50 rounded border border-slate-700 p-3">
              <div className="flex items-center gap-2 mb-2">
                <PieChart className="w-4 h-4 text-blue-400" />
                <h4 className="text-sm font-medium inline-flex items-center gap-1">
                    Optimal Weights
                    <MetricInfo metric="risk_contribution" idSuffix="weights" />
                  </h4>
                <span className="text-xs text-slate-500 ml-auto">
                  Method: {optimResult.method}
                </span>
              </div>
              <div className="h-64">
                {weightsBarData && <Bar data={weightsBarData} options={weightsBarOptions} />}
              </div>
            </div>

            {/* Risk contributions table */}
            <div className="bg-slate-900/50 rounded border border-slate-700 p-3">
              <div className="flex items-center gap-2 mb-2">
                <Shield className="w-4 h-4 text-orange-400" />
                <h4 className="text-sm font-medium inline-flex items-center gap-1">
                    Risk Contributions
                    <MetricInfo metric="risk_contribution" idSuffix="table" />
                  </h4>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead className="text-slate-400 border-b border-slate-700">
                    <tr>
                      <th className="text-left py-1.5 font-medium">Asset</th>
                      <th className="text-right py-1.5 font-medium">Weight</th>
                      <th className="text-right py-1.5 font-medium">Marginal</th>
                      <th className="text-right py-1.5 font-medium">Risk %</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-700/50">
                    {Object.entries(optimResult.weights)
                      .sort((a, b) => b[1] - a[1])
                      .map(([sym, w]) => {
                        const rc = optimResult.risk_contributions[sym];
                        return (
                          <tr key={sym}>
                            <td className="py-1.5">
                              <div className="flex items-center gap-2">
                                <span
                                  className="w-2 h-2 rounded-full"
                                  style={{ backgroundColor: colorForSymbol(sym, 0) }}
                                />
                                {fmtSym(sym)}
                              </div>
                            </td>
                            <td className="text-right font-mono">{fmtPct(w, 2)}</td>
                            <td className="text-right font-mono text-slate-400">
                              {rc.marginal_contribution.toFixed(3)}
                            </td>
                            <td className="text-right font-mono">
                              <span
                                className={
                                  rc.risk_contribution_pct > 50
                                    ? 'text-red-400'
                                    : rc.risk_contribution_pct > 25
                                    ? 'text-yellow-400'
                                    : 'text-emerald-400'
                                }
                              >
                                {rc.risk_contribution_pct.toFixed(1)}%
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                  </tbody>
                </table>
              </div>
              <div className="mt-2 pt-2 border-t border-slate-700 text-xs text-slate-400">
                <Info className="w-3 h-3 inline mr-1" />
                Risk % = asset's contribution to total portfolio risk (sums to 100%)
              </div>
            </div>
          </div>

          {/* Efficient frontier scatter */}
          <div className="px-4 pb-4">
            <div className="bg-slate-900/50 rounded border border-slate-700 p-3">
              <div className="flex items-center justify-between mb-2 flex-wrap gap-2">
                <div className="flex items-center gap-2">
                  <ScatterChart className="w-4 h-4 text-purple-400" />
                  <h4 className="text-sm font-medium inline-flex items-center gap-1">
                    Efficient Frontier
                    <MetricInfo metric="efficient_frontier" idSuffix="portfolio" />
                  </h4>
                </div>
                <div className="text-xs text-slate-400">
                  {frontier.n_points} frontier points · {frontier.data_points} daily returns · {frontier.trading_days} trading days/year
                </div>
              </div>
              <div className="h-80">
                {frontierData && <Scatter data={frontierData} options={frontierOptions} />}
              </div>
            </div>
          </div>

          {/* Highlights strip */}
          <div className="px-4 pb-4 grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
            <HighlightCard
              label={<span className="inline-flex items-center gap-1">Max Sharpe <MetricInfo metric="max_sharpe_portfolio" idSuffix="hl" /></span>}
              color="emerald"
              data={frontier.highlights.max_sharpe}
            />
            <HighlightCard
              label={<span className="inline-flex items-center gap-1">Min Volatility <MetricInfo metric="min_volatility_portfolio" idSuffix="hl" /></span>}
              color="yellow"
              data={frontier.highlights.min_volatility}
            />
            <HighlightCard
              label={<span className="inline-flex items-center gap-1">Equal Weight <MetricInfo metric="equal_weight_portfolio" idSuffix="hl" /></span>}
              color="purple"
              data={frontier.highlights.equal_weight}
            />
            <HighlightCard
              label={<span className="inline-flex items-center gap-1">Current Selection <MetricInfo metric="current_selection_portfolio" idSuffix="hl" /></span>}
              color="red"
              data={{
                weights: optimResult.weights,
                expected_return: optimResult.expected_return,
                volatility: optimResult.volatility,
                sharpe_ratio: optimResult.sharpe_ratio,
              }}
            />
          </div>
        </div>
      )}
    </div>
  );
}

// ----- Sub-components -----

interface StatCardProps {
  title: React.ReactNode;
  value: string;
  color: string;
  icon?: React.ReactNode;
  small?: boolean;
}

function StatCard({ title, value, color, icon, small }: StatCardProps) {
  return (
    <div className="bg-slate-900/50 border border-slate-700 rounded-lg p-3">
      <div className="flex items-center justify-between mb-1">
        <span className="text-xs text-slate-400">{title}</span>
        <span className="text-slate-500">{icon}</span>
      </div>
      <div className={`font-bold ${small ? 'text-sm' : 'text-xl'} ${color}`}>
        {value}
      </div>
    </div>
  );
}

interface HighlightCardProps {
  label: React.ReactNode;
  color: 'emerald' | 'yellow' | 'purple' | 'red';
  data: {
    weights: Record<string, number>;
    expected_return: number;
    volatility: number;
    sharpe_ratio: number;
  } | null;
}

function HighlightCard({ label, color, data }: HighlightCardProps) {
  const colorClasses = {
    emerald: 'border-emerald-500/30 bg-emerald-500/5',
    yellow: 'border-yellow-500/30 bg-yellow-500/5',
    purple: 'border-purple-500/30 bg-purple-500/5',
    red: 'border-red-500/30 bg-red-500/5',
  };
  const dotClasses = {
    emerald: 'bg-emerald-400',
    yellow: 'bg-yellow-400',
    purple: 'bg-purple-400',
    red: 'bg-red-400',
  };

  if (!data) {
    return (
      <div className={`rounded border ${colorClasses[color]} p-3`}>
        <div className="flex items-center gap-2 text-slate-400">
          <span className={`w-2 h-2 rounded-full ${dotClasses[color]}`} />
          <span>{label}</span>
        </div>
        <div className="text-xs text-slate-500 mt-1">unavailable</div>
      </div>
    );
  }

  // Show top 3 weights
  const topWeights = Object.entries(data.weights)
    .filter(([, w]) => w > 0.001)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3);

  return (
    <div className={`rounded border ${colorClasses[color]} p-3`}>
      <div className="flex items-center gap-2 mb-1">
        <span className={`w-2 h-2 rounded-full ${dotClasses[color]}`} />
        <span className="text-slate-300 font-medium">{label}</span>
      </div>
      <div className="grid grid-cols-3 gap-2 text-xs mb-2">
        <div>
          <div className="text-slate-500">Return</div>
          <div className="font-mono">{fmtPct(data.expected_return, 1)}</div>
        </div>
        <div>
          <div className="text-slate-500">Vol</div>
          <div className="font-mono">{fmtPct(data.volatility, 1)}</div>
        </div>
        <div>
          <div className="text-slate-500">Sharpe</div>
          <div className="font-mono">{data.sharpe_ratio.toFixed(2)}</div>
        </div>
      </div>
      <div className="space-y-0.5">
        {topWeights.map(([sym, w]) => (
          <div key={sym} className="flex items-center justify-between text-xs">
            <span className="text-slate-400">{fmtSym(sym)}</span>
            <span className="font-mono text-slate-300">{fmtPct(w, 1)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}