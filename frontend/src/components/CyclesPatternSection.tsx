import { useState, useCallback } from 'react';
import { Activity, AlertCircle, RefreshCw, Search, Target, Sparkles } from 'lucide-react';
import {
  apiService,
  CyclePatternMatchResponse,
} from '../api/api';
import { MetricInfo } from './tooltips';

const SEARCH_PERIODS = ['5y', '10y', '20y', 'max'] as const;
const MATCH_COUNTS = [5, 10, 25] as const;

/**
 * Pattern Finder — DTW-based fractal search across price history.
 *
 * Two inputs: a target template window (start, end) and the symbol.
 * Backend slides a same-length window across the symbol's history,
 * z-scores both, ranks candidates by cheap Pearson first, then DTW-
 * rescores the top 250. The top-N matches include forward 30-day
 * returns to show what happened after each similar period — useful
 * sanity check ("after a setup like this, history usually did X").
 */
export default function CyclesPatternSection({
  symbol, period: defaultPeriod,
}: { symbol: string; period: string }) {
  const today     = new Date();
  const defaultTemplateStart = new Date(today.getFullYear() - 1, today.getMonth(), 1).toISOString().slice(0, 10);
  const defaultTemplateEnd   = new Date(today.getFullYear() - 1, today.getMonth() + 6, 0).toISOString().slice(0, 10);

  const [tplStart, setTplStart] = useState(defaultTemplateStart);
  const [tplEnd,   setTplEnd]   = useState(defaultTemplateEnd);
  const [nResults, setNResults] = useState<typeof MATCH_COUNTS[number]>(10);
  const [searchPeriod, setSearchPeriod] = useState<typeof SEARCH_PERIODS[number]>(defaultPeriod as any);
  const [method,    setMethod]    = useState<'dtw' | 'correlation'>('dtw');
  const [data,    setData]    = useState<CyclePatternMatchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState<string | null>(null);

  const search = useCallback(async () => {
    if (!tplStart || !tplEnd) {
      setError('Pick a template start AND end date.');
      return;
    }
    if (tplEnd <= tplStart) {
      setError('Template end must be after start.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const r = await apiService.getCyclePatternMatch(
        symbol, tplStart, tplEnd, nResults, searchPeriod, method,
      );
      setData(r);
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || 'Pattern match failed');
    } finally {
      setLoading(false);
    }
  }, [symbol, tplStart, tplEnd, nResults, searchPeriod, method]);

  return (
    <div className="space-y-4">
      {/* Form */}
      <div className="bg-slate-800 border border-slate-700 rounded-lg p-4">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
          <h4 className="font-semibold inline-flex items-center gap-2">
            <Search className="w-4 h-4 text-emerald-400" />
            Pattern finder (DTW) — {symbol}
            <MetricInfo metric="cycles_pattern_finder" idSuffix="cycles" />
          </h4>
          <button
            onClick={search}
            disabled={loading}
            className="text-slate-300 hover:text-emerald-300 flex items-center gap-1 text-sm bg-emerald-700/30 border border-emerald-700/50 rounded px-3 py-1 disabled:opacity-40"
          >
            {loading ? <Activity className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5" />}
            Search
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          <div>
            <label className="text-xs text-slate-400 mb-1 block">
              Template start
            </label>
            <input
              type="date"
              value={tplStart}
              onChange={(e) => setTplStart(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded px-3 py-2 text-sm text-slate-100 font-mono"
            />
          </div>
          <div>
            <label className="text-xs text-slate-400 mb-1 block">
              Template end
            </label>
            <input
              type="date"
              value={tplEnd}
              onChange={(e) => setTplEnd(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded px-3 py-2 text-sm text-slate-100 font-mono"
            />
          </div>
          <div>
            <label className="text-xs text-slate-400 mb-1 block inline-flex items-center gap-1">
              Search history
              <MetricInfo metric="cycles_pattern_search_period" idSuffix="cycles" />
            </label>
            <div className="flex rounded-md overflow-hidden border border-slate-700">
              {SEARCH_PERIODS.map((p) => (
                <button
                  key={p}
                  onClick={() => setSearchPeriod(p)}
                  className={`flex-1 px-2 py-2 text-xs font-medium transition-colors ${
                    searchPeriod === p
                      ? 'bg-emerald-500 text-slate-900'
                      : 'bg-slate-900 text-slate-400 hover:bg-slate-700 hover:text-slate-200'
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="text-xs text-slate-400 mb-1 block">
              Top N
            </label>
            <div className="flex rounded-md overflow-hidden border border-slate-700">
              {MATCH_COUNTS.map((n) => (
                <button
                  key={n}
                  onClick={() => setNResults(n)}
                  className={`flex-1 px-2 py-2 text-xs font-medium transition-colors ${
                    nResults === n
                      ? 'bg-emerald-500 text-slate-900'
                      : 'bg-slate-900 text-slate-400 hover:bg-slate-700 hover:text-slate-200'
                  }`}
                >
                  {n}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="text-xs text-slate-400 mb-1 block inline-flex items-center gap-1">
              Distance
              <MetricInfo metric="cycles_pattern_distance" idSuffix="cycles" />
            </label>
            <div className="flex rounded-md overflow-hidden border border-slate-700">
              <button
                onClick={() => setMethod('dtw')}
                className={`flex-1 px-2 py-2 text-xs font-medium transition-colors ${
                  method === 'dtw'
                    ? 'bg-emerald-500 text-slate-900'
                    : 'bg-slate-900 text-slate-400 hover:bg-slate-700 hover:text-slate-200'
                }`}
              >
                DTW
              </button>
              <button
                onClick={() => setMethod('correlation')}
                className={`flex-1 px-2 py-2 text-xs font-medium transition-colors ${
                  method === 'correlation'
                    ? 'bg-emerald-500 text-slate-900'
                    : 'bg-slate-900 text-slate-400 hover:bg-slate-700 hover:text-slate-200'
                }`}
              >
                Pearson
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-900/40 border border-red-700 rounded p-3 flex items-start gap-2 text-sm text-red-200">
          <AlertCircle className="w-4 h-4 mt-0.5 flex-shrink-0" /> {error}
        </div>
      )}

      {/* Loading */}
      {loading && !data && (
        <div className="flex items-center justify-center py-12 text-slate-400">
          <Activity className="w-6 h-6 animate-spin mr-2" /> Searching history…
        </div>
      )}

      {/* Results */}
      {data && !loading && (
        <>
          {/* Template + meta cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <SummaryCard label="Template window" value={`${data.template.start} → ${data.template.end}`} />
            <SummaryCard label="Bars in template" value={String(data.template.n_bars)} />
            <SummaryCard
              label="Template return"
              value={`${data.template.window_return_pct > 0 ? '+' : ''}${data.template.window_return_pct.toFixed(2)}%`}
              accent={data.template.window_return_pct >= 0 ? 'text-emerald-400' : 'text-red-400'}
            />
            <SummaryCard label="Search window" value={`${data.search_window_bars} bars (${data.period})`} />
            <SummaryCard
              label="Candidates scanned"
              value={`${data.candidates_scanned}`}
              icon={<Target className="w-3.5 h-3.5 text-cyan-300" />}
            />
            <SummaryCard
              label="DTW-rescored"
              value={`${data.candidates_dtw}`}
              icon={<Sparkles className="w-3.5 h-3.5 text-purple-300" />}
            />
            <SummaryCard label="Distance method" value={data.distance_method.toUpperCase()} />
            <SummaryCard label="Matches returned" value={String(data.matches.length)} />
          </div>

          {/* Matches table */}
          <div className="bg-slate-800 border border-slate-700 rounded-lg overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-900 text-slate-400 text-xs">
                <tr>
                  <th className="px-3 py-2 text-left">#</th>
                  <th className="px-3 py-2 text-right">Distance</th>
                  <th className="px-3 py-2 text-left">Start</th>
                  <th className="px-3 py-2 text-left">End</th>
                  <th className="px-3 py-2 text-right">Start px</th>
                  <th className="px-3 py-2 text-right">End px</th>
                  <th className="px-3 py-2 text-right">Match return %</th>
                  <th className="px-3 py-2 text-right">+30d return %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700">
                {data.matches.map((m) => (
                  <tr key={m.rank} className="hover:bg-slate-700/30">
                    <td className="px-3 py-2 text-slate-400 font-mono">{m.rank}</td>
                    <td className="px-3 py-2 text-right font-mono">
                      <DistanceBadge value={m.distance} />
                    </td>
                    <td className="px-3 py-2 font-mono">{m.start_date}</td>
                    <td className="px-3 py-2 font-mono">{m.end_date}</td>
                    <td className="px-3 py-2 text-right font-mono">{m.start_px.toFixed(2)}</td>
                    <td className="px-3 py-2 text-right font-mono">{m.end_px.toFixed(2)}</td>
                    <td className="px-3 py-2 text-right font-mono">
                      <span className={m.window_return_pct >= 0 ? 'text-emerald-400' : 'text-red-400'}>
                        {m.window_return_pct > 0 ? '+' : ''}{m.window_return_pct.toFixed(2)}%
                      </span>
                    </td>
                    <td className="px-3 py-2 text-right font-mono">
                      {m.forward_30d_return_pct == null ? (
                        <span className="text-slate-500">n/a</span>
                      ) : (
                        <span className={m.forward_30d_return_pct >= 0 ? 'text-emerald-400' : 'text-red-400'}>
                          {m.forward_30d_return_pct > 0 ? '+' : ''}{m.forward_30d_return_pct.toFixed(2)}%
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Interpretation */}
          <div className="text-sm text-slate-400 italic">{data.interpretation}</div>
        </>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function SummaryCard({
  label, value, accent, icon,
}: {
  label: string;
  value: string;
  accent?: string;
  icon?: React.ReactNode;
}) {
  return (
    <div className="bg-slate-900/60 rounded border border-slate-700 p-3">
      <div className="text-xs text-slate-400 mb-1 inline-flex items-center gap-1">
        {icon}{label}
      </div>
      <div className={`text-lg font-semibold ${accent || 'text-slate-100'}`}>
        {value}
      </div>
    </div>
  );
}

function DistanceBadge({ value }: { value: number }) {
  let color = 'bg-slate-700 text-slate-300';
  if (value < 0.5) color = 'bg-emerald-700/40 text-emerald-200';
  else if (value < 1.5) color = 'bg-amber-700/40 text-amber-200';
  else if (value < 3.0) color = 'bg-orange-700/40 text-orange-200';
  else color = 'bg-red-700/40 text-red-200';
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-mono ${color}`}>
      {value.toFixed(4)}
    </span>
  );
}
