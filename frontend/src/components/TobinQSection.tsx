import { useEffect, useState } from 'react';
import { apiService, TobinQResponse } from '../api/api';
import ValuationSection, { ValuationData, ValuationKpi } from './ValuationSection';

interface Props {
  defaultPeriod?: string;
}

function colorForQ(q: number): string {
  if (q >= 1.5) return 'text-red-400';
  if (q >= 1.0) return 'text-orange-400';
  if (q >= 0.65) return 'text-yellow-400';
  if (q >= 0.30) return 'text-cyan-400';
  return 'text-emerald-400';
}

function isBubble(regime: { category: string }) {
  return ['modestly_overvalued', 'significantly_overvalued', 'extreme_overvalued'].includes(regime.category);
}

function toValuationData(r: TobinQResponse): ValuationData {
  const mcap_t = r.latest.equity_mcap_usd_b / 1000;
  const nw_t = r.latest.net_worth_usd_b / 1000;
  const secondary: ValuationKpi[] = [
    { label: 'Total US equity mcap', value: `$${mcap_t.toFixed(2)}T`, sub: `${r.latest.equity_mcap_usd_b.toFixed(0)}B (FRED NCBEILQ027S)`, color: 'text-orange-300' },
    { label: 'Corp net worth',       value: `$${nw_t.toFixed(2)}T`,     sub: `${r.latest.net_worth_usd_b.toFixed(0)}B (FRED BOGZ1LM102090005Q)`, color: 'text-cyan-300' },
    { label: 'Historical percentile', value: `${r.percentile_rank.toFixed(0)}-th`, sub: 'vs full FRED history (1945-Q4 →)', color: 'text-purple-300' },
  ];
  return {
    as_of:           r.as_of,
    primary:         r.latest.q_value,
    primary_label:   r.latest.q_value.toFixed(3),
    primary_color:   colorForQ(r.latest.q_value),
    primary_name:    "Tobin's Q",
    primary_sub:     'equity mcap / net worth (ratio)',
    secondary_kpis:  secondary,
    history_summary: r.history_summary,
    chart_y_label:   "Tobin's Q",
    chart_step:      0.5,
    chart_value_fn:  (p) => p.q_value,
    series:          r.series,
    regime:          r.regime,
    percentile_rank: r.percentile_rank,
    interpretation:  r.interpretation,
    methodology:     r.methodology,
    is_proxy:        false,
    proxy_reason:    undefined,
    dist_thresholds: r.regime_thresholds.map((t) => ({
      lo:    t.min_q,
      hi:    t.max_q === Infinity || t.max_q > 1e9 ? Number.POSITIVE_INFINITY : t.max_q,
      color: t.color,
      title: `${t.category} (${t.min_q}-${t.max_q === Infinity || t.max_q > 1e9 ? '\u221E' : t.max_q})`,
    })),
    dist_value_fn:   (v) => v,
  };
}

export default function TobinQSection({ defaultPeriod = '20y' }: Props) {
  const [period, setPeriod] = useState(defaultPeriod);
  const [data, setData] = useState<ValuationData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    apiService
      .getTobinQ(period)
      .then((r) => { if (!cancelled) setData(toValuationData(r)); })
      .catch((e) => {
        if (cancelled) return;
        setError(e?.response?.data?.detail || e?.message || "Tobin's Q request failed");
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [period]);

  return (
    <ValuationSection
      title="Tobin's Q — US nonfinancial corp equity vs net worth"
      phase="Session 37"
      is_bubble={isBubble}
      data={data}
      loading={loading}
      error={error}
      period={period}
      setPeriod={setPeriod}
      test_id="tobin-q-section"
    />
  );
}
