import { useState, useEffect, useCallback } from 'react';
import { Doughnut, Bar, Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  PointElement,
  LineElement,
  TimeScale,
  Filler,
  Title,
  Tooltip,
  Legend,
  ChartOptions,
} from 'chart.js';
import {
  apiService,
  BTCDominanceResponse,
  BTCDominanceHistoryResponse,
} from '../api/api';
import {
  Activity,
  AlertCircle,
  RefreshCw,
  Globe,
  TrendingUp,
  ArrowUpRight,
  ArrowDownRight,
} from 'lucide-react';
import { MetricInfo } from './tooltips';

ChartJS.register(
  CategoryScale,
  LinearScale,
  TimeScale,
  BarElement,
  ArcElement,
  PointElement,
  LineElement,
  Filler,
  Title,
  Tooltip,
  Legend,
);

const STABLECOINS = ['usdt', 'usdc', 'dai', 'busd', 'tusd', 'frax'];

// Pretty-name map for the top coins shown in the bar chart
const COIN_PRETTY: Record<string, string> = {
  btc: 'Bitcoin',
  eth: 'Ethereum',
  usdt: 'Tether',
  usdc: 'USD Coin',
  bnb: 'BNB',
  xrp: 'XRP',
  sol: 'Solana',
  trx: 'TRON',
  steth: 'Lido stETH',
  doge: 'Dogecoin',
  ada: 'Cardano',
  ton: 'Toncoin',
  shib: 'Shiba Inu',
  avax: 'Avalanche',
  link: 'Chainlink',
  wbtc: 'Wrapped BTC',
  dot: 'Polkadot',
  near: 'NEAR',
  matic: 'Polygon',
  ltc: 'Litecoin',
  hbar: 'Hedera',
  bch: 'Bitcoin Cash',
  atom: 'Cosmos',
  uni: 'Uniswap',
};

const HISTORY_PERIODS = [
  { key: '30d',  label: '30D' },
  { key: '90d',  label: '90D' },
  { key: '180d', label: '180D' },
  { key: '1y',   label: '1Y' },
];

/**
 * Market Dominance section — Bitcoin's share of the crypto market.
 *
 * Combines two data sources:
 *   * Current snapshot from CoinGecko /global (cached 30 min upstream)
 *       — BTC / ETH / Stablecoin / Top-altcoin dominance percentages,
 *         total market cap, 24h volume, active cryptocurrencies count.
 *   * Historical chart from /api/btc/dominance/history
 *       — Daily BTC / ETH / Stablecoin / Alts dominance series (30d–1y),
 *         plus per-series stats (current / min / max / avg / dates) for
 *         fractal/cycle analysis.
 */
export default function MarketDominanceSection() {
  const [data, setData] = useState<BTCDominanceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [historyPeriod, setHistoryPeriod] = useState('1y');
  const [history, setHistory] = useState<BTCDominanceHistoryResponse | null>(null);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const d = await apiService.getBTCDominance();
      setData(d);
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to load market data');
    } finally {
      setLoading(false);
    }
  };

  const loadHistory = useCallback(async (period: string) => {
    setHistoryLoading(true);
    setHistoryError(null);
    try {
      const h = await apiService.getBTCDominanceHistory(period, 20);
      setHistory(h);
    } catch (e: any) {
      setHistoryError(
        e?.response?.data?.detail || 'Failed to load dominance history',
      );
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    loadHistory(historyPeriod);
  }, [historyPeriod, loadHistory]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12 text-slate-400">
        <Activity className="w-6 h-6 animate-spin mr-2" /> Loading market data…
      </div>
    );
  }
  if (error) {
    return (
      <div className="bg-red-900/40 border border-red-700 rounded p-4 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-red-300 flex-shrink-0 mt-0.5" />
        <div>
          <div className="font-medium text-red-200">Failed to load market data</div>
          <div className="text-sm text-red-300 mt-1">{error}</div>
          <button onClick={load} className="mt-2 text-xs underline text-red-200 hover:text-red-100">
            Retry
          </button>
        </div>
      </div>
    );
  }
  if (!data) return null;

  // ---- Snapshot chart data ---------------------------------------------------

  const btc = data.btc_dominance_pct ?? 0;
  const eth = data.eth_dominance_pct ?? 0;
  const stable = data.stablecoin_dominance_pct ?? 0;
  const othersPct = Math.max(0, 100 - btc - eth - stable);

  const doughnutData = {
    labels: ['Bitcoin', 'Ethereum', 'Stablecoins', 'Other alts'],
    datasets: [
      {
        data: [btc, eth, stable, othersPct],
        backgroundColor: ['#f7931a', '#627eea', '#26a17b', '#94a3b8'],
        borderColor: '#0f172a',
        borderWidth: 2,
      },
    ],
  };

  const doughnutOpts: ChartOptions<'doughnut'> = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'bottom',
        labels: { color: '#cbd5e1', font: { size: 11 }, padding: 12 },
      },
      tooltip: {
        backgroundColor: '#0f172a',
        titleColor: '#e2e8f0',
        bodyColor: '#cbd5e1',
        borderColor: '#334155',
        borderWidth: 1,
        callbacks: {
          label: (ctx) => `${ctx.label}: ${(ctx.parsed as number).toFixed(1)}%`,
        },
      },
    },
    cutout: '60%',
  };

  const topAlts = Object.entries(data.market_cap_percentage)
    .filter(([k]) => k !== 'btc' && k !== 'eth' && !STABLECOINS.includes(k))
    .slice(0, 10);

  const altBarData = {
    labels: topAlts.map(([k]) => COIN_PRETTY[k] ?? k.toUpperCase()),
    datasets: [
      {
        label: 'Market share %',
        data: topAlts.map(([, v]) => v),
        backgroundColor: '#a78bfa',
        borderRadius: 4,
      },
    ],
  };

  const altBarOpts: ChartOptions<'bar'> = {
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
        callbacks: { label: (ctx) => `${(ctx.parsed.x as number).toFixed(2)}% of total mcap` },
      },
    },
    scales: {
      x: {
        ticks: { color: '#94a3b8', callback: (v) => `${v}%` },
        grid: { color: '#1e293b' },
      },
      y: {
        ticks: { color: '#cbd5e1' },
        grid: { display: false },
      },
    },
  };

  // ---- History chart data ---------------------------------------------------

  const historyLineData = history
    ? {
        labels: history.series.btc_dominance.map((p) => p.date),
        datasets: [
          {
            label: `BTC (top-${history.top_n})`,
            data: history.series.btc_dominance.map((p) => p.value),
            borderColor: '#f7931a',
            backgroundColor: 'rgba(247, 147, 26, 0.10)',
            borderWidth: 2,
            tension: 0.25,
            pointRadius: 0,
            pointHoverRadius: 4,
            fill: true,
            spanGaps: true,
          },
          {
            label: 'ETH',
            data: history.series.eth_dominance.map((p) => p.value),
            borderColor: '#627eea',
            backgroundColor: 'rgba(98, 126, 234, 0.05)',
            borderWidth: 2,
            tension: 0.25,
            pointRadius: 0,
            pointHoverRadius: 4,
            fill: false,
            spanGaps: true,
          },
          {
            label: 'Stablecoins',
            data: history.series.stablecoin_share.map((p) => p.value),
            borderColor: '#26a17b',
            backgroundColor: 'rgba(38, 161, 123, 0.05)',
            borderWidth: 2,
            tension: 0.25,
            pointRadius: 0,
            pointHoverRadius: 4,
            fill: false,
            spanGaps: true,
          },
          {
            label: 'Alts',
            data: history.series.alt_share.map((p) => p.value),
            borderColor: '#94a3b8',
            backgroundColor: 'rgba(148, 163, 184, 0.05)',
            borderWidth: 2,
            borderDash: [4, 4],
            tension: 0.25,
            pointRadius: 0,
            pointHoverRadius: 4,
            fill: false,
            spanGaps: true,
          },
        ],
      }
    : null;

  const historyLineOpts: ChartOptions<'line'> = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: {
        position: 'top',
        labels: {
          color: '#cbd5e1',
          font: { size: 11 },
          boxWidth: 14,
          padding: 12,
        },
      },
      tooltip: {
        backgroundColor: '#0f172a',
        titleColor: '#e2e8f0',
        bodyColor: '#cbd5e1',
        borderColor: '#334155',
        borderWidth: 1,
        callbacks: {
          title: (items) => {
            const label = items[0]?.label;
            if (!label) return '';
            return new Date(label).toLocaleDateString('en-US', {
              month: 'short',
              day: 'numeric',
              year: 'numeric',
            });
          },
          label: (ctx) => {
            const v = ctx.parsed.y as number | null;
            if (v == null) return ` ${ctx.dataset.label}: —`;
            return ` ${ctx.dataset.label}: ${v.toFixed(2)}%`;
          },
        },
      },
    },
    scales: {
      x: {
        ticks: {
          color: '#94a3b8',
          font: { size: 10 },
          maxTicksLimit: 8,
          callback: function (this: any, val: any, _idx: number) {
            const label = this.getLabelForValue(val);
            const d = new Date(label);
            if (Number.isNaN(d.getTime())) return '';
            return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
          },
        },
        grid: { color: '#1e293b' },
      },
      y: {
        ticks: {
          color: '#94a3b8',
          font: { size: 10 },
          callback: (v) => `${v}%`,
        },
        grid: { color: '#1e293b' },
        beginAtZero: false,
      },
    },
  };

  const updatedAt = data.updated_at
    ? new Date(data.updated_at).toLocaleString()
    : '—';

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h3 className="font-semibold inline-flex items-center gap-2">
          <Globe className="w-4 h-4 text-blue-400" />
          Market Dominance
          <MetricInfo metric="market_dominance_overview" idSuffix="btc-dominance" />
        </h3>
        <div className="flex items-center gap-3">
          <span className="text-xs text-slate-400">
            source: <span className="text-slate-200">{data.source}</span> · updated {updatedAt}
          </span>
          <button onClick={load} className="text-slate-400 hover:text-slate-200" title="Refresh">
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* 4 KPI cards row */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <KPICard
          label="BTC Dominance"
          value={btc != null ? `${btc.toFixed(2)}%` : '—'}
          accent="#f7931a"
          tooltip="btc_dominance"
        />
        <KPICard
          label="ETH Dominance"
          value={eth != null ? `${eth.toFixed(2)}%` : '—'}
          accent="#627eea"
          tooltip="eth_dominance"
        />
        <KPICard
          label="Stablecoin share"
          value={stable != null ? `${stable.toFixed(2)}%` : '—'}
          accent="#26a17b"
          tooltip="stablecoin_dominance"
        />
        <KPICard
          label="Total Market Cap"
          value={data.total_market_cap_display ?? '—'}
          accent="#60a5fa"
          tooltip="total_market_cap"
        />
      </div>

      {/* Two side-by-side snapshot charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
          <h4 className="font-semibold mb-3 inline-flex items-center gap-2">
            Crypto market share
            <MetricInfo metric="btc_dominance" idSuffix="btc-dominance" />
          </h4>
          <div className="h-72 flex items-center justify-center">
            <Doughnut data={doughnutData} options={doughnutOpts} />
          </div>
        </div>

        <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
          <h4 className="font-semibold mb-3 inline-flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-purple-400" />
            Top 10 altcoins
            <MetricInfo metric="altcoin_breakdown" idSuffix="btc-dominance" />
          </h4>
          <div className="h-72">
            <Bar data={altBarData} options={altBarOpts} />
          </div>
        </div>
      </div>

      {/* Activity strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <StatPill label="24h Volume" value={data.total_volume_24h_display ?? '—'} />
        <StatPill label="Active Cryptos" value={(data.active_cryptocurrencies ?? 0).toLocaleString()} />
        <StatPill label="BTC + ETH combined" value={`${(btc + eth).toFixed(2)}%`} />
        <StatPill label="Other + Stable" value={`${(stable + othersPct).toFixed(2)}%`} />
      </div>

      {/* --------------------------------------------------------------- */}
      {/* History chart (NEW) */}
      {/* --------------------------------------------------------------- */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
          <h4 className="font-semibold inline-flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-orange-400" />
            Dominance history — observe fractals &amp; key levels
            <MetricInfo metric="btc_dominance_history" idSuffix="btc-dominance" />
          </h4>
          <div className="flex items-center gap-2">
            <div className="inline-flex rounded-md overflow-hidden border border-slate-700">
              {HISTORY_PERIODS.map((p) => (
                <button
                  key={p.key}
                  onClick={() => setHistoryPeriod(p.key)}
                  className={`px-3 py-1 text-xs font-medium transition-colors ${
                    historyPeriod === p.key
                      ? 'bg-orange-500 text-slate-900'
                      : 'bg-slate-900 text-slate-400 hover:bg-slate-700 hover:text-slate-200'
                  }`}
                >
                  {p.label}
                </button>
              ))}
            </div>
            <button
              onClick={() => loadHistory(historyPeriod)}
              className="text-slate-400 hover:text-slate-200"
              title="Refresh history"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${historyLoading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {historyLoading && !history ? (
          <div className="h-80 flex items-center justify-center text-slate-400">
            <Activity className="w-5 h-5 animate-spin mr-2" /> Loading dominance history…
          </div>
        ) : historyError ? (
          <div className="bg-red-900/30 border border-red-700 rounded p-3 text-sm text-red-200">
            {historyError}
          </div>
        ) : history && historyLineData ? (
          <>
            {/* Range info */}
            <div className="text-xs text-slate-400 mb-2 flex flex-wrap gap-x-4 gap-y-1">
              <span>
                Range:{' '}
                <span className="text-slate-200">
                  {history.start_date} → {history.end_date}
                </span>
              </span>
              <span>
                Points: <span className="text-slate-200">{history.data_points}</span>
              </span>
              <span>
                Source:{' '}
                <span className="text-slate-200">
                  yfinance prices · CoinGecko supplies (cached 24h)
                </span>
              </span>
            </div>

            <div className="h-80">
              <Line data={historyLineData} options={historyLineOpts} />
            </div>

            {/* Per-series stats grid */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-4">
              <HistoryStatTile
                label="BTC dominance"
                accent="#f7931a"
                stat={history.stats.btc_dominance}
              />
              <HistoryStatTile
                label="ETH dominance"
                accent="#627eea"
                stat={history.stats.eth_dominance}
              />
              <HistoryStatTile
                label="Stablecoin share"
                accent="#26a17b"
                stat={history.stats.stablecoin_share}
              />
              <HistoryStatTile
                label="Alts share"
                accent="#94a3b8"
                stat={history.stats.alt_share}
              />
            </div>

            <div className="text-xs text-slate-500 italic mt-3">
              {history.coverage_note}
            </div>
          </>
        ) : null}
      </div>

      {/* Footer interpretation */}
      <div className="text-sm text-slate-400 italic">{data.interpretation}</div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function KPICard({
  label,
  value,
  accent,
  tooltip,
}: {
  label: string;
  value: string;
  accent: string;
  tooltip: string;
}) {
  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
      <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">
        {label}
        <MetricInfo metric={tooltip} idSuffix="btc-dominance" />
      </div>
      <div className="text-2xl font-bold" style={{ color: accent }}>
        {value}
      </div>
    </div>
  );
}

function StatPill({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-slate-800 rounded border border-slate-700 p-3">
      <div className="text-xs text-slate-400 mb-1">{label}</div>
      <div className="text-lg font-semibold">{value}</div>
    </div>
  );
}

function fmtPct(v: number | null | undefined): string {
  if (v == null) return '—';
  return `${v.toFixed(2)}%`;
}

function HistoryStatTile({
  label,
  accent,
  stat,
}: {
  label: string;
  accent: string;
  stat: BTCDominanceHistoryResponse['stats']['btc_dominance'];
}) {
  const cur = stat.current ?? 0;
  const mn  = stat.min ?? 0;
  const mx  = stat.max ?? 0;
  // Direction: current vs avg of min/max — positive = in upper half of range
  const midpoint = (mn + mx) / 2;
  const isHigh   = cur >= midpoint;

  return (
    <div className="bg-slate-900/60 rounded border border-slate-700 p-3">
      <div className="text-xs text-slate-400 mb-1">{label}</div>
      <div className="text-xl font-bold mb-2 flex items-center gap-1" style={{ color: accent }}>
        {fmtPct(stat.current)}
        {stat.current != null && (
          <span className={`text-xs ${isHigh ? 'text-emerald-400' : 'text-orange-400'}`}>
            {isHigh
              ? <ArrowUpRight className="inline w-3.5 h-3.5" />
              : <ArrowDownRight className="inline w-3.5 h-3.5" />}
          </span>
        )}
      </div>
      <div className="text-[11px] text-slate-400 grid grid-cols-2 gap-y-0.5">
        <span>Range</span>
        <span className="text-slate-300 text-right font-mono">
          {fmtPct(stat.min)} — {fmtPct(stat.max)}
        </span>
        <span>Avg</span>
        <span className="text-slate-300 text-right font-mono">{fmtPct(stat.avg)}</span>
        <span>Min</span>
        <span className="text-slate-300 text-right font-mono">{stat.min_date ?? '—'}</span>
        <span>Max</span>
        <span className="text-slate-300 text-right font-mono">{stat.max_date ?? '—'}</span>
      </div>
    </div>
  );
}
