import { useEffect, useState } from 'react';
import { apiService, ShillerCapeResponse } from '../api/api';
import ValuationSection, { ValuationData, ValuationKpi } from './ValuationSection';

interface Props {
  defaultPeriod?: string;
}

function colorForCape(c: number): string {
  if (c >= 35) return 'text-red-400';
  if (c >= 25) return 'text-orange-400';
  if (c >= 20) return 'text-yellow-400';
  if (c >= 10) return 'text-cyan-400';
  return 'text-emerald-400';
}

function isBubble(regime: { category: string }) {
  return ['modestly_overvalued', 'significantly_overvalued', 'extreme_overvalued'].includes(regime.category);
}

function toValuationData(r: ShillerCapeResponse): ValuationData {
  const earnings_t = r.latest.trailing_5y_real_earnings_b / 1000;
  const secondary: ValuationKpi[] = [
    { label: 'S&P 500 close',         value: r.latest.sp500_close.toFixed(1), sub: 'FRED SP500 (quarterly)', color: 'text-orange-300' },
    { label: '5y trailing earnings',  value: `$${earnings_t.toFixed(2)}T`,    sub: `${r.latest.trailing_5y_real_earnings_b.toFixed(0)}B (FRED A053RC1Q027SBEA)`, color: 'text-cyan-300' },
    { label: 'Historical percentile', value: `${r.percentile_rank.toFixed(0)}-th`, sub: 'vs available sample', color: 'text-purple-300' },
  ];
  return {
    as_of:           r.as_of,
    primary:         r.latest.cape_proxy,
    primary_label:   r.latest.cape_proxy.toFixed(1),
    primary_color:   colorForCape(r.latest.cape_proxy),
    primary_name:    'Shiller CAPE proxy',
    primary_sub:     'SP500 / 5y trailing real earnings',
    secondary_kpis:  secondary,
    history_summary: r.history_summary,
    chart_y_label:   'CAPE proxy',
    chart_step:      5,
    chart_value_fn:  (p) => p.cape_proxy,
    series:          r.series,
    regime:          r.regime,
    percentile_rank: r.percentile_rank,
    interpretation:  r.interpretation,
    methodology:     r.methodology,
    is_proxy:        r.is_proxy,
    proxy_reason:    r.proxy_reason,
    dist_thresholds: r.regime_thresholds.map((t) => ({
      lo:    t.min_cape,
      hi:    t.max_cape === Infinity || t.max_cape > 1e9 ? Number.POSITIVE_INFINITY : t.max_cape,
      color: t.color,
      title: `${t.category} (${t.min_cape}-${t.max_cape === Infinity || t.max_cape > 1e9 ? '\u221E' : t.max_cape})`,
    })),
    dist_value_fn:   (v) => v,
  };
}

export default function ShillerCapeSection({ defaultPeriod = '10y' }: Props) {
  const [period, setPeriod] = useState(defaultPeriod);
  const [data, setData] = useState<ValuationData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    apiService
      .getShillerCape(period)
      .then((r) => { if (!cancelled) setData(toValuationData(r)); })
      .catch((e) => {
        if (cancelled) return;
        setError(e?.response?.data?.detail || e?.message || 'Shiller CAPE request failed');
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [period]);

  return (
    <ValuationSection
      title="Shiller CAPE — SP500 / trailing real earnings (5y proxy)"
      phase="Session 37"
      is_bubble={isBubble}
      data={data}
      loading={loading}
      error={error}
      period={period}
      setPeriod={setPeriod}
      test_id="shiller-cape-section"
    />
  );
}
