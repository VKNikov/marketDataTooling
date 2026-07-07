import { useEffect, useState } from 'react';
import { apiService, TrailingPEResponse } from '../api/api';
import ValuationSection, { ValuationData, ValuationKpi } from './ValuationSection';

interface Props {
  defaultPeriod?: string;
}

function colorForPE(p: number): string {
  if (p >= 35) return 'text-red-400';
  if (p >= 25) return 'text-orange-400';
  if (p >= 20) return 'text-yellow-400';
  if (p >= 12) return 'text-cyan-400';
  return 'text-emerald-400';
}

function isBubble(regime: { category: string }) {
  return ['modestly_overvalued', 'significantly_overvalued', 'extreme_overvalued'].includes(regime.category);
}

function toValuationData(r: TrailingPEResponse): ValuationData {
  const earnings_t = r.latest.trailing_4q_real_earnings_b / 1000;
  const secondary: ValuationKpi[] = [
    { label: 'S&P 500 close',         value: r.latest.sp500_close.toFixed(1), sub: 'FRED SP500 (quarterly)', color: 'text-orange-300' },
    { label: '4q trailing earnings',  value: `$${earnings_t.toFixed(2)}T`,    sub: `${r.latest.trailing_4q_real_earnings_b.toFixed(0)}B (FRED A053RC1Q027SBEA)`, color: 'text-cyan-300' },
    { label: 'Historical percentile', value: `${r.percentile_rank.toFixed(0)}-th`, sub: 'vs available sample', color: 'text-purple-300' },
  ];
  return {
    as_of:           r.as_of,
    primary:         r.latest.pe_proxy,
    primary_label:   r.latest.pe_proxy.toFixed(1),
    primary_color:   colorForPE(r.latest.pe_proxy),
    primary_name:    'Trailing P/E proxy',
    primary_sub:     'SP500 / 4q trailing real earnings',
    secondary_kpis:  secondary,
    history_summary: r.history_summary,
    chart_y_label:   'P/E proxy',
    chart_step:      5,
    chart_value_fn:  (p) => p.pe_proxy,
    series:          r.series,
    regime:          r.regime,
    percentile_rank: r.percentile_rank,
    interpretation:  r.interpretation,
    methodology:     r.methodology,
    is_proxy:        false,
    proxy_reason:    undefined,
    dist_thresholds: r.regime_thresholds.map((t) => ({
      lo:    t.min_pe,
      hi:    t.max_pe === Infinity || t.max_pe > 1e9 ? Number.POSITIVE_INFINITY : t.max_pe,
      color: t.color,
      title: `${t.category} (${t.min_pe}-${t.max_pe === Infinity || t.max_pe > 1e9 ? '\u221E' : t.max_pe})`,
    })),
    dist_value_fn:   (v) => v,
  };
}

export default function TrailingPESection({ defaultPeriod = '10y' }: Props) {
  const [period, setPeriod] = useState(defaultPeriod);
  const [data, setData] = useState<ValuationData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    apiService
      .getTrailingPE(period)
      .then((r) => { if (!cancelled) setData(toValuationData(r)); })
      .catch((e) => {
        if (cancelled) return;
        setError(e?.response?.data?.detail || e?.message || 'Trailing P/E request failed');
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [period]);

  return (
    <ValuationSection
      title="Trailing P/E — SP500 / 4q trailing real earnings"
      phase="Session 37"
      is_bubble={isBubble}
      data={data}
      loading={loading}
      error={error}
      period={period}
      setPeriod={setPeriod}
      test_id="trailing-pe-section"
    />
  );
}
