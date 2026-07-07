import { useState, useEffect } from 'react';
import { apiService, BTCBacktestResponse } from '../api/api';
import { Activity, AlertCircle, RefreshCw, CheckCircle, XCircle, AlertTriangle } from 'lucide-react';
import { MetricInfo } from './tooltips';

/**
 * Cycle Backtest section — replays our cycle indicators on past bull/bear
 * cycles (2017 and 2021 are available; 2013 is out of data range). Each
 * cycle shows what Mayer / 200W MA / Pi Cycle would have signalled
 * 90/30/0 days before the ATH peak and 90/30/0 days around the trough.
 */

const VERDICT_BADGE: Record<string, { color: string; ring: string; label: string }> = {
  'STRONG TOP SIGNAL':     { color: 'bg-red-900/50 text-red-200',      ring: 'ring-red-500',    label: 'STRONG TOP' },
  'MODERATE TOP SIGNAL':   { color: 'bg-orange-900/50 text-orange-200', ring: 'ring-orange-400', label: 'MODERATE TOP' },
  'WEAK / MISSED TOP':     { color: 'bg-slate-700/50 text-slate-300',   ring: 'ring-slate-500',  label: 'WEAK / MISSED' },
  'STRONG BOTTOM SIGNAL':  { color: 'bg-emerald-900/50 text-emerald-200', ring: 'ring-emerald-500', label: 'STRONG BOTTOM' },
  'MODERATE BOTTOM SIGNAL':{ color: 'bg-blue-900/40 text-blue-200',   ring: 'ring-blue-400',   label: 'MODERATE BOTTOM' },
  'WEAK / MISSED BOTTOM':  { color: 'bg-slate-700/50 text-slate-300',   ring: 'ring-slate-500',  label: 'WEAK / MISSED' },
};

export default function CycleBacktestSection() {
  const [data, setData] = useState<BTCBacktestResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const d = await apiService.getBTCBacktest('max');
      setData(d);
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to load backtest');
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
        <Activity className="w-6 h-6 animate-spin mr-2" /> Running cycle backtest…
      </div>
    );
  }
  if (error) {
    return (
      <div className="bg-red-900/40 border border-red-700 rounded p-4 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-red-300 flex-shrink-0 mt-0.5" />
        <div>
          <div className="font-medium text-red-200">Failed to load backtest</div>
          <div className="text-sm text-red-300 mt-1">{error}</div>
          <button onClick={load} className="mt-2 text-xs underline text-red-200 hover:text-red-100">
            Retry
          </button>
        </div>
      </div>
    );
  }
  if (!data) return null;

  const { summary, cycles } = data;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h3 className="font-semibold inline-flex items-center gap-2">
          Historical Cycle Backtest
          <MetricInfo metric="btc_backtest_overview" idSuffix="btc-backtest" />
        </h3>
        <button onClick={load} className="text-slate-400 hover:text-slate-200" title="Refresh">
          <RefreshCw className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Summary stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <SummaryCard
          label="Cycles tested"
          value={summary.cycles_backtested.toString()}
          hint={`${summary.top_hit_rate} hits at tops, ${summary.bottom_hit_rate} at bottoms`}
        />
        <SummaryCard
          label="Top signals fired"
          value={summary.top_hit_rate}
          accent={
            summary.top_signals_fired_mod_or_strong === summary.cycles_backtested
              ? 'text-emerald-300'
              : 'text-amber-300'
          }
          hint="≥2 of 4 'overheated' indicators"
        />
        <SummaryCard
          label="Bottom signals fired"
          value={summary.bottom_hit_rate}
          accent={
            summary.bottom_signals_fired_mod_or_strong === summary.cycles_backtested
              ? 'text-emerald-300'
              : 'text-amber-300'
          }
          hint="≥2 of 4 'discounted' indicators"
        />
        <SummaryCard
          label="Data window"
          value={`${data.data_window.start} → ${data.data_window.end}`}
          hint={`${data.data_window.data_points.toLocaleString()} daily bars`}
        />
      </div>

      {/* Cycles list */}
      <div className="space-y-4">
        {cycles.map((cycle) => (
          <CycleCard key={cycle.cycle.id} cycle={cycle} />
        ))}
      </div>

      {/* Footer interpretation */}
      <div className="bg-slate-800/40 border border-slate-700 rounded p-4 text-sm text-slate-400 italic">
        Backtest verdict: <strong className="text-slate-200">bottom signals are reliable</strong>{' '}
        (Mayer cheap + 200W MA below + phase accumulation all aligned at cycle lows);{' '}
        <strong className="text-slate-200">top signals are noisier</strong> — the cycle
        ended <em>without</em> our framework flagging it as overheated in 2021. Don't rely
        on the framework alone to time tops; use risk-management (position sizing,
        stops) instead.
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function SummaryCard({
  label, value, hint, accent,
}: { label: string; value: string; hint: string; accent?: string }) {
  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
      <div className="text-xs text-slate-400 mb-1">{label}</div>
      <div className={`text-2xl font-bold ${accent ?? 'text-slate-200'}`}>{value}</div>
      <div className="text-xs text-slate-500 mt-1">{hint}</div>
    </div>
  );
}

function CycleCard({ cycle }: { cycle: any }) {
  if (cycle.skipped) {
    return (
      <div className="bg-slate-800/30 border border-slate-700/50 rounded-lg p-4 text-slate-500 italic text-sm">
        {cycle.cycle.label}: {cycle.reason}
      </div>
    );
  }
  if (cycle.error) {
    return (
      <div className="bg-red-900/20 border border-red-800 rounded p-4 text-sm text-red-300">
        {cycle.cycle.label}: error — {cycle.error}
      </div>
    );
  }

  const peakBadge = VERDICT_BADGE[cycle.peak_verdict.verdict] ?? VERDICT_BADGE['WEAK / MISSED TOP'];
  const troughBadge = VERDICT_BADGE[cycle.trough_verdict.verdict] ?? VERDICT_BADGE['WEAK / MISSED BOTTOM'];

  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg overflow-hidden">
      {/* Header */}
      <div className="px-5 py-3 border-b border-slate-700 flex items-center justify-between bg-slate-900/40">
        <div>
          <h4 className="font-semibold text-slate-100">{cycle.cycle.label}</h4>
          <div className="text-xs text-slate-400 mt-0.5">
            Window: {cycle.cycle.start} → {cycle.cycle.end}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <VerdictBadge badge={peakBadge} icon={<AlertTriangle className="w-3 h-3" />} />
          <VerdictBadge badge={troughBadge} icon={<CheckCircle className="w-3 h-3" />} />
        </div>
      </div>

      {/* Peak / Trough line */}
      <div className="grid grid-cols-2 divide-x divide-slate-700">
        <CycleExtremum
          label="ATH Peak"
          date={cycle.peak.date}
          value={cycle.peak.value}
          verdict={cycle.peak_verdict}
        />
        <CycleExtremum
          label="Cycle bottom"
          date={cycle.trough.date}
          value={cycle.trough.value}
          verdict={cycle.trough_verdict}
        />
      </div>

      {/* Snapshots table */}
      <div className="p-5 space-y-4">
        <SnapshotTable
          title="Around the ATH peak"
          snapshots={cycle.snapshots.peak_snapshots}
          direction="peak"
        />
        <SnapshotTable
          title="Around the cycle bottom"
          snapshots={cycle.snapshots.trough_snapshots}
          direction="trough"
        />
      </div>
    </div>
  );
}

function VerdictBadge({ badge, icon }: { badge: { color: string; ring: string; label: string }; icon: React.ReactNode }) {
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ring-1 inline-flex items-center gap-1 ${badge.color} ${badge.ring}`}>
      {icon}
      {badge.label}
    </span>
  );
}

function CycleExtremum({ label, date, value, verdict }: {
  label: string; date: string; value: number; verdict: any;
}) {
  return (
    <div className="px-5 py-4">
      <div className="text-xs text-slate-400">{label}</div>
      <div className="text-xl font-bold text-slate-100 mt-0.5">
        ${value.toLocaleString(undefined, { maximumFractionDigits: 0 })}
      </div>
      <div className="text-xs text-slate-500 mt-0.5">{date}</div>
      <div className="mt-3 grid grid-cols-2 gap-1 text-xs">
        <Snapshot label="Mayer"   value={verdict.indicator_summary.mayer_multiple} />
        <Snapshot label="Pi"      value={verdict.indicator_summary.pi_proximity_pct} />
        <Snapshot label="200W MA" value={verdict.indicator_summary['200w_ma_distance']} />
        <Snapshot label="Phase"   value={verdict.indicator_summary.phase} />
      </div>
      <div className="mt-3">
        <div className="text-xs text-slate-400 mb-1">Signals fired:</div>
        <div className="flex flex-wrap gap-1">
          {Object.entries(verdict.signals_fired).map(([k, v]) => (
            <span key={k} className={`inline-flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded ${
              v ? 'bg-emerald-900/40 text-emerald-300' : 'bg-slate-700/40 text-slate-500'
            }`}>
              {v ? <CheckCircle className="w-2.5 h-2.5" /> : <XCircle className="w-2.5 h-2.5" />}
              {k.replace(/_/g, ' ')}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

function Snapshot({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-slate-500">{label}</div>
      <div className="text-slate-200 font-medium">{value}</div>
    </div>
  );
}

function SnapshotTable({ title, snapshots, direction }: {
  title: string; snapshots: any[]; direction: 'peak' | 'trough';
}) {
  return (
    <div>
      <h5 className="text-sm font-semibold text-slate-300 mb-2">{title}</h5>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-slate-400 border-b border-slate-700">
              <th className="text-left py-2 pr-3">Offset</th>
              <th className="text-left py-2 pr-3">Date</th>
              <th className="text-right py-2 pr-3">Price</th>
              <th className="text-right py-2 pr-3">Mayer</th>
              <th className="text-right py-2 pr-3">Pi Cycle</th>
              <th className="text-right py-2 pr-3">200W MA</th>
              <th className="text-left py-2">Phase</th>
            </tr>
          </thead>
          <tbody>
            {snapshots.map((s, i) => {
              const isCenter = s.label === 'AT_PEAK' || s.label === 'AT_TROUGH';
              return (
                <tr
                  key={i}
                  className={`border-b border-slate-700/50 ${isCenter ? 'bg-amber-900/20' : ''}`}
                >
                  <td className="py-1.5 pr-3 font-mono text-slate-400">
                    {s.label.replace('_', ' ')}
                  </td>
                  <td className="py-1.5 pr-3 text-slate-300">{s.date}</td>
                  <td className="py-1.5 pr-3 text-right text-slate-100 font-medium">
                    ${s.price_usd.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                  </td>
                  <td className="py-1.5 pr-3 text-right">
                    <MayerBadge value={s.mayer.value} direction={direction} />
                  </td>
                  <td className="py-1.5 pr-3 text-right">
                    <PiBadge value={s.pi_cycle.top_proximity_pct} direction={direction} />
                  </td>
                  <td className="py-1.5 pr-3 text-right text-slate-300">
                    {s.ma_200w.distance_pct != null
                      ? `${s.ma_200w.distance_pct >= 0 ? '+' : ''}${s.ma_200w.distance_pct.toFixed(0)}%`
                      : <span className="text-slate-500">n/a</span>}
                  </td>
                  <td className="py-1.5 text-slate-400 text-[10px]">
                    {s.phase.replace(/_/g, ' ')}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function MayerBadge({ value, direction }: { value: number | null; direction: 'peak' | 'trough' }) {
  if (value == null) return <span className="text-slate-500">—</span>;
  // Color by direction: for 'peak' we want HIGHER = red, for 'trough' LOWER = green
  const color =
    direction === 'peak'
      ? value > 2 ? 'text-red-300' : value > 1.5 ? 'text-orange-300' : value < 0.8 ? 'text-emerald-300' : 'text-slate-300'
      : value < 0.8 ? 'text-emerald-300' : value < 1 ? 'text-blue-300' : 'text-slate-300';
  return <span className={color}>{value.toFixed(2)}×</span>;
}

function PiBadge({ value, direction }: { value: number | null; direction: 'peak' | 'trough' }) {
  if (value == null) return <span className="text-slate-500">—</span>;
  const color =
    direction === 'peak'
      ? value < 5 ? 'text-red-300' : value < 20 ? 'text-orange-300' : 'text-slate-300'
      : value > 50 ? 'text-emerald-300' : 'text-slate-300';
  return <span className={color}>{value.toFixed(0)}%</span>;
}