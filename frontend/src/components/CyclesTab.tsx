import { useState, useEffect, useCallback } from 'react';
import {
  TrendingUp, GitBranch, Activity, Search, RefreshCw, AlertCircle, Layers, Network,
} from 'lucide-react';
import {
  apiService,
  CycleAssetDef,
} from '../api/api';
import { MetricInfo } from './tooltips';
import CyclesPhaseSection from './CyclesPhaseSection';
import CyclesPatternSection from './CyclesPatternSection';
import CyclesDominantSection from './CyclesDominantSection';
import CyclesMacroSection from './CyclesMacroSection';
import CyclesCrossCorrelationSection from './CyclesCrossCorrelationSection';

const PERIODS = ['2y', '5y', '10y', '20y', 'max'] as const;
type CyclePeriod = typeof PERIODS[number];

type SubTab = 'phase' | 'pattern' | 'dominant' | 'macro' | 'crosscorr';

const SUB_TABS: { key: SubTab; label: string; icon: React.ReactNode }[] = [
  { key: 'phase',     label: 'Cycle phase',        icon: <GitBranch className="w-4 h-4" /> },
  { key: 'pattern',   label: 'Pattern finder',     icon: <Search className="w-4 h-4" /> },
  { key: 'dominant',  label: 'Dominant cycles',    icon: <Activity className="w-4 h-4" /> },
  { key: 'crosscorr', label: 'Cross-correlation',  icon: <Network className="w-4 h-4" /> },
  { key: 'macro',     label: 'Macro overlay',      icon: <Layers className="w-4 h-4" /> },
];

/**
 * Multi-Asset Cycles Tab (Phase 10).
 *
 * A workspace for cycle analysis that works on any yfinance-supported
 * ticker (BTC, SPY, GC=F, TLT, QQQ, IWM, ETH-USD). The tab is intentionally
 * agnostic: the underlying math (DTW, FFT, presidential phase mapping) is
 * the same across asset classes. BTC-only deep dives (onchain, halving,
 * dominance, fear & greed) live in the separate "BTC Cycles" tab.
 *
 * Sub-tabs:
 *   * Cycle phase      — color a price chart by Presidential cycle year
 *                        (1=post-election, ..., 4=election)
 *   * Pattern finder   — DTW-based similar-period search
 *   * Dominant cycles  — FFT spectral decomposition
 *
 * Asset picker at the top selects the symbol for all sub-tabs.
 */
export default function CyclesTab() {
  const [assets, setAssets] = useState<CycleAssetDef[]>([]);
  const [symbol, setSymbol] = useState<string>('BTC-USD');
  const [customSymbol, setCustomSymbol] = useState<string>('');
  const [period, setPeriod] = useState<CyclePeriod>('10y');
  const [subTab, setSubTab] = useState<SubTab>('phase');
  const [refreshKey, setRefreshKey] = useState<number>(0);

  useEffect(() => {
    apiService.getCycleAssets()
      .then((res) => {
        const list = (res.assets || []) as CycleAssetDef[];
        setAssets(list);
        if (list.length && !list.find((a) => a.ticker === symbol)) {
          setSymbol(list[0].ticker);
        }
      })
      .catch((err) => {
        console.error('Failed to fetch cycle asset universe:', err);
      });
  }, []);

  const handleSymbolChange = useCallback((next: string) => {
    if (next === '__custom__') {
      // Keep current, focus the custom input below
      return;
    }
    setSymbol(next);
    setCustomSymbol('');
  }, []);

  const handleCustomApply = useCallback(() => {
    const t = customSymbol.trim().toUpperCase();
    if (!t) return;
    setSymbol(t);
    setRefreshKey((k) => k + 1);
  }, [customSymbol]);

  const asset = assets.find((a) => a.ticker === symbol);
  const features = asset?.sub_features || [];

  return (
    <div className="space-y-6">
      {/* Header + asset picker */}
      <div className="bg-slate-800/50 border border-slate-700 rounded-lg p-4">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-3">
          <h3 className="font-semibold inline-flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-cyan-400" />
            Multi-Asset Cycle Analyzer
            <MetricInfo metric="cycles_overview" idSuffix="cycles" />
          </h3>
          <button
            onClick={() => setRefreshKey((k) => k + 1)}
            className="text-slate-400 hover:text-slate-200 flex items-center gap-1 text-xs"
            title="Refresh"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {/* Symbol picker */}
          <div>
            <label className="text-xs text-slate-400 mb-1 block inline-flex items-center gap-1">
              Asset
              <MetricInfo metric="cycles_asset" idSuffix="cycles" />
            </label>
            <select
              value={assets.find((a) => a.ticker === symbol) ? symbol : '__custom__'}
              onChange={(e) => handleSymbolChange(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded px-3 py-2 text-sm text-slate-100"
            >
              {assets.map((a) => (
                <option key={a.ticker} value={a.ticker}>
                  {a.ticker} — {a.name}
                </option>
              ))}
              <option value="__custom__">Custom (type below)...</option>
            </select>
          </div>

          {/* Period picker */}
          <div>
            <label className="text-xs text-slate-400 mb-1 block inline-flex items-center gap-1">
              History period
              <MetricInfo metric="cycles_period" idSuffix="cycles" />
            </label>
            <div className="flex rounded-md overflow-hidden border border-slate-700">
              {PERIODS.map((p) => (
                <button
                  key={p}
                  onClick={() => setPeriod(p)}
                  className={`flex-1 px-2 py-2 text-xs font-medium transition-colors ${
                    period === p
                      ? 'bg-cyan-500 text-slate-900'
                      : 'bg-slate-900 text-slate-400 hover:bg-slate-700 hover:text-slate-200'
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>

          {/* Class label / features */}
          <div>
            <label className="text-xs text-slate-400 mb-1 block">Asset class</label>
            <div className="bg-slate-900 border border-slate-700 rounded px-3 py-2 text-sm flex items-center gap-2">
              <span className="text-slate-100">{asset?.class_label || asset?.asset_class || '—'}</span>
              {features.length > 0 && (
                <span className="text-xs text-slate-500">
                  · {features.join(', ')}
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Custom ticker input (only when Custom is selected) */}
        {!assets.find((a) => a.ticker === symbol) && (
          <div className="mt-3 flex gap-2 items-end">
            <div className="flex-1">
              <label className="text-xs text-slate-400 mb-1 block">
                Custom yfinance ticker
              </label>
              <input
                type="text"
                value={customSymbol}
                onChange={(e) => setCustomSymbol(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleCustomApply()}
                placeholder="e.g. ^GSPC, GC=F, BTC-USD, XLE"
                className="w-full bg-slate-900 border border-slate-700 rounded px-3 py-2 text-sm text-slate-100 font-mono"
              />
            </div>
            <button
              onClick={handleCustomApply}
              className="px-4 py-2 bg-cyan-500 text-slate-900 rounded font-medium text-sm hover:bg-cyan-400"
            >
              Apply
            </button>
          </div>
        )}
      </div>

      {/* Sub-tab nav */}
      <div className="border-b border-slate-700 flex gap-2 overflow-x-auto">
        {SUB_TABS.map((s) => (
          <button
            key={s.key}
            onClick={() => setSubTab(s.key)}
            className={`px-4 py-2 text-sm font-medium flex items-center gap-2 border-b-2 transition-colors whitespace-nowrap ${
              subTab === s.key
                ? 'border-cyan-400 text-cyan-300'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            {s.icon} {s.label}
          </button>
        ))}
      </div>

      {/* Active sub-tab content */}
      {subTab === 'phase' && (
        <CyclesPhaseSection
          key={`phase-${symbol}-${period}-${refreshKey}`}
          symbol={symbol}
          period={period}
        />
      )}
      {subTab === 'pattern' && (
        <CyclesPatternSection
          key={`pattern-${symbol}-${refreshKey}`}
          symbol={symbol}
          period={period}
        />
      )}
      {subTab === 'dominant' && (
        <CyclesDominantSection
          key={`dominant-${symbol}-${period}-${refreshKey}`}
          symbol={symbol}
          period={period}
        />
      )}
      {subTab === 'crosscorr' && (
        <CyclesCrossCorrelationSection key={`crosscorr-${refreshKey}`} />
      )}
      {subTab === 'macro' && (
        <CyclesMacroSection
          key={`macro-${symbol}-${period}-${refreshKey}`}
          symbol={symbol}
          period={period}
        />
      )}

      {/* Footer hint */}
      <div className="text-xs text-slate-500 italic px-1 flex items-start gap-2">
        <AlertCircle className="w-3 h-3 mt-0.5 text-slate-600 flex-shrink-0" />
        <span>
          Cycle phase uses US Presidential 4-year cycles (election / inauguration dates hardcoded
          since 1928). For tickers outside US equities, the shading still shows calendar position
          but the per-cycle-year stats apply cleanly only to equity indexes.
          For BTC deep-dive features (onchain, halving, dominance, fear &amp; greed) use the
          dedicated "BTC Cycles" tab.
        </span>
      </div>
    </div>
  );
}
