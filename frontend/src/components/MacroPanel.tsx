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
  MacroIndicatorsResponse,
  MacroSummaryResponse,
  MacroSeriesResponse,
  YieldCurveResponse,
} from '../api/api';
import { MetricInfo } from './tooltips';
import BuffettIndicatorSection from './BuffettIndicatorSection';
import EquityYieldSection from './EquityYieldSection';
import {
  Activity,
  TrendingUp,
  TrendingDown,
  Globe,
  DollarSign,
  AlertTriangle,
  Info,
  BarChart3,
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

interface MacroPanelProps {
  defaultIndicator?: string;
}

// Color palette per category
const CATEGORY_COLORS: Record<string, string> = {
  Inflation: 'rgb(249, 115, 22)',   // orange
  Rates:     'rgb(59, 130, 246)',   // blue
  Growth:    'rgb(34, 197, 94)',    // green
  FX:        'rgb(168, 85, 247)',   // purple
  Labour:    'rgb(236, 72, 153)',   // pink
  Other:     'rgb(148, 163, 184)',  // slate
};

function getColor(category: string): string {
  return CATEGORY_COLORS[category] || CATEGORY_COLORS.Other;
}

// Map backend indicator keys → tooltip glossary keys.
// Add new indicators here as we expand the FRED catalogue.
const INDICATOR_TOOLTIPS: Record<string, string> = {
  CPI:           'cpi',
  CPI_YOY:       'cpi',
  CORE_CPI:      'cpi',
  PCE:           'pce',
  CORE_PCE:      'pce',
  FEDFUNDS:      'fed_funds_rate',
  DFF:           'fed_funds_rate',
  GS10:          'yield_10y',
  '10Y_YIELD':   'yield_10y',
  GS2:           'yield_2y',
  '2Y_YIELD':    'yield_2y',
  UNEMPLOYMENT:  'unemployment',
  UNRATE:        'unemployment',
  GDP:           'gdp',
  GDPC1:         'gdp',
  M2:            'm2_money_supply',
  M2SL:          'm2_money_supply',
  DXY_FRED:      'dxy_usd_index',  // trade-weighted USD — strong dollar = risk-off
};

function fmtPct(x: number | null, digits = 2): string {
  if (x === null || x === undefined || Number.isNaN(x)) return 'N/A';
  return `${x.toFixed(digits)}%`;
}

function changeColor(pct: number | null): string {
  if (pct === null) return 'text-slate-400';
  if (pct > 0) return 'text-emerald-400';
  if (pct < 0) return 'text-red-400';
  return 'text-yellow-400';
}

function changeIcon(pct: number | null) {
  if (pct === null) return null;
  if (pct > 0) return <TrendingUp className="w-3 h-3" />;
  if (pct < 0) return <TrendingDown className="w-3 h-3" />;
  return null;
}

export default function MacroPanel({
  defaultIndicator = 'CPI',
}: MacroPanelProps) {
  const [indicatorsResp, setIndicatorsResp] = useState<MacroIndicatorsResponse | null>(null);
  const [summaries, setSummaries] = useState<Record<string, MacroSummaryResponse>>({});
  const [series, setSeries] = useState<MacroSeriesResponse | null>(null);
  const [yieldCurve, setYieldCurve] = useState<YieldCurveResponse | null>(null);
  const [selected, setSelected] = useState<string>(defaultIndicator);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingChart, setLoadingChart] = useState(false);
  const [loadingYield, setLoadingYield] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Load indicators + summaries + yield curve on mount
  useEffect(() => {
    (async () => {
      setLoadingList(true);
      setLoadingYield(true);
      setError(null);
      try {
        const [ind, yc] = await Promise.all([
          apiService.getMacroIndicators(),
          apiService.getYieldCurve(),
        ]);
        setIndicatorsResp(ind);
        setYieldCurve(yc);

        // Fetch summary for each indicator in parallel
        const summaryPromises = ind.indicators.map(meta =>
          apiService.getMacroSummary(meta.key).catch(err => {
            console.error(`Summary failed for ${meta.key}:`, err);
            return null;
          }),
        );
        const summaryResults = await Promise.all(summaryPromises);
        const summaryMap: Record<string, MacroSummaryResponse> = {};
        ind.indicators.forEach((meta, i) => {
          const r = summaryResults[i];
          if (r) summaryMap[meta.key] = r;
        });
        setSummaries(summaryMap);
      } catch (err: any) {
        setError(err?.response?.data?.detail || 'Failed to load macro data');
      } finally {
        setLoadingList(false);
        setLoadingYield(false);
      }
    })();
  }, []);

  // Load series when selection changes
  useEffect(() => {
    if (!selected) return;
    (async () => {
      setLoadingChart(true);
      setError(null);
      try {
        const s = await apiService.getMacroSeries(selected, 2000);
        setSeries(s);
      } catch (err: any) {
        setError(err?.response?.data?.detail || 'Failed to load series');
        setSeries(null);
      } finally {
        setLoadingChart(false);
      }
    })();
  }, [selected]);

  // Build chart data for selected indicator
  const chartData = useMemo(() => {
    if (!series) return null;
    const filtered = series.series.filter(p => p.value !== null);
    return {
      labels: filtered.map(p => p.date),
      datasets: [
        {
          label: series.name,
          data: filtered.map(p => p.value as number),
          borderColor: getColor(series.category),
          backgroundColor: getColor(series.category).replace('rgb', 'rgba').replace(')', ', 0.1)'),
          borderWidth: 2,
          pointRadius: 0,
          pointHoverRadius: 4,
          tension: 0.2,
          fill: true,
        },
      ],
    };
  }, [series]);

  const chartOptions: ChartOptions<'line'> = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      tooltip: {
        mode: 'index',
        intersect: false,
        callbacks: {
          label: (ctx: any) => {
            const v = ctx.parsed.y ?? 0;
            if (series?.unit === 'percent') return ` ${v.toFixed(2)}%`;
            if (series?.unit === 'billions $') {
              if (Math.abs(v) >= 1000) return ` $${(v / 1000).toFixed(2)}T`;
              return ` $${v.toFixed(0)}B`;
            }
            return ` ${v.toLocaleString()}`;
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
        ticks: {
          color: '#94a3b8',
          callback: (v) => {
            if (series?.unit === 'percent') return `${v}%`;
            if (series?.unit === 'billions $') {
              if (typeof v === 'number' && Math.abs(v) >= 1000) return `$${(Number(v) / 1000).toFixed(1)}T`;
              return `$${v}B`;
            }
            return String(v);
          },
        },
        grid: { color: 'rgba(148, 163, 184, 0.1)' },
      },
    },
    interaction: { mode: 'nearest', intersect: false },
  };

  // Yield curve chart data
  const yieldChartData = useMemo(() => {
    if (!yieldCurve) return null;
    return {
      labels: yieldCurve.series.map(p => p.date),
      datasets: [
        {
          label: '10Y Yield',
          data: yieldCurve.series.map(p => p.yield_10y),
          borderColor: 'rgb(34, 197, 94)',
          backgroundColor: 'rgba(34, 197, 94, 0.1)',
          borderWidth: 2,
          pointRadius: 0,
          tension: 0.2,
          fill: false,
        },
        {
          label: '2Y Yield',
          data: yieldCurve.series.map(p => p.yield_2y),
          borderColor: 'rgb(59, 130, 246)',
          backgroundColor: 'rgba(59, 130, 246, 0.1)',
          borderWidth: 2,
          pointRadius: 0,
          tension: 0.2,
          fill: false,
        },
        {
          label: 'Spread (10Y - 2Y)',
          data: yieldCurve.series.map(p => p.spread),
          borderColor: 'rgb(249, 115, 22)',
          backgroundColor: 'rgba(249, 115, 22, 0.1)',
          borderWidth: 2,
          pointRadius: 0,
          tension: 0.2,
          fill: false,
          borderDash: [4, 4],
        },
      ],
    };
  }, [yieldCurve]);

  const yieldChartOptions: ChartOptions<'line'> = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
        labels: { color: '#cbd5e1', boxWidth: 14, font: { size: 12 } },
      },
      tooltip: {
        mode: 'index',
        intersect: false,
        callbacks: {
          label: (ctx: any) => ` ${ctx.dataset.label}: ${ctx.parsed.y.toFixed(2)}%`,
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
      },
    },
  };

  if (loadingList) {
    return (
      <div className="bg-slate-800 rounded-lg border border-slate-700 p-12 flex items-center justify-center">
        <Activity className="w-6 h-6 text-purple-500 animate-spin mr-3" />
        <span className="text-slate-400">Loading macro indicators from FRED...</span>
      </div>
    );
  }

  if (error && !indicatorsResp) {
    return (
      <div className="bg-red-900/50 border border-red-700 rounded-lg p-6 flex items-center gap-3">
        <AlertTriangle className="w-5 h-5 text-red-400" />
        <span className="text-red-200">{error}</span>
      </div>
    );
  }

  if (!indicatorsResp) return null;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-slate-800 rounded-lg border border-slate-700 px-4 py-3 flex items-center gap-3">
        <Globe className="w-5 h-5 text-blue-400" />
        <div className="flex-1">
          <h3 className="font-semibold">Macro Indicators</h3>
          <p className="text-xs text-slate-400">
            Federal Reserve Economic Data (FRED) · {indicatorsResp.indicators.length} indicators ·{' '}
            {Object.keys(summaries).length} loaded
          </p>
        </div>
      </div>

      {/* Yield Curve Section */}
      {!loadingYield && yieldCurve && (
        <div className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-700 flex items-center justify-between flex-wrap gap-2">
            <div className="flex items-center gap-3">
              <DollarSign className="w-5 h-5 text-yellow-400" />
              <div>
                <h3 className="font-semibold inline-flex items-center gap-1">
                  US Treasury Yield Curve
                  <MetricInfo metric="yield_curve_inversion" idSuffix="macro" />
                </h3>
                <p className="text-xs text-slate-400">
                  {yieldCurve.latest_date} · {yieldCurve.data_points} data points (last 5y)
                </p>
              </div>
            </div>
            <div className={`px-3 py-1 rounded text-xs font-medium ${
              yieldCurve.is_inverted
                ? 'bg-red-500/10 border border-red-500/30 text-red-400'
                : 'bg-emerald-500/10 border border-emerald-500/30 text-emerald-400'
            }`}>
              {yieldCurve.interpretation}
            </div>
          </div>

          <div className="p-4 grid grid-cols-1 lg:grid-cols-4 gap-4">
            <div className="lg:col-span-3 h-64">
              {yieldChartData && <Line data={yieldChartData} options={yieldChartOptions} />}
            </div>
            <div className="space-y-2">
              <Stat
                label={<span className="inline-flex items-center gap-1">2Y Yield <MetricInfo metric="yield_2y" idSuffix="macro" /></span>}
                value={fmtPct(yieldCurve.yield_2y)}
                icon={<span className="w-2 h-2 rounded-full bg-blue-500 inline-block" />}
              />
              <Stat
                label={<span className="inline-flex items-center gap-1">10Y Yield <MetricInfo metric="yield_10y" idSuffix="macro" /></span>}
                value={fmtPct(yieldCurve.yield_10y)}
                icon={<span className="w-2 h-2 rounded-full bg-emerald-500 inline-block" />}
              />
              <Stat
                label={<span className="inline-flex items-center gap-1">Spread (10Y - 2Y) <MetricInfo metric="yield_spread" idSuffix="macro" /></span>}
                value={fmtPct(yieldCurve.spread)}
                subValue={`${yieldCurve.spread_bps.toFixed(1)} bps`}
                icon={<span className="w-2 h-2 rounded-full bg-orange-500 inline-block" />}
                valueClass={yieldCurve.is_inverted ? 'text-red-400' : 'text-emerald-400'}
              />
              <Stat
                label={<span className="inline-flex items-center gap-1">Inversion days (6mo) <MetricInfo metric="inversion_days" idSuffix="macro" /></span>}
                value={`${yieldCurve.inversion_days_last_6mo} / ${yieldCurve.total_days_last_6mo}`}
                valueClass={yieldCurve.inversion_days_last_6mo > 0 ? 'text-yellow-400' : 'text-slate-300'}
              />
            </div>
          </div>
        </div>
      )}

      {/* Buffett Indicator Section (Phase 11) */}
      <BuffettIndicatorSection />

      {/* Equity Earnings Yield Section (Session 36) — companion to Buffett */}
      <EquityYieldSection defaultPeriod="20y" />

      {/* Indicator Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {indicatorsResp.indicators.map(meta => {
          const summary = summaries[meta.key];
          const isSelected = selected === meta.key;
          const color = getColor(meta.category);
          return (
            <button
              key={meta.key}
              onClick={() => setSelected(meta.key)}
              className={`text-left bg-slate-800 rounded-lg border p-4 transition-all hover:border-slate-500 ${
                isSelected
                  ? 'border-blue-500 ring-1 ring-blue-500/30'
                  : 'border-slate-700'
              }`}
            >
              <div className="flex items-start justify-between mb-2">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span
                      className="w-2 h-2 rounded-full flex-shrink-0"
                      style={{ backgroundColor: color }}
                    />
                    <div className="text-xs text-slate-400 truncate">{meta.category}</div>
                  </div>
                  <div className="font-semibold mt-1 truncate inline-flex items-center gap-1">
                    {meta.name}
                    {INDICATOR_TOOLTIPS[meta.key] && (
                      <MetricInfo metric={INDICATOR_TOOLTIPS[meta.key]!} idSuffix={`ind-${meta.key}`} />
                    )}
                  </div>
                </div>
                {summary && (
                  <div className="text-xs text-slate-500 whitespace-nowrap">
                    {summary.latest_date}
                  </div>
                )}
              </div>
              {summary ? (
                <>
                  <div className="text-2xl font-bold mb-2">
                    {summary.latest_value_display}
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-xs">
                    <ChangePill label="1M" change={summary.changes['1M']} />
                    <ChangePill label="3M" change={summary.changes['3M']} />
                    <ChangePill label="1Y" change={summary.changes['1Y']} />
                  </div>
                </>
              ) : (
                <div className="text-sm text-slate-500 mt-2">Loading...</div>
              )}
            </button>
          );
        })}
      </div>

      {/* Selected Indicator Chart */}
      <div className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-700 flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-blue-400" />
            <div>
              <h3 className="font-semibold">
                {series?.name ?? indicatorsResp.indicators.find(i => i.key === selected)?.name}
              </h3>
              <p className="text-xs text-slate-400">
                {series && `${series.data_points} data points · ${series.start_date} to ${series.end_date}`}
              </p>
            </div>
          </div>
        </div>

        {loadingChart && (
          <div className="p-12 flex items-center justify-center">
            <Activity className="w-6 h-6 text-blue-500 animate-spin mr-3" />
            <span className="text-slate-400">Loading time series...</span>
          </div>
        )}

        {!loadingChart && chartData && (
          <div className="p-4 h-80">
            <Line data={chartData} options={chartOptions} />
          </div>
        )}

        {!loadingChart && !chartData && (
          <div className="p-12 text-center text-slate-500">
            <Info className="w-8 h-8 mx-auto mb-2 opacity-50" />
            No data available for this indicator
          </div>
        )}
      </div>
    </div>
  );
}

// ----- Sub-components -----

interface StatProps {
  label: React.ReactNode;
  value: string;
  subValue?: string;
  icon?: React.ReactNode;
  valueClass?: string;
}

function Stat({ label, value, subValue, icon, valueClass }: StatProps) {
  return (
    <div className="bg-slate-900/50 rounded p-3 border border-slate-700">
      <div className="flex items-center gap-2 mb-1">
        {icon}
        <span className="text-xs text-slate-400">{label}</span>
      </div>
      <div className={`text-lg font-bold ${valueClass ?? 'text-slate-100'}`}>{value}</div>
      {subValue && <div className="text-xs text-slate-500">{subValue}</div>}
    </div>
  );
}

interface ChangePillProps {
  label: string;
  change: { absolute: number | null; pct: number | null };
}

function ChangePill({ label, change }: ChangePillProps) {
  const pct = change.pct;
  return (
    <div className="bg-slate-900/50 rounded p-1.5">
      <div className="text-slate-500 text-[10px] uppercase tracking-wide">{label}</div>
      <div className={`flex items-center gap-1 text-xs font-mono ${changeColor(pct)}`}>
        {changeIcon(pct)}
        {pct !== null ? `${pct > 0 ? '+' : ''}${pct.toFixed(1)}%` : 'N/A'}
      </div>
    </div>
  );
}