import { useState, useEffect } from 'react';
import { apiService, CorrelationResponse } from '../api/api';
import { Activity, Grid3x3, TrendingUp, TrendingDown, Info } from 'lucide-react';
import { MetricInfo } from './tooltips';

interface CorrelationMatrixProps {
  symbols: string[];
  period: string;
}

export default function CorrelationMatrix({ symbols, period }: CorrelationMatrixProps) {
  const [data, setData] = useState<CorrelationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (symbols && symbols.length >= 2 && period) {
      loadCorrelation(symbols, period);
    }
  }, [symbols, period]);

  const loadCorrelation = async (syms: string[], per: string) => {
    setLoading(true);
    setError(null);
    try {
      const result = await apiService.getCorrelation(syms, per);
      setData(result);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to load correlation matrix');
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-slate-800 rounded-lg border border-slate-700 p-8 flex items-center justify-center">
        <Activity className="w-6 h-6 text-blue-500 animate-spin mr-3" />
        <span className="text-slate-400">Loading correlation data...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-slate-800 rounded-lg border border-red-700 p-6">
        <div className="flex items-center gap-2 text-red-400">
          <Info className="w-5 h-5" />
          <span>{error}</span>
        </div>
      </div>
    );
  }

  if (!data || !data.matrix || data.matrix.length === 0) {
    return null;
  }

  // Helper: get cell color based on correlation value
  const getCellColor = (value: number | null): string => {
    if (value === null) return 'bg-slate-700';
    
    if (value >= 0.9) return 'bg-emerald-600';
    if (value >= 0.7) return 'bg-emerald-500';
    if (value >= 0.4) return 'bg-emerald-400';
    if (value >= 0.1) return 'bg-emerald-300/60';
    if (value > -0.1) return 'bg-slate-600';
    if (value > -0.4) return 'bg-red-300/60';
    if (value > -0.7) return 'bg-red-400';
    if (value > -0.9) return 'bg-red-500';
    return 'bg-red-600';
  };

  const getTextColor = (value: number | null): string => {
    if (value === null) return 'text-slate-400';
    if (Math.abs(value) > 0.6) return 'text-white';
    if (Math.abs(value) > 0.3) return 'text-slate-100';
    return 'text-slate-200';
  };

  // Format symbol for display (e.g., BTC-USD -> BTC)
  const fmtSym = (s: string): string => {
    return s.replace('-USD', '').replace('=X', '').slice(0, 6);
  };

  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-700 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Grid3x3 className="w-5 h-5 text-blue-500" />
          <div>
            <h3 className="font-semibold inline-flex items-center gap-1">
              Correlation Matrix
              <MetricInfo metric="correlation_matrix" idSuffix="matrix" />
            </h3>
            <p className="text-xs text-slate-400">
              {data.symbols.length} assets · {data.data_points} data points · {period}
            </p>
          </div>
        </div>
        <div className="text-xs text-slate-400">
          Avg: <span className="text-slate-200 font-mono">
            {(data.insights.average_correlation ?? 0) >= 0 ? '+' : ''}{(data.insights.average_correlation ?? 0).toFixed(2)}
          </span>
        </div>
      </div>

      {/* Matrix grid */}
      <div className="p-4 overflow-x-auto">
        <table className="border-collapse">
          <thead>
            <tr>
              <th className="p-1"></th>
              {data.symbols.map(sym => (
                <th key={sym} className="p-1 text-xs font-medium text-slate-300 text-center" style={{ minWidth: '70px' }}>
                  {fmtSym(sym)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.matrix.map((row, i) => (
              <tr key={i}>
                <td className="p-1 text-xs font-medium text-slate-300 text-right pr-2">
                  {fmtSym(row[0].row)}
                </td>
                {row.map((cell, j) => (
                  <td key={j} className="p-1">
                    <div
                      className={`
                        w-16 h-16 rounded flex items-center justify-center
                        ${getCellColor(cell.value)} ${getTextColor(cell.value)}
                        font-mono font-medium text-sm
                        hover:scale-110 transition-transform cursor-pointer
                        border border-slate-900/30
                      `}
                      title={`${cell.row} vs ${cell.col}: ${cell.value?.toFixed(3) ?? 'N/A'} (${cell.category})`}
                    >
                      {cell.value !== null ? cell.value.toFixed(2) : '-'}
                    </div>
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Color legend */}
      <div className="px-4 py-3 border-t border-slate-700">
        <div className="flex items-center justify-between gap-4 flex-wrap">
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400">Negative</span>
            <div className="flex gap-0.5">
              <div className="w-6 h-3 bg-red-600 rounded-l"></div>
              <div className="w-6 h-3 bg-red-500"></div>
              <div className="w-6 h-3 bg-red-400"></div>
              <div className="w-6 h-3 bg-red-300/60"></div>
              <div className="w-6 h-3 bg-slate-600"></div>
              <div className="w-6 h-3 bg-emerald-300/60"></div>
              <div className="w-6 h-3 bg-emerald-400"></div>
              <div className="w-6 h-3 bg-emerald-500"></div>
              <div className="w-6 h-3 bg-emerald-600 rounded-r"></div>
            </div>
            <span className="text-slate-400">Positive</span>
          </div>
          <div className="text-xs text-slate-400">
            Hover cells for details
          </div>
        </div>
      </div>

      {/* Insights */}
      {(data.insights.high_correlation_pairs.length > 0 || data.insights.low_correlation_pairs.length > 0) && (
        <div className="px-4 py-3 border-t border-slate-700 grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* High correlation */}
          {data.insights.high_correlation_pairs.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-2">
                <TrendingUp className="w-4 h-4 text-emerald-400" />
                <span className="text-sm font-medium text-slate-300 inline-flex items-center gap-1">
                  High Correlation (Risk!)
                  <MetricInfo metric="high_correlation_pair" idSuffix="insights" />
                </span>
              </div>
              <div className="space-y-1">
                {data.insights.high_correlation_pairs.map((p, i) => (
                  <div key={i} className="flex items-center justify-between text-xs">
                    <span className="text-slate-400">
                      {fmtSym(p.asset_a)} ↔ {fmtSym(p.asset_b)}
                    </span>
                    <span className="text-emerald-400 font-mono">
                      +{(p.correlation ?? 0).toFixed(2)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Low correlation (diversification) */}
          {data.insights.low_correlation_pairs.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-2">
                <TrendingDown className="w-4 h-4 text-blue-400" />
                <span className="text-sm font-medium text-slate-300">Low Correlation (Diversify!)</span>
              </div>
              <div className="space-y-1">
                {data.insights.low_correlation_pairs.map((p, i) => (
                  <div key={i} className="flex items-center justify-between text-xs">
                    <span className="text-slate-400">
                      {fmtSym(p.asset_a)} ↔ {fmtSym(p.asset_b)}
                    </span>
                    <span className={`font-mono ${(p.correlation ?? 0) >= 0 ? 'text-yellow-400' : 'text-blue-400'}`}>
                      {(p.correlation ?? 0) >= 0 ? '+' : ''}{(p.correlation ?? 0).toFixed(2)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Errors (if any) */}
      {data.errors && data.errors.length > 0 && (
        <div className="px-4 py-2 border-t border-slate-700 bg-yellow-900/20">
          <div className="text-xs text-yellow-300">
            <strong>Note:</strong> Some assets couldn't be loaded: {data.errors.map(e => `${e.symbol} (${e.error})`).join(', ')}
          </div>
        </div>
      )}
    </div>
  );
}