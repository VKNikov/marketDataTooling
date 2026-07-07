import { useState, useEffect } from 'react';
import { apiService, BTCCycleResponse } from '../api/api';
import { Activity, AlertCircle, RefreshCw, Layers, Calendar, Gauge } from 'lucide-react';
import { MetricInfo } from './tooltips';

const PHASE_BADGE: Record<string, { label: string; color: string; ring: string }> = {
  early_bull:          { label: 'Early Bull',           color: 'bg-emerald-900/40 text-emerald-300', ring: 'ring-emerald-500' },
  mid_bull:            { label: 'Mid Bull',             color: 'bg-emerald-700/40 text-emerald-200', ring: 'ring-emerald-400' },
  late_bull_euphoria:  { label: 'Late Bull / Euphoria', color: 'bg-yellow-900/40 text-yellow-300', ring: 'ring-yellow-500' },
  distribution_top:    { label: 'Distribution Top',     color: 'bg-orange-900/40 text-orange-300', ring: 'ring-orange-500' },
  bear_market:         { label: 'Bear Market',          color: 'bg-orange-900/40 text-orange-300', ring: 'ring-orange-500' },
  accumulation:        { label: 'Accumulation (Bear Floor)', color: 'bg-blue-900/40 text-blue-300', ring: 'ring-blue-500' },
  approaching_next:    { label: 'Approaching Halving',  color: 'bg-red-900/50 text-red-200', ring: 'ring-red-500' },
};

const VERDICT_BADGE: Record<string, { label: string; color: string }> = {
  deep_value:    { label: 'Deep Value',    color: 'bg-emerald-900/50 text-emerald-200' },
  bear_bottom:   { label: 'Bear Bottom',   color: 'bg-blue-900/40 text-blue-300' },
  fair_value:    { label: 'Fair Value',    color: 'bg-slate-700/50 text-slate-200' },
  bull_territory:{ label: 'Bull Territory',color: 'bg-emerald-800/40 text-emerald-200' },
  euphoria:      { label: 'Euphoria',      color: 'bg-yellow-900/40 text-yellow-300' },
  cycle_top:     { label: 'Cycle Top',     color: 'bg-red-900/50 text-red-200' },
};

export default function CyclePositionSection() {
  const [data, setData] = useState<BTCCycleResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const d = await apiService.getBTCCycle('5y');
      setData(d);
    } catch (e: any) {
      setError(e?.response?.data?.detail || 'Failed to load cycle data');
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
        <Activity className="w-6 h-6 animate-spin mr-2" /> Loading cycle data…
      </div>
    );
  }
  if (error) {
    return (
      <div className="bg-red-900/40 border border-red-700 rounded p-4 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-red-300 flex-shrink-0 mt-0.5" />
        <div>
          <div className="font-medium text-red-200">Failed to load cycle data</div>
          <div className="text-sm text-red-300 mt-1">{error}</div>
          <button onClick={load} className="mt-2 text-xs underline text-red-200 hover:text-red-100">
            Retry
          </button>
        </div>
      </div>
    );
  }
  if (!data) return null;

  const pos = data.cycle_position;
  const summary = data.risk_summary;
  const phaseBadge = PHASE_BADGE[pos.phase];
  const verdictBadge = VERDICT_BADGE[summary.verdict] ?? {
    label: summary.verdict,
    color: 'bg-slate-700 text-slate-200',
  };

  // Cycle progress bar: 0% = last halving, 100% = next halving (block-based or
  // calendar estimate). Total cycle length is ~1460 days (4y).
  const cycleLength = pos.days_since_halving + pos.days_to_next_halving_estimate;
  const pctComplete = cycleLength > 0
    ? Math.min(100, Math.max(0, (pos.days_since_halving / cycleLength) * 100))
    : 0;

  return (
    <div className="space-y-6">
      {/* Risk summary headline */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="md:col-span-2 bg-slate-800 border border-slate-700 rounded-lg p-5">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs uppercase tracking-wide text-slate-400 inline-flex items-center gap-1">
              Cycle Risk Verdict <MetricInfo metric="btc_risk_summary" idSuffix="btc-position" />
            </span>
            <button
              onClick={load}
              className="text-slate-400 hover:text-slate-200"
              title="Refresh"
            >
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="flex items-center gap-3 mb-3">
            <span className={`px-3 py-1 rounded-full text-sm font-semibold ${verdictBadge.color}`}>
              {verdictBadge.label}
            </span>
            <span className="text-2xl font-bold text-slate-100">
              {summary.score != null ? `${summary.score} / 100` : '—'}
            </span>
          </div>
          <p className="text-slate-300">{summary.headline}</p>
        </div>

        <div className="bg-slate-800 border border-slate-700 rounded-lg p-5">
          <div className="text-xs uppercase tracking-wide text-slate-400 mb-2 inline-flex items-center gap-1">
            Current Phase <MetricInfo metric="btc_cycle_phase" idSuffix="btc-position" />
          </div>
          <div className={`inline-block px-3 py-1 rounded-full text-sm font-semibold ring-2 ${phaseBadge.color} ${phaseBadge.ring}`}>
            {phaseBadge.label}
          </div>
          <p className="text-sm text-slate-400 mt-3">{pos.phase_description}</p>
        </div>
      </div>

      {/* Cycle progress bar */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-5">
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-semibold inline-flex items-center gap-2">
            <Gauge className="w-4 h-4 text-blue-400" />
            Cycle progress
            <MetricInfo metric="btc_cycle_progress" idSuffix="btc-position" />
          </h3>
          <span className="text-xs text-slate-400">
            {pctComplete.toFixed(1)}% complete
          </span>
        </div>

        {/* Progress bar */}
        <div className="relative h-3 bg-slate-700 rounded-full overflow-hidden mb-4">
          <div
            className="absolute top-0 left-0 h-full bg-gradient-to-r from-emerald-500 via-yellow-500 to-red-500 transition-all"
            style={{ width: `${pctComplete}%` }}
          />
        </div>

        <div className="flex justify-between text-xs text-slate-400">
          <div>
            <div className="text-slate-500">Last halving</div>
            <div className="text-slate-200 font-medium">{pos.last_halving_date}</div>
            <div>block {pos.last_halving_block.toLocaleString()}</div>
          </div>
          <div className="text-right">
            <div className="text-slate-500">Estimated next halving</div>
            <div className="text-slate-200 font-medium">~ block {pos.next_halving_block.toLocaleString()}</div>
            <div>~ {pos.days_to_next_halving_estimate} days away</div>
          </div>
        </div>
      </div>

      {/* Stat strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div className="bg-slate-800 rounded border border-slate-700 p-3">
          <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">
            <Calendar className="w-3 h-3" />
            Days since halving
          </div>
          <div className="text-lg font-semibold">{pos.days_since_halving.toLocaleString()}</div>
          <div className="text-xs text-slate-500 mt-0.5">since {pos.last_halving_date}</div>
        </div>
        <div className="bg-slate-800 rounded border border-slate-700 p-3">
          <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">
            <Calendar className="w-3 h-3" />
            Days to next
          </div>
          <div className="text-lg font-semibold">
            {pos.days_to_next_halving_estimate.toLocaleString()}
          </div>
          <div className="text-xs text-slate-500 mt-0.5">
            via {pos.eta_source === 'block_based' ? 'live block height' : 'calendar estimate'}
          </div>
        </div>
        <div className="bg-slate-800 rounded border border-slate-700 p-3">
          <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">
            <Layers className="w-3 h-3" />
            Current block
          </div>
          <div className="text-lg font-semibold">
            {pos.current_block != null ? pos.current_block.toLocaleString() : '—'}
          </div>
          <div className="text-xs text-slate-500 mt-0.5">from mempool.space</div>
        </div>
        <div className="bg-slate-800 rounded border border-slate-700 p-3">
          <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">
            <Gauge className="w-3 h-3" />
            Cycle length
          </div>
          <div className="text-lg font-semibold">{cycleLength.toLocaleString()} days</div>
          <div className="text-xs text-slate-500 mt-0.5">typical Bitcoin cycle ≈ 4 years</div>
        </div>
      </div>

      {/* Phase detection diagnostics — show what multi-signal saw */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-5">
        <h3 className="font-semibold mb-3 inline-flex items-center gap-2">
          Phase detection <span className="text-xs text-slate-500 font-normal">(multi-signal)</span>
          <MetricInfo metric="btc_cycle_phase_detection" idSuffix="btc-position" />
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
          <DiagStat
            label="Days since halving"
            value={pos.days_since_halving != null ? `${pos.days_since_halving}` : '—'}
          />
          <DiagStat
            label="Drawdown from local high"
            value={
              pos.drawdown_from_local_high_pct != null
                ? `${pos.drawdown_from_local_high_pct.toFixed(1)}%`
                : '—'
            }
            accent={
              pos.drawdown_from_local_high_pct == null
                ? 'text-slate-400'
                : pos.drawdown_from_local_high_pct > -10
                ? 'text-yellow-300'
                : pos.drawdown_from_local_high_pct > -30
                ? 'text-orange-300'
                : 'text-blue-300'
            }
          />
          <DiagStat
            label="30d vol (annualised)"
            value={
              pos.vol_30d_annualised_pct != null
                ? `${pos.vol_30d_annualised_pct.toFixed(0)}%`
                : '—'
            }
            accent={
              pos.vol_30d_annualised_pct == null
                ? 'text-slate-400'
                : pos.vol_30d_annualised_pct > 70
                ? 'text-red-300'
                : pos.vol_30d_annualised_pct > 45
                ? 'text-orange-300'
                : 'text-emerald-300'
            }
          />
          <DiagStat
            label="Detection method"
            value={pos.phase_detection ?? '—'}
            small
          />
        </div>
        <p className="text-xs text-slate-500 mt-3 italic">
          Phase is decided by <em>price action first, calendar second</em>: a deep
          drawdown + compressed volatility correctly reads as 'accumulation', not as
          'late bull euphoria' — matching actual 4-year Bitcoin cycle behavior.
        </p>
      </div>

      {/* Component breakdown */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-5">
        <h3 className="font-semibold mb-3 inline-flex items-center gap-2">
          Risk score breakdown
          <MetricInfo metric="btc_risk_components" idSuffix="btc-position" />
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
          <ComponentRow
            label="Mayer Multiple"
            score={summary.components.mayer_score}
            max={100}
          />
          <ComponentRow
            label="200-Week MA"
            score={summary.components.ma_200w_score}
            max={100}
          />
          <ComponentRow
            label="Pi Cycle"
            score={summary.components.pi_cycle_score}
            max={100}
          />
          <ComponentRow
            label="Phase adjustment"
            score={summary.components.phase_adjustment}
            max={20}
            showNegative
          />
        </div>
        <p className="text-xs text-slate-500 mt-3">
          Higher = more euphoric. The phase adjustment adds a small bonus/penalty
          based on where we sit in the 4-year halving cycle.
        </p>
      </div>

      {/* Footer interpretation */}
      <div className="text-sm text-slate-400 italic">{pos.interpretation}</div>
    </div>
  );
}

interface ComponentRowProps {
  label: string;
  score: number | null;
  max: number;
  showNegative?: boolean;
}

function DiagStat({ label, value, accent, small }: { label: string; value: string; accent?: string; small?: boolean }) {
  return (
    <div className="bg-slate-900/60 rounded p-3">
      <div className="text-xs text-slate-400">{label}</div>
      <div className={`mt-1 font-semibold ${accent ?? 'text-slate-200'} ${small ? 'text-xs' : 'text-sm'}`}>
        {value}
      </div>
    </div>
  );
}

function ComponentRow({ label, score, max, showNegative = false }: ComponentRowProps) {
  if (score == null) {
    return (
      <div className="bg-slate-900/60 rounded p-3">
        <div className="text-xs text-slate-400">{label}</div>
        <div className="text-slate-500 text-sm mt-1">n/a</div>
      </div>
    );
  }
  const display = showNegative
    ? (score >= 0 ? `+${score}` : `${score}`)
    : `${score}`;
  const pct = Math.min(100, Math.max(0, (score / max) * 100));
  return (
    <div className="bg-slate-900/60 rounded p-3">
      <div className="flex items-center justify-between mb-1">
        <span className="text-xs text-slate-400">{label}</span>
        <span className="text-sm font-semibold">{display}</span>
      </div>
      <div className="h-1.5 bg-slate-700 rounded overflow-hidden">
        <div
          className="h-full bg-blue-500 transition-all"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
