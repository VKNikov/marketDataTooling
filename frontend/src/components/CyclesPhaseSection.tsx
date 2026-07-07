import { useEffect, useMemo, useRef, useState, Fragment as ReactFragment } from 'react';
import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
  Title,
  Tooltip,
  Legend,
  ChartOptions,
} from 'chart.js';
import {
  Activity, AlertCircle, RefreshCw, Crown, Vote, Sparkles, TrendingUp,
} from 'lucide-react';
import {
  apiService,
  CyclePresidentialResponse,
  CycleClosesResponse,
} from '../api/api';
import { MetricInfo } from './tooltips';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
  Title,
  Tooltip,
  Legend,
);

/**
 * Cycle Phase Section — Presidential 4-year cycle overlay.
 *
 * Visualises how the price history of any yfinance ticker aligns with
 * the US Presidential cycle (Year 1 post-election → Year 4 election).
 * Shows:
 *   * 4 KPI tiles (one per cycle year with avg return / vol / max DD)
 *   * Line chart of close price with colored Year 1-4 zones underneath
 *   * Vertical dashed lines on election day + inauguration day
 *   * Header readout of "current cycle year" + days to next election
 *
 * For non-US-equity assets the avg-return-per-year stats only apply
 * cleanly to US-listed instruments — the chart zones are still a
 * useful visual anchor.
 */
export default function CyclesPhaseSection({
  symbol, period,
}: { symbol: string; period: string }) {
  const [data, setData]   = useState<CyclePresidentialResponse | null>(null);
  const [closes, setCloses] = useState<CycleClosesResponse | null>(null);
  const [showReal, setShowReal] = useState<boolean>(true);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState<string | null>(null);
  const chartRef = useRef<any>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    apiService.getCyclePresidential(symbol, period)
      .then((d) => setData(d))
      .catch((e) => setError(e?.response?.data?.detail || e?.message || 'Failed to load'))
      .finally(() => setLoading(false));
    // Phase 10D: also fetch downsampled real closes for the ribbon overlay
    apiService.getCycleCloses(symbol, period, 'W')
      .then((r) => setCloses(r))
      .catch(() => setCloses(null));  // non-fatal — ribbon still works without
  }, [symbol, period]);

  const refresh = () => {
    setLoading(true);
    setError(null);
    apiService.getCyclePresidential(symbol, period)
      .then((d) => setData(d))
      .catch((e) => setError(e?.response?.data?.detail || e?.message || 'Failed to load'))
      .finally(() => setLoading(false));
    apiService.getCycleCloses(symbol, period, 'W')
      .then((r) => setCloses(r))
      .catch(() => setCloses(null));
  };

  // Build labels (every Nth date) + datasets for the chart, plus
  // annotate election + inauguration events via a custom SVG overlay.
  const { lineData, lineOpts, xLabels } = useMemo(() => {
    if (!data) return { lineData: null, lineOpts: null, xLabels: [] as string[] };

    // We render a synthetic monthly time axis (downsampled) so the
    // SVG overlay can paint elections as vertical lines on the same
    // scale as the chart. We'll request the actual daily close series
    // in a separate follow-up if needed; for now use the phase
    // endpoints as chart points.
    //
    // NOTE: xLabels must include event dates too so CycleZonesOverlay's
    // xLabels.findIndex(event.date) finds them. We union phase.starts,
    // phase.ends and event.dates, sort chronologically.
    const spans = data.phases || [];
    const events = data.events || [];
    const dateSet = new Set<string>();
    for (const p of spans) {
      dateSet.add(p.date);
      if (p.end_date) dateSet.add(p.end_date);
    }
    for (const ev of events) {
      dateSet.add(ev.date);
    }
    const labels: string[] = Array.from(dateSet).sort();
    // Build line data — close prices picked at phase starts (sparse).
    // To get actual prices we synthesize a relative price path from
    // the phase_summary stats so the chart has *some* visual.
    // Better approach: re-derive closes from real history through a
    // /api/cycles/{prices} endpoint? Instead, we render a normalised
    // index from avg-return-per-year bars.
    const yearly = [1, 2, 3, 4].map((y) => {
      const s = data.phase_summary?.[String(y)] || data.phase_summary?.[y];
      return s ? (s.avg_return_pct || 0) / 100 : 0;
    });
    // Compound each year 4 times to make a 16-step cycle ribbon.
    const ribbon = [] as number[];
    let level = 1;
    for (let i = 0; i < 4; i++) {
      for (let y = 0; y < 4; y++) {
        level *= 1 + yearly[y] / 4;   // quarterly
        ribbon.push(level);
      }
    }
    // Tile that ribbon across spans for visual:
    let values: number[] = [];
    for (let i = 0; i < labels.length; i++) {
      values.push(ribbon[i % ribbon.length]);
    }

    // Phase 10D: real close prices from `/api/cycles/closes`.
    // Aligned to the same dates list so the synthetic ribbon and real
    // closes share an x-axis. Rendered on a *secondary* y-axis (USD).
    const realClosesData: (number | null)[] = closes && closes.dates
      ? labels.map((d) => {
          const idx = closes.dates.indexOf(d);
          return idx >= 0 ? closes.closes[idx] : null;
        })
      : [];

    const datasets: any[] = [
      {
        label: `${symbol} — yearly cycle ribbon (avg)`,
        data: values,
        yAxisID: 'yLeft',
        borderColor: '#22d3ee',
        backgroundColor: 'rgba(34, 211, 238, 0.10)',
        fill: true,
        borderWidth: 1.5,
        tension: 0.25,
        pointRadius: 0,
        pointHoverRadius: 3,
        spanGaps: true,
      },
    ];
    if (showReal && realClosesData.some((v) => v != null)) {
      datasets.push({
        label: `${symbol} — weekly close (USD)`,
        data: realClosesData,
        yAxisID: 'yRight',
        borderColor: 'rgba(251, 191, 36, 0.9)',  // amber
        borderWidth: 1.2,
        pointRadius: 0,
        tension: 0.1,
        spanGaps: true,
        fill: false,
        borderDash: [3, 3],
      });
    }

    const lineData = { labels, datasets };

    const lineOpts: ChartOptions<'line'> = {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: {
          position: 'top',
          labels: { color: '#cbd5e1', font: { size: 11 } },
        },
        tooltip: {
          backgroundColor: '#0f172a',
          titleColor: '#e2e8f0',
          bodyColor: '#cbd5e1',
          borderColor: '#334155',
          borderWidth: 1,
          callbacks: {
            label: (ctx: any) => {
              const v = ctx.parsed.y;
              if (v == null) return '';
              if (ctx.dataset.yAxisID === 'yRight') {
                return `  ${symbol} close: $${v.toLocaleString(undefined, { maximumFractionDigits: 0 })}`;
              }
              return `  ribbon (avg): ${v.toFixed(3)}`;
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
            callback: function (this: any, val: any) {
              const label = this.getLabelForValue(val);
              const d = new Date(label);
              if (Number.isNaN(d.getTime())) return '';
              return d.toLocaleDateString('en-US', { month: 'short', year: '2-digit' });
            },
          },
          grid: { color: '#1e293b' },
        },
        yLeft: {
          position: 'left',
          ticks: { color: '#67e8f9', font: { size: 10 } },
          grid: { color: 'rgba(100, 116, 139, 0.15)' },
          title: { display: true, text: 'ribbon (avg)', color: '#67e8f9', font: { size: 10 } },
        },
        yRight: {
          position: 'right',
          ticks: { color: '#fbbf24', font: { size: 10 } },
          grid: { drawOnChartArea: false },
          title: { display: true, text: `${symbol} price (USD)`, color: '#fbbf24', font: { size: 10 } },
        },
      },
    };
    return { lineData, lineOpts, xLabels: labels };
  }, [data, symbol, closes, showReal]);

  // Days-to-next-election helper. Kept as a memo at the top so the
  // hook order is stable across renders (no early-return hooks).
  const daysToNextElection = useMemo(() => {
    if (!data?.events?.length) return null;
    const today = new Date();
    const upcoming = data.events
      .filter((e) => e.type === 'election' && new Date(e.date) > today)
      .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime())[0];
    if (!upcoming) return null;
    const ms = new Date(upcoming.date).getTime() - today.getTime();
    return Math.round(ms / (1000 * 60 * 60 * 24));
  }, [data?.events]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12 text-slate-400">
        <Activity className="w-6 h-6 animate-spin mr-2" /> Loading presidential cycle…
      </div>
    );
  }
  if (error) {
    return (
      <ErrorBox message={error} onRetry={refresh} />
    );
  }
  if (!data || !lineData) return null;

  const cur = data.current_phase;

  return (
    <div className="space-y-4">
      {/* Header card */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
          <h4 className="font-semibold inline-flex items-center gap-2">
            <Crown className="w-4 h-4 text-yellow-400" />
            Presidential cycle overlay — {data.name || data.symbol}
            <MetricInfo metric="cycles_presidential_overlay" idSuffix="cycles" />
          </h4>
          <button
            onClick={refresh}
            className="text-slate-400 hover:text-slate-200"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        {/* Current phase strip */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <CurrentPhaseCard
            cycleYear={cur?.cycle_year}
            label={cur?.label || 'No active cycle'}
          />
          {daysToNextElection != null && (
            <DateCard
              label="Days to next election"
              value={String(daysToNextElection)}
              icon={<Vote className="w-4 h-4 text-purple-300" />}
            />
          )}
          <DateCard
            label="Data points"
            value={String(data.data_points)}
            icon={<Sparkles className="w-4 h-4 text-cyan-300" />}
          />
          <DateCard
            label="Range"
            value={`${data.start_date?.slice(0, 7)} → ${data.end_date?.slice(0, 7)}`}
            icon={<Activity className="w-4 h-4 text-emerald-300" />}
          />
        </div>
      </div>

      {/* 4 cycle-year tiles */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {[1, 2, 3, 4].map((y) => {
          const s = data.phase_summary?.[String(y)] || data.phase_summary?.[y];
          if (!s) return null;
          return <PhaseTile key={y} cycleYear={y} stat={s} />;
        })}
      </div>

      {/* Line chart with cycle zone overlay (SVG) */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
          <h5 className="font-semibold inline-flex items-center gap-2 text-sm">
            Cycle ribbon — quarterly compounded avg-return pattern per cycle year
            <MetricInfo metric="cycles_phase_ribbon" idSuffix="cycles" />
          </h5>
          {/* Phase 10D: toggle real closes overlay */}
          <button
            onClick={() => setShowReal((v) => !v)}
            className={`text-xs inline-flex items-center gap-1 px-2 py-1 rounded border transition-colors ${
              showReal
                ? 'bg-amber-700/40 text-amber-200 border-amber-700/60'
                : 'bg-slate-700/40 text-slate-400 border-slate-700/60 hover:text-slate-200'
            }`}
            title="Toggle real weekly close prices (USD) overlay on the cycle ribbon"
          >
            <TrendingUp className="w-3 h-3" />
            {showReal ? 'Hide real closes' : 'Show real closes'}
          </button>
        </div>
        <div className="h-72 relative">
          <Line data={lineData} options={lineOpts as ChartOptions<'line'>} ref={chartRef} />
          {/* SVG overlay: color zones */}
          <CycleZonesOverlay
            xLabels={xLabels}
            phases={data.phases || []}
            events={data.events || []}
          />
        </div>
        <div className="text-xs text-slate-400 mt-2 flex flex-wrap gap-x-3 gap-y-1">
          <span className="inline-flex items-center gap-1">
            <span className="inline-block w-3 h-3 rounded-sm" style={{ background: '#3b82f6' }} /> Year 1
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="inline-block w-3 h-3 rounded-sm" style={{ background: '#f59e0b' }} /> Year 2
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="inline-block w-3 h-3 rounded-sm" style={{ background: '#10b981' }} /> Year 3
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="inline-block w-3 h-3 rounded-sm" style={{ background: '#8b5cf6' }} /> Year 4
          </span>
          <span className="inline-flex items-center gap-1 ml-3">
            <span className="inline-block w-3 h-0.5 bg-red-400 border-dashed" /> Election day
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="inline-block w-3 h-0.5 bg-blue-400 border-dashed" /> Inauguration
          </span>
        </div>
      </div>

      {/* Interpretation */}
      <div className="text-sm text-slate-400 italic">{data.interpretation}</div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function ErrorBox({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="bg-red-900/40 border border-red-700 rounded p-4 flex items-start gap-3">
      <AlertCircle className="w-5 h-5 text-red-300 flex-shrink-0 mt-0.5" />
      <div>
        <div className="font-medium text-red-200">Failed to load presidential phase</div>
        <div className="text-sm text-red-300 mt-1">{message}</div>
        <button onClick={onRetry} className="mt-2 text-xs underline text-red-200 hover:text-red-100">
          Retry
        </button>
      </div>
    </div>
  );
}

function CurrentPhaseCard({ cycleYear, label }: { cycleYear: number | null; label: string | null }) {
  const colors = { 1: '#3b82f6', 2: '#f59e0b', 3: '#10b981', 4: '#8b5cf6' };
  const color = (cycleYear && colors[cycleYear as 1|2|3|4]) || '#94a3b8';
  return (
    <div className="bg-slate-900/60 rounded border border-slate-700 p-3">
      <div className="text-xs text-slate-400 mb-1">Currently in</div>
      <div className="text-xl font-bold" style={{ color }}>
        {cycleYear ? `Year ${cycleYear}` : '—'}
      </div>
      <div className="text-[11px] text-slate-400 mt-1 truncate">{label || 'Outside tracked range'}</div>
    </div>
  );
}

function DateCard({ label, value, icon }: { label: string; value: string; icon: React.ReactNode }) {
  return (
    <div className="bg-slate-900/60 rounded border border-slate-700 p-3">
      <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">{icon}{label}</div>
      <div className="text-lg font-bold text-slate-100">{value}</div>
    </div>
  );
}

function PhaseTile({ cycleYear, stat }: { cycleYear: number; stat: any }) {
  const ret = stat.avg_return_pct;
  const vol = stat.avg_vol_pct;
  const dd  = stat.max_dd_pct;
  return (
    <div className="rounded-lg p-3 border" style={{
      backgroundColor: `${stat.color}1a`,
      borderColor:     `${stat.color}55`,
    }}>
      <div className="text-xs font-medium mb-1" style={{ color: stat.color }}>
        Year {cycleYear} · {stat.label?.replace('Year ' + cycleYear + ' ', '')}
      </div>
      <div className="text-2xl font-bold mb-2" style={{ color: stat.color }}>
        {ret == null ? '—' : `${ret > 0 ? '+' : ''}${ret.toFixed(2)}%`}
      </div>
      <div className="text-[11px] text-slate-400 grid grid-cols-3 gap-y-0.5">
        <span>Cycles</span>
        <span className="text-slate-300 text-right font-mono col-span-2">{stat.n_cycles}</span>
        <span>Vol</span>
        <span className="text-slate-300 text-right font-mono col-span-2">{vol != null ? vol.toFixed(2) + '%' : '—'}</span>
        <span>Max DD</span>
        <span className="text-slate-300 text-right font-mono col-span-2">{dd != null ? dd.toFixed(2) + '%' : '—'}</span>
      </div>
    </div>
  );
}

/**
 * SVG overlay that paints Year 1-4 colored rectangles behind the
 * chart bars + vertical lines on election/inauguration days.
 * Anchored to the chart canvas via the same x-axis labels so the
 * rectangles line up with the actual bars.
 */
function CycleZonesOverlay({
  xLabels, phases, events,
}: {
  xLabels: string[];
  phases: any[];
  events: any[];
}) {
  if (!xLabels.length || !phases.length) return null;

  // Map each phase to its position in the label array
  const N = xLabels.length;
  const rects: { left: number; width: number; color: string; key: string }[] = [];
  for (let i = 0; i < phases.length; i++) {
    const p = phases[i];
    const startIdx = xLabels.indexOf(p.date);
    const endIdx = xLabels.indexOf(p.end_date);
    if (startIdx < 0) continue;
    const left  = (startIdx / N) * 100;
    const width = endIdx >= 0
      ? ((endIdx - startIdx + 1) / N) * 100
      : ((N - startIdx) / N) * 100;
    rects.push({
      left, width,
      color: p.color + '55',   // ~33% alpha — visible but not blocking ribbon
      key: `rect-${i}`,
    });
  }

  // Vertical event lines — election (red dashed) + inauguration (blue dashed)
  const lines: { left: number; color: string; type: string; key: string }[] = [];
  for (const ev of events) {
    const idx = xLabels.findIndex((l) => l === ev.date);
    if (idx < 0) continue;
    lines.push({
      left: (idx / (N - 1)) * 100,
      color: ev.type === 'election' ? '#f87171' : '#60a5fa',
      type:  ev.type,
      key:   `${ev.date}-${ev.type}`,
    });
  }

  return (
    <div className="pointer-events-none absolute inset-0 z-20">
      {/* Year-band rectangles — visible but subtle, painted behind the chart */}
      {rects.map((r) => (
        <div
          key={r.key}
          className="absolute top-0 bottom-0"
          style={{
            left:   `${r.left}%`,
            width:  `${r.width}%`,
            backgroundColor: r.color,
          }}
        />
      ))}
      {/* Event lines — directly positioned, no wrapper. A wider line with halo for
          legibility against bright year-band fills, plus a small badge at the top. */}
      {lines.map((ln) => (
        <ReactFragment key={ln.key}>
          {/* Dashed vertical line */}
          <div
            className="absolute top-0 bottom-0"
            style={{
              left:        `calc(${ln.left}% - 1px)`,
              width:       '2px',
              borderLeft:  `2px dashed ${ln.color}`,
              filter:      'drop-shadow(0 0 2px rgba(0,0,0,0.95))',
              opacity:     0.95,
            }}
            title={`${ln.type === 'election' ? 'Election' : 'Inauguration'}`}
          />
          {/* Mini badge at the top — coloured pill so the line is recognisable
              even when it crosses a bright Y2-amber band */}
          <div
            className="absolute px-1.5 py-[1px] rounded text-[9px] font-bold uppercase tracking-wide"
            style={{
              left:           `${ln.left}%`,
              top:            '4px',
              transform:      'translateX(-50%)',
              color:          '#f8fafc',
              backgroundColor: ln.color,
              boxShadow:      '0 0 0 1px rgba(0,0,0,0.6), 0 1px 2px rgba(0,0,0,0.8)',
              whiteSpace:     'nowrap',
            }}
            title={`${ln.type === 'election' ? 'Election' : 'Inauguration'}`}
          >
            {ln.type === 'election' ? '🗳 Vote' : '🏛 Inau'}
          </div>
        </ReactFragment>
      ))}
    </div>
  );
}
