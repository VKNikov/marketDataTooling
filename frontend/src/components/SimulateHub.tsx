import { useState } from 'react';
import { Wallet, BarChart3 } from 'lucide-react';
import DCASimulator from './DCASimulator';
import BacktestSimulator from './BacktestSimulator';

type SimTab = 'dca' | 'backtest';

interface SimulateHubProps {
  defaultSymbol?: string;
  defaultPeriod?: string;
}

const TABS: { key: SimTab; label: string; icon: React.ReactNode; description: string }[] = [
  {
    key: 'dca',
    label: 'DCA',
    icon: <Wallet className="w-4 h-4" />,
    description: 'Dollar-Cost Averaging simulator for a single asset',
  },
  {
    key: 'backtest',
    label: 'Backtest',
    icon: <BarChart3 className="w-4 h-4" />,
    description: 'Multi-asset portfolio backtest with rebalancing and benchmark',
  },
];

export default function SimulateHub({
  defaultSymbol = 'BTC-USD',
  defaultPeriod = '2y',
}: SimulateHubProps) {
  const [active, setActive] = useState<SimTab>('dca');

  return (
    <div className="space-y-4">
      {/* Sub-tab nav */}
      <div className="border-b border-slate-700">
        <nav className="flex gap-1">
          {TABS.map(tab => {
            const isActive = active === tab.key;
            return (
              <button
                key={tab.key}
                onClick={() => setActive(tab.key)}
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

      {/* Sub-tab description */}
      <div className="text-xs text-slate-400 -mt-1">
        {TABS.find(t => t.key === active)?.description}
      </div>

      {/* Active sub-tab content */}
      {active === 'dca' && (
        <DCASimulator
          defaultSymbol={defaultSymbol}
          defaultPeriod={defaultPeriod}
        />
      )}
      {active === 'backtest' && (
        <BacktestSimulator
          defaultSymbols={[defaultSymbol, 'SPY']}
          defaultPeriod={defaultPeriod}
        />
      )}
    </div>
  );
}