import { useState, useEffect } from 'react';
import { Tooltip as ReactTooltip } from 'react-tooltip';
import 'react-tooltip/dist/react-tooltip.css';
import { apiService, MetricSummary, Asset, CompareResponse } from './api/api';
import {
  TrendingUp,
  TrendingDown,
  AlertTriangle,
  BarChart3,
  Activity,
  Shield,
  LayoutDashboard,
  GitCompare,
  Sparkles,
  Globe,
  Wallet,
  Bitcoin,
  GitBranch,
  Percent,
} from 'lucide-react';
import PriceChart from './components/PriceChart';
import CorrelationMatrix from './components/CorrelationMatrix';
import RollingCorrelationChart from './components/RollingCorrelationChart';
import PortfolioOptimizer from './components/PortfolioOptimizer';
import RiskParityPortfolio from './components/RiskParityPortfolio';
import MacroPanel from './components/MacroPanel';
import SimulateHub from './components/SimulateHub';
import BTCCyclesTab from './components/BTCCyclesTab';
import CyclesTab from './components/CyclesTab';
// Session 37 — Equity Valuations tab
import BuffettIndicatorSection from './components/BuffettIndicatorSection';
import EquityYieldSection from './components/EquityYieldSection';
import TobinQSection from './components/TobinQSection';
import ShillerCapeSection from './components/ShillerCapeSection';
import TrailingPESection from './components/TrailingPESection';
import { MetricInfo, METRIC_EXPLANATIONS } from './components/tooltips';

const PERIODS = ['1mo', '3mo', '6mo', '1y', '2y', '5y'] as const;
type Period = typeof PERIODS[number];

const DEFAULT_SYMBOLS = ['BTC-USD', 'ETH-USD', 'SPY', 'QQQ'];

type TabKey = 'overview' | 'compare' | 'portfolio' | 'macro' | 'simulate' | 'cycles' | 'btc_cycles' | 'equity_valuations';

const TABS: { key: TabKey; label: string; icon: React.ReactNode }[] = [
  { key: 'overview',   label: 'Overview',   icon: <LayoutDashboard className="w-4 h-4" /> },
  { key: 'compare',    label: 'Compare',    icon: <GitCompare className="w-4 h-4" /> },
  { key: 'portfolio',  label: 'Portfolio',  icon: <Sparkles className="w-4 h-4" /> },
  { key: 'macro',      label: 'Macro',      icon: <Globe className="w-4 h-4" /> },
  { key: 'simulate',   label: 'Simulate',   icon: <Wallet className="w-4 h-4" /> },
  { key: 'cycles',     label: 'Cycles',     icon: <GitBranch className="w-4 h-4" /> },
  { key: 'btc_cycles', label: 'BTC Cycles', icon: <Bitcoin className="w-4 h-4" /> },
  { key: 'equity_valuations', label: 'Equity Valuations', icon: <Percent className="w-4 h-4" /> },
];

function App() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [selectedSymbol, setSelectedSymbol] = useState<string>('BTC-USD');
  const [selectedPeriod, setSelectedPeriod] = useState<Period>('2y');
  const [compareSymbols, setCompareSymbols] = useState<string[]>(['BTC-USD', 'ETH-USD', 'SPY']);
  const [metricSummary, setMetricSummary] = useState<MetricSummary | null>(null);
  const [compareData, setCompareData] = useState<CompareResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>('overview');

  useEffect(() => {
    loadAssets();
  }, []);

  useEffect(() => {
    if (selectedSymbol) {
      loadMetricSummary(selectedSymbol, selectedPeriod);
    }
  }, [selectedSymbol, selectedPeriod]);

  useEffect(() => {
    if (compareSymbols.length >= 1) {
      loadCompareData(compareSymbols, selectedPeriod);
    }
  }, [compareSymbols, selectedPeriod]);

  const loadAssets = async () => {
    try {
      const data = await apiService.getAssets();
      setAssets(data);
    } catch (err) {
      console.error('Failed to load assets:', err);
      setError('Failed to connect to API. Is the backend running?');
    }
  };

  const loadMetricSummary = async (symbol: string, period: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiService.getMetricSummary(symbol, period);
      setMetricSummary(data);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load metrics');
      setMetricSummary(null);
    } finally {
      setLoading(false);
    }
  };

  const loadCompareData = async (symbols: string[], period: string) => {
    try {
      const data = await apiService.compareAssets(symbols, period);
      setCompareData(data);
    } catch (err) {
      console.error('Failed to load compare data:', err);
    }
  };

  const toggleCompareSymbol = (symbol: string) => {
    setCompareSymbols(prev =>
      prev.includes(symbol)
        ? prev.filter(s => s !== symbol)
        : [...prev, symbol]
    );
  };

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100">
      {/* Header */}
      <header className="bg-slate-800 border-b border-slate-700 px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <BarChart3 className="w-8 h-8 text-blue-500" />
            <h1 className="text-2xl font-bold">Crypto Risk Dashboard</h1>
          </div>
          <div className="text-slate-400 text-sm">
            Powered by FastAPI + React
          </div>
        </div>
      </header>

      {/* Global tooltip portal — ONE instance for the entire app. */}
      {/* All <MetricInfo> anchors across Overview, Compare, Portfolio, Macro, */}
      {/* Simulate attach to this single id and inherit the dark theme. */}
      <ReactTooltip
        id="app-metric-tooltip"
        place="top"
        className="!bg-slate-900 !text-slate-200 !text-xs !rounded-md !px-3 !py-2 !max-w-xs !z-50 !border !border-slate-700 !shadow-lg"
        delayShow={150}
        style={{ backgroundColor: '#0f172a' }}
      />

      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Global Controls (always visible) */}
        <div className="bg-slate-800 rounded-lg border border-slate-700 px-4 py-3 mb-6">
          <div className="flex flex-wrap gap-4 items-end">
            {/* Symbol Selector */}
            <div>
              <label className="block text-sm text-slate-400 mb-1 inline-flex items-center gap-1">
                Asset
                <MetricInfo metric="global_asset_selector" idSuffix="global" />
              </label>
              <select
                value={selectedSymbol}
                onChange={(e) => setSelectedSymbol(e.target.value)}
                className="bg-slate-900 border border-slate-600 rounded px-3 py-2 text-white focus:outline-none focus:border-blue-500"
              >
                {assets.map(asset => (
                  <option key={asset.symbol} value={asset.symbol}>
                    {asset.symbol} ({asset.name})
                  </option>
                ))}
              </select>
            </div>

            {/* Period Selector */}
            <div>
              <label className="block text-sm text-slate-400 mb-1 inline-flex items-center gap-1">
                Period
                <MetricInfo metric={`global_period_selector.${selectedPeriod}`} text={METRIC_EXPLANATIONS.global_period_selector[selectedPeriod]} idSuffix="global-period" />
              </label>
              <div className="flex gap-1">
                {PERIODS.map(period => (
                  <button
                    key={period}
                    onClick={() => setSelectedPeriod(period)}
                    className={`px-3 py-2 rounded text-sm font-medium transition-colors ${
                      selectedPeriod === period
                        ? 'bg-blue-600 text-white'
                        : 'bg-slate-700 text-slate-300 hover:bg-slate-600'
                    }`}
                  >
                    {period}
                  </button>
                ))}
              </div>
            </div>

            {/* Compare Toggle */}
            <div>
              <label className="block text-sm text-slate-400 mb-1">Compare Universe</label>
              <div className="flex gap-1 flex-wrap">
                {DEFAULT_SYMBOLS.map(symbol => (
                  <button
                    key={symbol}
                    onClick={() => toggleCompareSymbol(symbol)}
                    className={`px-2 py-1 rounded text-xs font-medium transition-colors ${
                      compareSymbols.includes(symbol)
                        ? 'bg-emerald-600 text-white'
                        : 'bg-slate-700 text-slate-400 hover:bg-slate-600'
                    }`}
                  >
                    {symbol.replace('-USD', '')}
                  </button>
                ))}
              </div>
            </div>

            {/* Active asset info */}
            <div className="ml-auto text-right">
              <div className="text-xs text-slate-500">Active</div>
              <div className="text-sm font-medium">
                {selectedSymbol.replace('-USD', '')} · {selectedPeriod}
              </div>
            </div>
          </div>
        </div>

        {/* Tabs */}
        <div className="border-b border-slate-700 mb-6">
          <nav className="flex gap-1">
            {TABS.map(tab => {
              const isActive = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  onClick={() => setActiveTab(tab.key)}
                  className={`flex items-center gap-2 px-4 py-2.5 rounded-t-lg font-medium text-sm transition-colors border-b-2 ${
                    isActive
                      ? 'bg-slate-800 text-white border-blue-500'
                      : 'text-slate-400 border-transparent hover:text-slate-200 hover:bg-slate-800/50'
                  }`}
                >
                  {tab.icon}
                  {tab.label}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Error Display (always visible at top) */}
        {error && (
          <div className="bg-red-900/50 border border-red-700 rounded-lg p-4 mb-6 flex items-center gap-3">
            <AlertTriangle className="w-5 h-5 text-red-400" />
            <span className="text-red-200">{error}</span>
          </div>
        )}

        {/* Loading */}
        {loading && (
          <div className="flex items-center justify-center py-12">
            <Activity className="w-8 h-8 text-blue-500 animate-spin" />
            <span className="ml-3 text-slate-400">Loading metrics...</span>
          </div>
        )}

        {/* Tab Content */}
        {!loading && (
          <>
            {activeTab === 'overview' && (
              <div data-test="tab-overview">
                <OverviewTab
                  metricSummary={metricSummary}
                  selectedSymbol={selectedSymbol}
                  selectedPeriod={selectedPeriod}
                />
              </div>
            )}

            {activeTab === 'compare' && (
              <div data-test="tab-compare">
                <CompareTab
                  compareData={compareData}
                  compareSymbols={compareSymbols}
                  selectedPeriod={selectedPeriod}
                />
              </div>
            )}

            {activeTab === 'portfolio' && (
              <div data-test="tab-portfolio">
                <PortfolioTab
                  compareSymbols={compareSymbols}
                  selectedPeriod={selectedPeriod}
                />
              </div>
            )}

            {activeTab === 'macro' && (
              <div data-test="tab-macro">
                <MacroPanel />
              </div>
            )}

            {activeTab === 'simulate' && (
              <div data-test="tab-simulate">
                <SimulateTab
                  selectedSymbol={selectedSymbol}
                  selectedPeriod={selectedPeriod}
                />
              </div>
            )}

            {activeTab === 'cycles' && (
              <div data-test="tab-cycles">
                <CyclesTab />
              </div>
            )}
            {activeTab === 'btc_cycles' && (
              <div data-test="tab-btc-cycles">
                <BTCCyclesTab />
              </div>
            )}
            {activeTab === 'equity_valuations' && (
              <div className="space-y-4" data-test="tab-equity-valuations">
                <div className="bg-slate-800/40 border border-slate-700 rounded-lg p-4 text-sm text-slate-300">
                  <h2 className="text-lg font-semibold text-slate-100 mb-1">US Equity Market Valuations</h2>
                  <p className="text-slate-400">
                    Five complementary US-equity valuation metrics from FRED quarterly data.
                    Pair the <strong className="text-slate-200">Buffett Indicator</strong> (market cap / GDP) with
                    the <strong className="text-slate-200">Equity Earnings Yield</strong> (real profits / market cap) for
                    a GDP-vs-earnings framing. Add <strong className="text-slate-200">Tobin's Q</strong> for
                    market-vs-replacement-cost, and <strong className="text-slate-200">Shiller CAPE</strong> /
                    <strong className="text-slate-200"> Trailing P/E</strong> for SP500-specific earnings multiples.
                  </p>
                </div>
                <BuffettIndicatorSection />
                <EquityYieldSection defaultPeriod="20y" />
                <TobinQSection />
                <ShillerCapeSection />
                <TrailingPESection />
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}

// ===========================================================================
// Tab: Overview — Price chart + main + secondary metrics for selected asset
// ===========================================================================

interface OverviewTabProps {
  metricSummary: MetricSummary | null;
  selectedSymbol: string;
  selectedPeriod: string;
}

function OverviewTab({ metricSummary, selectedSymbol, selectedPeriod }: OverviewTabProps) {
  if (!metricSummary) {
    return (
      <div className="text-center text-slate-500 py-12">
        Select an asset above to see metrics
      </div>
    );
  }

  return (
    <>
      {/* Price Chart */}
      <PriceChart symbol={selectedSymbol} period={selectedPeriod} />

      <div className="h-6"></div>

      {/* Main metric cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <MetricCard
          title={<span className="inline-flex items-center gap-1"><Activity className="w-4 h-4" /> Volatility <MetricInfo metric="volatility" idSuffix="overview" /></span>}
          value={`${metricSummary.volatility.pct.toFixed(1)}%`}
          subtitle={metricSummary.volatility.category}
          color={getVolatilityColor(metricSummary.volatility.pct)}
        />
        <MetricCard
          title={<span className="inline-flex items-center gap-1"><TrendingUp className="w-4 h-4" /> Sharpe Ratio <MetricInfo metric="sharpe_ratio" idSuffix="overview" /></span>}
          value={metricSummary.sharpe_ratio.value.toFixed(2)}
          subtitle={metricSummary.sharpe_ratio.rating}
          color={getSharpeColor(metricSummary.sharpe_ratio.value)}
        />
        <MetricCard
          title={<span className="inline-flex items-center gap-1"><TrendingDown className="w-4 h-4" /> Max Drawdown <MetricInfo metric="max_drawdown_pct" idSuffix="overview" /></span>}
          value={`${metricSummary.max_drawdown.max_drawdown_pct.toFixed(1)}%`}
          subtitle={metricSummary.max_drawdown.in_drawdown ? 'In drawdown' : 'Not in drawdown'}
          color="red"
        />
        <MetricCard
          title={<span className="inline-flex items-center gap-1"><Shield className="w-4 h-4" /> VaR (95%) <MetricInfo metric="var_95_pct" idSuffix="overview" /></span>}
          value={`${Math.abs(metricSummary.var.var_95_pct).toFixed(2)}%`}
          subtitle="Daily loss limit"
          color={getVarColor(metricSummary.var.var_95_pct)}
        />
      </div>

      {/* Secondary metric cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <SimpleCard title={<span className="inline-flex items-center gap-1">Sortino Ratio <MetricInfo metric="sortino_ratio" idSuffix="overview" /></span>} value={metricSummary.sortino_ratio.value.toFixed(2)} />
        <SimpleCard title={<span className="inline-flex items-center gap-1">Calmar Ratio <MetricInfo metric="calmar_ratio" idSuffix="overview" /></span>} value={metricSummary.calmar_ratio.value.toFixed(2)} />
        <SimpleCard title={<span className="inline-flex items-center gap-1">CVaR (95%) <MetricInfo metric="cvar_95" idSuffix="overview" /></span>} value={`${Math.abs(metricSummary.var.cvar_95).toFixed(2)}%`} />
        <SimpleCard title={<span className="inline-flex items-center gap-1">VaR (99%) <MetricInfo metric="var_99_pct" idSuffix="overview" /></span>} value={`${Math.abs(metricSummary.var.var_99_pct).toFixed(2)}%`} />
      </div>

      {/* Data info */}
      <div className="text-center text-slate-500 text-sm">
        Data points: {metricSummary.data_points} | Period: {metricSummary.period} | Symbol: {metricSummary.symbol}
      </div>
    </>
  );
}

// ===========================================================================
// Tab: Compare — Asset comparison table + Correlation matrix
// ===========================================================================

interface CompareTabProps {
  compareData: CompareResponse | null;
  compareSymbols: string[];
  selectedPeriod: string;
}

function CompareTab({ compareData, compareSymbols, selectedPeriod }: CompareTabProps) {
  if (compareSymbols.length === 0) {
    return (
      <div className="text-center text-slate-500 py-12">
        Select at least 1 asset in "Compare Universe" above to see comparison
      </div>
    );
  }

  return (
    <>
      {/* Comparison Table */}
      {compareData && (
        <div className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden mb-6">
          <div className="px-4 py-3 border-b border-slate-700">
            <h2 className="font-semibold">Asset Comparison</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-slate-700/50">
                <tr>
                  <th className="px-4 py-2 text-left text-sm font-medium text-slate-300">Asset</th>
                  <th className="px-4 py-2 text-right text-sm font-medium text-slate-300">
                    <span className="inline-flex items-center gap-1 justify-end">Price <MetricInfo metric="latest_price" idSuffix="compare-table" /></span>
                  </th>
                  <th className="px-4 py-2 text-right text-sm font-medium text-slate-300">
                    <span className="inline-flex items-center gap-1 justify-end">Volatility <MetricInfo metric="volatility" idSuffix="compare-table" /></span>
                  </th>
                  <th className="px-4 py-2 text-right text-sm font-medium text-slate-300">
                    <span className="inline-flex items-center gap-1 justify-end">Sharpe <MetricInfo metric="sharpe_ratio" idSuffix="compare-table" /></span>
                  </th>
                  <th className="px-4 py-2 text-right text-sm font-medium text-slate-300">
                    <span className="inline-flex items-center gap-1 justify-end">Max DD <MetricInfo metric="max_drawdown_pct" idSuffix="compare-table" /></span>
                  </th>
                  <th className="px-4 py-2 text-right text-sm font-medium text-slate-300">
                    <span className="inline-flex items-center gap-1 justify-end">VaR 95% <MetricInfo metric="var_95_daily" idSuffix="compare-table" /></span>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700">
                {compareData.assets.map(asset => (
                  <tr key={asset.symbol} className="hover:bg-slate-700/30">
                    <td className="px-4 py-3 font-medium">
                      <span className={asset.error ? 'text-red-400' : 'text-white'}>
                        {asset.symbol}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right text-slate-300">
                      {asset.latest_price ? `$${asset.latest_price.toLocaleString()}` : '-'}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {asset.volatility_pct != null ? (
                        <span className={getVolatilityColorClass(asset.volatility_pct)}>
                          {asset.volatility_pct.toFixed(1)}%
                        </span>
                      ) : '-'}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {asset.sharpe_ratio != null ? (
                        <span className={getSharpeColorClass(asset.sharpe_ratio)}>
                          {asset.sharpe_ratio.toFixed(2)}
                        </span>
                      ) : '-'}
                    </td>
                    <td className="px-4 py-3 text-right text-red-400">
                      {asset.max_drawdown_pct != null ? `${asset.max_drawdown_pct.toFixed(1)}%` : '-'}
                    </td>
                    <td className="px-4 py-3 text-right text-red-400">
                      {asset.var_95 != null ? `${(asset.var_95 * 100).toFixed(2)}%` : '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Correlation Matrix */}
      {compareSymbols.length >= 2 && (
        <CorrelationMatrix
          symbols={compareSymbols}
          period={selectedPeriod}
        />
      )}

      {/* Rolling Correlation (Phase 12 / session 34) — time-series view of ρ */}
      {compareSymbols.length >= 2 && (
        <RollingCorrelationChart
          availableSymbols={compareSymbols}
          defaultPeriod={selectedPeriod}
        />
      )}
    </>
  );
}

// ===========================================================================
// Tab: Portfolio — Portfolio Optimizer (MPT)
// ===========================================================================

interface PortfolioTabProps {
  compareSymbols: string[];
  selectedPeriod: string;
}

function PortfolioTab({ compareSymbols, selectedPeriod }: PortfolioTabProps) {
  if (compareSymbols.length < 2) {
    return (
      <div className="bg-slate-800 rounded-lg border border-slate-700 p-12 text-center">
        <Sparkles className="w-12 h-12 text-slate-600 mx-auto mb-3" />
        <h3 className="text-lg font-semibold text-slate-300 mb-2">Need at least 2 assets</h3>
        <p className="text-sm text-slate-400">
          Select 2+ assets in the "Compare Universe" above to run portfolio optimization
        </p>
      </div>
    );
  }

  return (
    <>
      <PortfolioOptimizer
        defaultSymbols={compareSymbols}
        defaultPeriod={selectedPeriod}
      />
      <RiskParityPortfolio
        availableSymbols={compareSymbols}
        defaultPeriod={selectedPeriod}
      />
    </>
  );
}

// ===========================================================================
// Tab: Simulate — DCA Simulator (Phase 4)
// ===========================================================================

interface SimulateTabProps {
  selectedSymbol: string;
  selectedPeriod: string;
}

function SimulateTab({ selectedSymbol, selectedPeriod }: SimulateTabProps) {
  return (
    <SimulateHub
      defaultSymbol={selectedSymbol}
      defaultPeriod={selectedPeriod === '1mo' ? '1y' : selectedPeriod === '3mo' ? '1y' : selectedPeriod === '6mo' ? '1y' : selectedPeriod}
    />
  );
}

// ===========================================================================
// Helper Components
// ===========================================================================

interface MetricCardProps {
  title: React.ReactNode;
  value: string;
  subtitle: string;
  icon?: React.ReactNode;
  color: string;
}

function MetricCard({ title, value, subtitle, icon, color }: MetricCardProps) {
  const colorClasses: Record<string, string> = {
    green: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400',
    yellow: 'bg-yellow-500/10 border-yellow-500/30 text-yellow-400',
    red: 'bg-red-500/10 border-red-500/30 text-red-400',
    blue: 'bg-blue-500/10 border-blue-500/30 text-blue-400',
  };

  return (
    <div className={`rounded-lg border p-4 ${colorClasses[color] || colorClasses.blue}`}>
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm opacity-70">{title}</span>
        {icon}
      </div>
      <div className="text-2xl font-bold mb-1">{value}</div>
      <div className="text-xs opacity-70">{subtitle}</div>
    </div>
  );
}

function SimpleCard({ title, value }: { title: React.ReactNode; value: string }) {
  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 p-4">
      <div className="text-sm text-slate-400 mb-1">{title}</div>
      <div className="text-xl font-semibold">{value}</div>
    </div>
  );
}

// Color helpers
function getVolatilityColor(vol: number): string {
  if (vol < 0.2) return 'green';
  if (vol < 0.4) return 'yellow';
  return 'red';
}

function getSharpeColor(sharpe: number): string {
  if (sharpe >= 1) return 'green';
  if (sharpe >= 0) return 'yellow';
  return 'red';
}

function getVarColor(varPct: number): string {
  if (Math.abs(varPct) < 0.03) return 'green';
  if (Math.abs(varPct) < 0.05) return 'yellow';
  return 'red';
}

function getVolatilityColorClass(vol: number): string {
  if (vol < 0.2) return 'text-emerald-400';
  if (vol < 0.4) return 'text-yellow-400';
  return 'text-red-400';
}

function getSharpeColorClass(sharpe: number): string {
  if (sharpe >= 1) return 'text-emerald-400';
  if (sharpe >= 0) return 'text-yellow-400';
  return 'text-red-400';
}

export default App;