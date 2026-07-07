import { useState } from 'react';
import {
  Bitcoin,
  Activity,
  Layers,
  Globe,
  Calendar,
  TrendingUp,
} from 'lucide-react';
import CycleSentimentSection from './CycleSentimentSection';
import CyclePositionSection from './CyclePositionSection';
import CycleRiskSection from './CycleRiskSection';
import NetworkHealthSection from './NetworkHealthSection';
import MarketDominanceSection from './MarketDominanceSection';
import CycleBacktestSection from './CycleBacktestSection';
import CycleMacroSection from './CycleMacroSection';

type SubTabKey = 'sentiment' | 'position' | 'risk' | 'network' | 'dominance' | 'backtest' | 'macro';

const SUB_TABS: { key: SubTabKey; label: string; icon: React.ReactNode; ready: boolean; hint: string }[] = [
  { key: 'sentiment',  label: 'Sentiment',     icon: <Activity    className="w-4 h-4" />, ready: true,  hint: 'Fear & Greed Index' },
  { key: 'position',   label: 'Cycle Position',icon: <Calendar    className="w-4 h-4" />, ready: true,  hint: 'Halving cycle phase + risk verdict' },
  { key: 'risk',       label: 'Cycle Risk',    icon: <Layers      className="w-4 h-4" />, ready: true,  hint: 'Mayer / 200W MA / Pi Cycle / ATH / Volatility' },
  { key: 'network',    label: 'Network',       icon: <Activity    className="w-4 h-4" />, ready: true,  hint: 'Hash-rate / Difficulty / Miners Revenue (blockchain.com)' },
  { key: 'dominance',  label: 'Dominance',     icon: <Globe       className="w-4 h-4" />, ready: true,  hint: 'BTC / Altcoin market share (CoinGecko)' },
  { key: 'macro',      label: 'Macro',         icon: <TrendingUp  className="w-4 h-4" />, ready: true,  hint: 'CPI / Fed Funds / USD overlay (Phase 8)' },
];

/**
 * BTC Cycles tab — open-data Bitcoin fair-value & cycle-risk framework.
 *
 * Built in 5 steps:
 *   1. ✅ Backend (4 endpoints + 3 fetchers + math module)
 *   2. ✅ MVP frontend: this tab + Sentiment + Cycle Position sections
 *   3. ⏳ Cycle Risk section (Mayer / 200W MA / Pi Cycle / ATH / volatility)
 *   4. ⏳ Network section (blockchain.com charts) + Dominance section (CoinGecko)
 *   5. ⏳ ~15 tooltips + PROGRESS.md final update
 */
export default function BTCCyclesTab() {
  const [activeSub, setActiveSub] = useState<SubTabKey>('sentiment');

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-gradient-to-r from-orange-900/30 to-yellow-900/20 border border-orange-700/40 rounded-lg p-5">
        <div className="flex items-center gap-3 mb-2">
          <Bitcoin className="w-6 h-6 text-orange-400" />
          <h2 className="text-xl font-bold text-orange-200">BTC Cycles & Risk</h2>
          <span className="ml-auto text-xs text-slate-400">
            open-data framework · no Glassnode required
          </span>
        </div>
        <p className="text-sm text-slate-300">
          Bitcoin's cycle position, sentiment, fair-value and on-chain risk —
          computed from yfinance price data, blockchain.com, alternative.me and
          mempool.space. A Glassnode-free alternative to MVRV Z-Score.
        </p>
      </div>

      {/* Sub-tabs */}
      <div className="border-b border-slate-700">
        <nav className="flex gap-1 flex-wrap">
          {SUB_TABS.map(t => {
            const isActive = activeSub === t.key;
            return (
              <button
                key={t.key}
                onClick={() => t.ready && setActiveSub(t.key)}
                disabled={!t.ready}
                className={`flex items-center gap-2 px-4 py-2.5 rounded-t-lg font-medium text-sm transition-colors border-b-2 ${
                  isActive
                    ? 'bg-slate-800 text-white border-orange-500'
                    : t.ready
                      ? 'text-slate-400 border-transparent hover:text-slate-200 hover:bg-slate-800/50'
                      : 'text-slate-600 border-transparent cursor-not-allowed'
                }`}
                title={t.ready ? t.hint : `${t.hint} — coming in Step ${t.key === 'risk' ? '3' : '4'}`}
              >
                {t.icon}
                {t.label}
                {!t.ready && (
                  <span className="ml-1 text-[10px] px-1.5 py-0.5 rounded bg-slate-700 text-slate-400">
                    soon
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Sub-tab content */}
      {activeSub === 'sentiment' && <CycleSentimentSection />}
      {activeSub === 'position'  && <CyclePositionSection />}
      {activeSub === 'risk'      && <CycleRiskSection />}
      {activeSub === 'network'   && <NetworkHealthSection />}
      {activeSub === 'dominance' && <MarketDominanceSection />}
      {activeSub === 'macro'     && <CycleMacroSection />}
      {activeSub === 'backtest'  && <CycleBacktestSection />}
    </div>
  );
}
