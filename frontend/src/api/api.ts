import axios from 'axios';

const API_BASE = '/api';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
});

export interface Asset {
  symbol: string;
  name: string;
  asset_type: string;
  is_active: boolean;
}

export interface MetricSummary {
  symbol: string;
  period: string;
  data_points: number;
  volatility: {
    value: number;
    pct: number;
    category: string;
    risk_level: string;
    description: string;
  };
  sharpe_ratio: {
    value: number;
    category: string;
    rating: string;
    description: string;
  };
  sortino_ratio: {
    value: number;
  };
  calmar_ratio: {
    value: number;
  };
  max_drawdown: {
    max_drawdown: number;
    max_drawdown_pct: number;
    peak_date: string | null;
    trough_date: string | null;
    recovery_date: string | null;
    in_drawdown: boolean;
    current_drawdown_pct: number;
    category: string;
    risk_level: string;
  };
  var: {
    var_95: number;
    var_95_pct: number;
    cvar_95: number;
    var_99: number;
    var_99_pct: number;
  };
}

export interface PriceData {
  symbol: string;
  period: string;
  data_points: number;
  start_date: string;
  end_date: string;
  latest_price: number;
  latest_date: string;
}

export interface PriceHistoryPoint {
  date: string;
  open: number | null;
  high: number | null;
  low: number | null;
  close: number | null;
  volume: number | null;
}

export interface PriceHistory {
  symbol: string;
  period: string;
  data_points: number;
  history: PriceHistoryPoint[];
}

export interface CompareAsset {
  symbol: string;
  latest_price?: number;
  volatility?: number;
  volatility_pct?: number;
  sharpe_ratio?: number;
  max_drawdown?: number;
  max_drawdown_pct?: number;
  var_95?: number;
  in_drawdown?: boolean;
  error?: string;
}

export interface CompareResponse {
  period: string;
  assets: CompareAsset[];
}

export interface CorrelationCell {
  row: string;
  col: string;
  value: number | null;
  category: string;
  strength: string;
}

export interface CorrelationInsights {
  average_correlation: number;
  high_correlation_pairs: Array<{
    asset_a: string;
    asset_b: string;
    correlation: number;
  }>;
  low_correlation_pairs: Array<{
    asset_a: string;
    asset_b: string;
    correlation: number;
  }>;
  total_pairs: number;
}

export interface CorrelationResponse {
  period: string;
  symbols: string[];
  matrix: CorrelationCell[][];
  data_points: number;
  insights: CorrelationInsights;
  errors: Array<{ symbol: string; error: string }>;
}

// ---------------------------------------------------------------------------
// Rolling correlation (session 34) — time-series ρ between a pair
// ---------------------------------------------------------------------------

export interface RollingCorrelationPoint {
  date: string;
  value: number;
}

export interface RollingCorrelationSummary {
  current: number;
  min: number;
  max: number;
  mean: number;
  std: number;
  /** Count of zero-crossings of the series (sign flips). */
  regime_changes: number;
}

export interface RollingCorrelationInterpretation {
  value: number;
  category: string;
  strength: string;
  description: string;
}

export interface RollingCorrelationResponse {
  symbol_a: string;
  symbol_b: string;
  period: string;
  window: number;
  data_points: number;
  start_date: string;
  end_date: string;
  series: RollingCorrelationPoint[];
  summary: RollingCorrelationSummary;
  interpretation: RollingCorrelationInterpretation;
}

// ---------------------------------------------------------------------------
// Macro indicators types
// ---------------------------------------------------------------------------

export interface MacroIndicatorMeta {
  key: string;
  fred_code: string;
  name: string;
  unit: string;
  category: string;
}

export interface MacroIndicatorsResponse {
  indicators: MacroIndicatorMeta[];
  by_category: Record<string, MacroIndicatorMeta[]>;
}

export interface MacroSeriesResponse {
  indicator: string;
  fred_code: string;
  name: string;
  unit: string;
  category: string;
  data_points: number;
  start_date: string | null;
  end_date: string | null;
  series: Array<{ date: string; value: number | null }>;
}

export interface MacroSummaryChange {
  absolute: number | null;
  pct: number | null;
}

export interface MacroSummaryResponse {
  indicator: string;
  name: string;
  unit: string;
  category: string;
  latest_date: string;
  latest_value: number;
  latest_value_display: string;
  changes: Record<string, MacroSummaryChange>;
  high_52w: number | null;
  low_52w: number | null;
}

export interface YieldCurveResponse {
  latest_date: string;
  yield_2y: number;
  yield_10y: number;
  spread: number;
  spread_bps: number;
  is_inverted: boolean;
  inversion_days_last_6mo: number;
  total_days_last_6mo: number;
  interpretation: string;
  data_points: number;
  series: Array<{ date: string; yield_2y: number; yield_10y: number; spread: number }>;
}

// ---------------------------------------------------------------------------
// Portfolio Optimization types
// ---------------------------------------------------------------------------

export type OptimizeMode = 'max_sharpe' | 'min_volatility' | 'target_return' | 'target_risk';

export interface OptimizeRequest {
  symbols: string[];
  period: string;
  mode: OptimizeMode;
  target_return?: number | null;
  target_risk?: number | null;
  risk_free_rate: number;
}

export interface RiskContribution {
  weight: number;
  marginal_contribution: number;
  risk_contribution: number;
  risk_contribution_pct: number;
}

export interface DiversificationScore {
  score: number;
  hhi: number;
  category: string;
  description: string;
}

export interface OptimizeResponse {
  symbols: string[];
  period: string;
  trading_days: number;
  data_points: number;
  weights: Record<string, number>;
  expected_return: number;
  volatility: number;
  sharpe_ratio: number;
  method: string;
  risk_contributions: Record<string, RiskContribution>;
  diversification: DiversificationScore;
}

// ---------- Risk Parity (Session 35) ----------

export type RiskParityMethod = 'inverse_vol' | 'erc_diag' | 'erc_full';

export interface RiskParityRequest {
  symbols: string[];
  period: string;
  method: RiskParityMethod;
}

export interface RiskContributionSimple {
  weight: number;
  rc_pct: number;
}

export interface EqualWeightBenchmark {
  expected_return: number;
  volatility: number;
  sharpe_ratio: number;
  diversification: DiversificationScore;
}

export interface RiskParityResponse {
  symbols: string[];
  period: string;
  method: RiskParityMethod;
  available_methods: RiskParityMethod[];
  trading_days: number;
  data_points: number;
  weights: Record<string, number>;
  weights_array: number[];
  risk_contributions: Record<string, RiskContributionSimple>;
  annualised_vols: Record<string, number>;
  expected_return: number;
  volatility: number;
  sharpe_ratio: number;
  diversification: DiversificationScore;
  equal_weight_benchmark: EqualWeightBenchmark;
  cov_matrix: number[][];
  correlation_matrix: number[][];
  description: string;
  fetch_warnings: Array<{ symbol: string; reason: string }>;
}

export interface FrontierPoint {
  expected_return: number;
  volatility: number;
  sharpe_ratio: number;
}

export interface FrontierHighlight {
  weights: Record<string, number>;
  expected_return: number;
  volatility: number;
  sharpe_ratio: number;
}

export interface EfficientFrontierResponse {
  symbols: string[];
  period: string;
  trading_days: number;
  data_points: number;
  n_points: number;
  risk_free_rate: number;
  frontier: FrontierPoint[];
  highlights: {
    max_sharpe: FrontierHighlight | null;
    min_volatility: FrontierHighlight | null;
    equal_weight: FrontierHighlight;
  };
}

export interface PortfolioStatsRequest {
  weights: Record<string, number>;
  period: string;
  risk_free_rate: number;
}

export interface PortfolioStatsResponse {
  symbols: string[];
  period: string;
  trading_days: number;
  data_points: number;
  weights: Record<string, number>;
  weight_sum: number;
  expected_return: number;
  volatility: number;
  sharpe_ratio: number;
  risk_free_rate: number;
  risk_contributions: Record<string, RiskContribution>;
  diversification: DiversificationScore;
}

// ---------------------------------------------------------------------------
// DCA (Dollar-Cost Averaging) simulator types
// ---------------------------------------------------------------------------

export type DCAFrequency = 'daily' | 'weekly' | 'biweekly' | 'monthly' | 'quarterly';

export interface DCARequest {
  symbol: string;
  amount_per_period: number;
  frequency: DCAFrequency;
  period?: string;
  start_date?: string | null;
  end_date?: string | null;
}

export interface DCATimeseriesPoint {
  date: string;
  price: number;
  units: number;
  invested: number;
  value: number;
  avg_cost: number;
}

export interface DCALumpSum {
  total_invested: number;
  entry_price: number;
  final_value: number;
  total_return_pct: number;
  dca_outperformed_pct: number;
}

export interface DCAInterpretation {
  return_label: string;
  cagr_label: string;
  max_drawdown_label: string;
  dca_vs_lump_label: string;
}

export interface DCAResponse {
  symbol: string;
  frequency: DCAFrequency;
  amount_per_period: number;
  start_date: string;
  end_date: string;
  first_purchase_date: string;
  last_purchase_date: string;
  data_points: number;
  n_purchases: number;
  total_invested: number;
  total_units: number;
  average_cost: number;
  final_price: number;
  final_value: number;
  total_return_pct: number;
  cagr_pct: number;
  max_drawdown_pct: number;
  max_drawdown_date: string | null;
  lump_sum: DCALumpSum;
  interpretation: DCAInterpretation;
  timeseries: DCATimeseriesPoint[];
}

// ---------------------------------------------------------------------------
// Portfolio Backtest types
// ---------------------------------------------------------------------------

export type RebalanceFrequency = 'none' | 'monthly' | 'quarterly';

export interface BacktestRequest {
  symbols: string[];
  weights: Record<string, number>;
  period?: string;
  rebalance_frequency?: RebalanceFrequency;
  initial_capital?: number;
  transaction_cost_pct?: number;
  benchmark?: string | null;
  risk_free_rate?: number;
}

export interface BacktestTimeseriesPoint {
  date: string;
  portfolio_value: number;
  weights: Record<string, number>;
}

export interface BenchmarkTimeseriesPoint {
  date: string;
  value: number;
}

export interface BenchmarkBlock {
  name: string;
  initial_value: number;
  final_value: number;
  total_return_pct: number;
  cagr_pct: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  max_drawdown_pct: number;
  volatility_pct: number;
}

export interface ComparisonBlock {
  alpha_return_pct: number;
  alpha_cagr_pct: number;
  alpha_sharpe: number;
  drawdown_difference_pct: number;
  beat_benchmark: boolean;
  lower_drawdown: boolean;
}

export interface BacktestInterpretation {
  return_label: string;
  sharpe_label: string;
  rebalance_label: string;
  drawdown_label: string;
  cagr_label: string;
}


export interface BTCBacktestSignalVerdict {
  at: 'top' | 'bottom';
  price_usd?: number | null;
  signals_fired: Record<string, boolean>;
  correct_signals: number;
  verdict: string;
  indicator_summary: {
    mayer_multiple: string;
    pi_proximity_pct: string;
    '200w_ma_distance': string;
    phase: string;
  };
  skipped?: boolean;
  reason?: string;
}

export interface BTCBacktestSnapshot {
  label: string;
  date: string;
  price_usd: number;
  mayer: { value: number | null; status: string; ma_200d: number | null };
  ma_200w: { distance_pct: number | null; status: string };
  pi_cycle: { top_proximity_pct: number | null; status: string };
  phase: string;
  skipped?: boolean;
}

export interface BTCBacktestCycle {
  cycle: { id: string; label: string; start: string; end: string };
  skipped?: boolean;
  reason?: string;
  error?: string;
  peak?: { date: string; value: number };
  trough?: { date: string; value: number };
  peak_verdict?: BTCBacktestSignalVerdict;
  trough_verdict?: BTCBacktestSignalVerdict;
  snapshots?: { peak_snapshots: BTCBacktestSnapshot[]; trough_snapshots: BTCBacktestSnapshot[] };
}

export interface BTCBacktestResponse {
  generated_at: string;
  data_window: { start: string; end: string; data_points: number };
  summary: {
    cycles_backtested: number;
    top_signals_fired_mod_or_strong: number;
    bottom_signals_fired_mod_or_strong: number;
    top_hit_rate: string;
    bottom_hit_rate: string;
  };
  cycles: BTCBacktestCycle[];
  symbol: string;
  period: string;
}

// === BTC Macro Overlay (Phase 8) ===
export interface BTCMacroLatest {
  key: string;
  name: string;
  unit: string;
  latest_date: string;
  latest_value: number;
  latest_value_display: string;
  yoy_pct?: number | null;
  change_1y_pct?: number | null;
  change_5y_pct?: number | null;
  change_1y_pp?: number | null;
  change_5y_pp?: number | null;
  status: string;
  label: string;
}
export interface BTCMacroRegime {
  headline: string;
  fed_stance: string;
  inflation_regime: string;
  dollar_regime: string;
  btc_tailwind: string;
  verdict: string;
  score: number;
  interpretation: string;
}
export interface BTCMacroCorrelationTriple {
  '3m':  number | null;
  '12m': number | null;
  full:  number | null;
}
export interface BTCMacroTimeseriesPoint { date: string; value: number | null }
export interface BTCMacroTimeseries {
  btc_price:    BTCMacroTimeseriesPoint[];
  cpi_level:    BTCMacroTimeseriesPoint[];
  cpi_yoy_pct:  BTCMacroTimeseriesPoint[];
  fedfunds:     BTCMacroTimeseriesPoint[];
  dxy:          BTCMacroTimeseriesPoint[];
  common_index: string[];
}
export interface BTCMacroContextResponse {
  symbol: string;
  period: string;
  as_of: string;
  data_points: number;
  btc_price_latest_usd: number;
  macros: {
    cpi:      BTCMacroLatest | null;
    fedfunds: BTCMacroLatest | null;
    dxy:      BTCMacroLatest | null;
  };
  regime: BTCMacroRegime;
  correlations: {
    btc_vs_cpi:      BTCMacroCorrelationTriple;
    btc_vs_fedfunds: BTCMacroCorrelationTriple;
    btc_vs_dxy:      BTCMacroCorrelationTriple;
  };
  timeseries: BTCMacroTimeseries;
  warning?: string;
}
export interface BacktestResponse {
  symbols: string[];
  target_weights: Record<string, number>;
  initial_capital: number;
  rebalance_frequency: RebalanceFrequency;
  transaction_cost_pct: number;
  start_date: string;
  end_date: string;
  data_points: number;
  n_rebalances: number;
  trading_days: number;
  risk_free_rate: number;
  final_value: number;
  total_return_pct: number;
  cagr_pct: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  max_drawdown_pct: number;
  volatility_pct: number;
  benchmark: BenchmarkBlock | null;
  comparison: ComparisonBlock | null;
  interpretation: BacktestInterpretation;
  timeseries: BacktestTimeseriesPoint[];
  benchmark_timeseries: BenchmarkTimeseriesPoint[];
  fetch_errors: Array<{ symbol: string; error: string }>;
}

export const apiService = {
  // Assets
  async getAssets(): Promise<Asset[]> {
    const response = await api.get<Asset[]>('/assets');
    return response.data;
  },

  // Prices
  async getPrices(symbol: string, period: string = '2y'): Promise<PriceData> {
    const response = await api.get<PriceData>(`/prices/${symbol}`, {
      params: { period },
    });
    return response.data;
  },

  // Full price history (OHLCV) for charts
  async getPriceHistory(symbol: string, period: string = '2y'): Promise<PriceHistory> {
    const response = await api.get<PriceHistory>(`/prices/${symbol}/history`, {
      params: { period },
    });
    return response.data;
  },

  // Metrics
  async getMetricSummary(symbol: string, period: string = '2y'): Promise<MetricSummary> {
    const response = await api.get<MetricSummary>(`/metrics/${symbol}/summary`, {
      params: { period },
    });
    return response.data;
  },

  // Compare
  async compareAssets(symbols: string[], period: string = '2y'): Promise<CompareResponse> {
    const response = await api.get<CompareResponse>('/analyze/compare', {
      params: { symbols: symbols.join(','), period },
    });
    return response.data;
  },

  // Correlation matrix
  async getCorrelation(symbols: string[], period: string = '1y'): Promise<CorrelationResponse> {
    const response = await api.get<CorrelationResponse>('/analyze/correlation', {
      params: { symbols: symbols.join(','), period },
    });
    return response.data;
  },

  // Rolling correlation between a pair (time-series view of ρ)
  async getRollingCorrelation(
    symbolA: string,
    symbolB: string,
    period: string = '2y',
    window: number = 30,
  ): Promise<RollingCorrelationResponse> {
    const response = await api.get<RollingCorrelationResponse>(
      '/analyze/correlation/rolling',
      { params: { symbol_a: symbolA, symbol_b: symbolB, period, window } },
    );
    return response.data;
  },

  // Macro indicators
  async getMacroIndicators(): Promise<MacroIndicatorsResponse> {
    const response = await api.get<MacroIndicatorsResponse>('/macro/indicators');
    return response.data;
  },

  async getMacroSeries(indicator: string, limit = 2000): Promise<MacroSeriesResponse> {
    const response = await api.get<MacroSeriesResponse>(`/macro/${indicator}`, {
      params: { limit },
    });
    return response.data;
  },

  async getMacroSummary(indicator: string): Promise<MacroSummaryResponse> {
    const response = await api.get<MacroSummaryResponse>(`/macro/${indicator}/summary`);
    return response.data;
  },

  async getYieldCurve(): Promise<YieldCurveResponse> {
    const response = await api.get<YieldCurveResponse>('/macro/yield-curve');
    return response.data;
  },

  // Portfolio optimization
  async optimizePortfolio(req: OptimizeRequest): Promise<OptimizeResponse> {
    const response = await api.post<OptimizeResponse>('/portfolio/optimize', req);
    return response.data;
  },

  async calculateRiskParity(req: RiskParityRequest): Promise<RiskParityResponse> {
    const response = await api.post<RiskParityResponse>('/portfolio/risk-parity', req);
    return response.data;
  },

  // Efficient frontier
  async getEfficientFrontier(
    symbols: string[],
    period: string = '1y',
    nPoints: number = 50,
    riskFreeRate: number = 0.02,
  ): Promise<EfficientFrontierResponse> {
    const response = await api.post<EfficientFrontierResponse>('/portfolio/efficient-frontier', {
      symbols,
      period,
      n_points: nPoints,
      risk_free_rate: riskFreeRate,
    });
    return response.data;
  },

  // Portfolio stats (evaluate custom weights)
  async getPortfolioStats(req: PortfolioStatsRequest): Promise<PortfolioStatsResponse> {
    const response = await api.post<PortfolioStatsResponse>('/portfolio/stats', req);
    return response.data;
  },

  // DCA simulation
  async simulateDCA(req: DCARequest): Promise<DCAResponse> {
    const response = await api.post<DCAResponse>('/analyze/dca', req);
    return response.data;
  },

  // Portfolio backtest
  async backtestPortfolio(req: BacktestRequest): Promise<BacktestResponse> {
    const response = await api.post<BacktestResponse>('/analyze/backtest', req);
    return response.data;
  },

  // -------------------------------------------------------------------------
  // BTC Cycles endpoints (open-data fair-value & cycle-risk framework)
  // -------------------------------------------------------------------------

  async getBTCDominance(): Promise<BTCDominanceResponse> {
    const response = await api.get<BTCDominanceResponse>('/btc/dominance');
    return response.data;
  },

  async getBTCOnchain(
    timespan: string = '5years',
    limit: number = 1800,
  ): Promise<BTCOnchainResponse> {
    const response = await api.get<BTCOnchainResponse>('/btc/onchain', {
      params: { timespan, limit },
    });
    return response.data;
  },

  async getBTCSentiment(limit: number = 730): Promise<BTCSentimentResponse> {
    const response = await api.get<BTCSentimentResponse>('/btc/sentiment', {
      params: { limit },
    });
    return response.data;
  },

  async getBTCCycle(period: string = '5y'): Promise<BTCCycleResponse> {
    const response = await api.get<BTCCycleResponse>('/btc/cycle', {
      params: { period },
    });
    return response.data;
  },

  async getBTCBacktest(period: string = 'max'): Promise<BTCBacktestResponse> {
    const response = await api.get<BTCBacktestResponse>('/btc/backtest', {
      params: { period },
    });
    return response.data;
  },

  async getBTCMacroContext(period: string = '5y'): Promise<BTCMacroContextResponse> {
    const response = await api.get<BTCMacroContextResponse>('/btc/macro-context', {
      params: { period },
    });
    return response.data;
  },

  async getBTCDominanceHistory(
    period: string = '1y',
    top_n: number = 20,
  ): Promise<BTCDominanceHistoryResponse> {
    const response = await api.get<BTCDominanceHistoryResponse>(
      '/btc/dominance/history',
      { params: { period, top_n } },
    );
    return response.data;
  },

  // ----- Phase 10: multi-asset Cycles -----
  async getCycleAssets(): Promise<{ assets: CycleAssetDef[]; total: number }> {
    const response = await api.get<{ assets: CycleAssetDef[]; total: number }>(
      '/cycles/assets',
    );
    return response.data;
  },
  async getCyclePresidential(symbol: string, period: string = '10y'): Promise<CyclePresidentialResponse> {
    const response = await api.get<CyclePresidentialResponse>(
      '/cycles/presidential',
      { params: { symbol, period } },
    );
    return response.data;
  },
  async getCyclePatternMatch(
    symbol: string,
    template_start: string,
    template_end: string,
    n: number = 10,
    period: string = '10y',
    distance_method: string = 'dtw',
  ): Promise<CyclePatternMatchResponse> {
    const response = await api.get<CyclePatternMatchResponse>(
      '/cycles/pattern-match',
      { params: { symbol, template_start, template_end, n, period, distance_method } },
    );
    return response.data;
  },
  async getCycleDominantCycles(
    symbol: string,
    period: string = '10y',
    max_cycles: number = 8,
  ): Promise<CycleDominantCyclesResponse> {
    const response = await api.get<CycleDominantCyclesResponse>(
      '/cycles/dominant-cycles',
      { params: { symbol, period, max_cycles } },
    );
    return response.data;
  },
  async getCycleCrossCorrelation(
    symbols: string[] | null = null,
    period: string = '2y',
    method: string = 'log_returns',
  ): Promise<CycleCrossCorrelationResponse> {
    const params: Record<string, string> = { period, method };
    if (symbols && symbols.length) {
      params.symbols = symbols.join(',');
    }
    const response = await api.get<CycleCrossCorrelationResponse>(
      '/cycles/cross-correlation',
      { params },
    );
    return response.data;
  },

  // Buffett Indicator — US stock market valuation ratio (Phase 11)
  async getBuffettIndicator(
    period: string = '20y'
  ): Promise<BuffettIndicatorResponse> {
    const response = await api.get<BuffettIndicatorResponse>(
      '/macro/buffett-indicator',
      { params: { period } },
    );
    return response.data;
  },

  async getEquityYield(
    period: string = '20y'
  ): Promise<EquityYieldResponse> {
    const response = await api.get<EquityYieldResponse>(
      '/macro/equity-yield',
      { params: { period } },
    );
    return response.data;
  },

  /** Session 37 — Tobin's Q (replaces retired NCBINDFUNDRESEQ027S). */
  async getTobinQ(
    period: string = '20y'
  ): Promise<TobinQResponse> {
    const response = await api.get<TobinQResponse>(
      '/macro/tobins-q',
      { params: { period } },
    );
    return response.data;
  },

  /** Session 37 — Shiller CAPE 5y proxy (FRED SP500 2016-07 limit). */
  async getShillerCape(
    period: string = '20y'
  ): Promise<ShillerCapeResponse> {
    const response = await api.get<ShillerCapeResponse>(
      '/macro/shiller-cape',
      { params: { period } },
    );
    return response.data;
  },

  /** Session 37 — Trailing P/E (date-norm fix restored joined rows). */
  async getTrailingPE(
    period: string = '20y'
  ): Promise<TrailingPEResponse> {
    const response = await api.get<TrailingPEResponse>(
      '/macro/trailing-pe',
      { params: { period } },
    );
    return response.data;
  },

  async getCycleMacroContext(symbol: string, period: string = '5y'): Promise<CycleMacroContextResponse> {
    const response = await api.get<CycleMacroContextResponse>(
      '/cycles/macro-context',
      { params: { symbol, period } },
    );
    return response.data;
  },
  async getCycleCloses(
    symbol: string,
    period: string = '10y',
    freq: string = 'W',
  ): Promise<CycleClosesResponse> {
    const response = await api.get<CycleClosesResponse>(
      '/cycles/closes',
      { params: { symbol, period, freq } },
    );
    return response.data;
  },
};

// ---------------------------------------------------------------------------
// Phase 10: Multi-Asset Cycles types
// ---------------------------------------------------------------------------

export interface CycleAssetDef {
  ticker: string;
  name: string;
  asset_class: string;
  class_label?: string;
  sub_features: string[];
}

export interface CyclePresidentialPhaseStat {
  label: string;
  color: string;
  n_bars: number;
  n_cycles: number;
  avg_return_pct: number | null;
  avg_vol_pct: number | null;
  max_dd_pct: number | null;
}

export interface CyclePresidentialPhase {
  date: string;
  end_date: string;
  cycle_year: 1 | 2 | 3 | 4;
  color: string;
  label: string;
  year: number;
}

export interface CyclePresidentialEvent {
  date: string;
  type: 'election' | 'inauguration';
  label: string;
}

export interface CyclePresidentialCurrentPhase {
  cycle_year: 1 | 2 | 3 | 4 | null;
  label: string | null;
}

export interface CyclePresidentialResponse {
  symbol: string;
  name: string | null;
  asset_class: string | null;
  as_of: string;
  data_points: number;
  start_date: string;
  end_date: string;
  current_phase: CyclePresidentialCurrentPhase;
  phase_summary: Record<string, CyclePresidentialPhaseStat>;
  phases: CyclePresidentialPhase[];
  events: CyclePresidentialEvent[];
  interpretation: string;
  source: string;
  symbol_requested?: string;
  symbol_resolved?: string;
}

export interface CyclePatternMatch {
  rank: number;
  distance: number;
  start_date: string;
  end_date: string;
  start_px: number;
  end_px: number;
  window_return_pct: number;
  forward_30d_return_pct: number | null;
}

export interface CyclePatternMatchTemplate {
  start: string;
  end: string;
  n_bars: number;
  start_px: number;
  end_px: number;
  window_return_pct: number;
}

export interface CyclePatternMatchResponse {
  symbol: string;
  template: CyclePatternMatchTemplate;
  period: string;
  search_window_bars: number;
  candidates_scanned: number;
  candidates_dtw: number;
  distance_method: string;
  matches: CyclePatternMatch[];
  interpretation: string;
  symbol_requested?: string;
  symbol_resolved?: string;
}

export interface CycleDominantCycle {
  period_days: number;
  period_label: string;
  power: number;
  share_pct: number;
}

export interface CycleSpectrumPoint {
  period_days: number;
  power: number;        // Gaussian-smoothed PSD value (Phase 10D polish)
  power_raw: number;    // raw (unsmoothed) periodogram value
}

export interface CycleFFTSmoothing {
  kernel: 'gaussian' | 'boxcar' | string;
  sigma: number;
  width_taps: number;
  note: string;
}

export interface CycleDominantCyclesResponse {
  symbol: string;
  period: string;
  as_of: string;
  data_points: number;
  method: string;
  smoothing: CycleFFTSmoothing;
  cycles: CycleDominantCycle[];
  spectrum: CycleSpectrumPoint[];
  interpretation: string;
  symbol_requested?: string;
  symbol_resolved?: string;
}

// === Phase 10D polish: cross-asset correlation matrix ===
export interface CycleCrossCorrelationCell {
  row: string;
  col: string;
  value: number | null;
  category: string;
  strength: string;
}
export interface CycleCrossCorrelationPair {
  asset_a: string;
  asset_b: string;
  correlation: number;
  category: string;
  strength: string;
}
export interface CycleCrossCorrelationResponse {
  symbols: string[];
  period: string;
  method: string;
  data_points: number;
  start_date: string;
  end_date: string;
  matrix: CycleCrossCorrelationCell[][];
  avg_correlation: number | null;
  strongest_pairs: CycleCrossCorrelationPair[];
  weakest_pairs:   CycleCrossCorrelationPair[];
  errors: Array<{ symbol: string; error: string }>;
  interpretation: string;
}

// ---------------------------------------------------------------------------
// Buffett Indicator (Phase 11 - stock-market valuation).
// Backend: backend/metrics/stock_valuation.py - US total equity market cap
// (FRED NCBEILQ027S, USD Billions) divided by US GDP (FRED GDP, USD Billions),
// expressed as percentage. 7-bucket regime classifier + full FRED history
// percentile + quarterly series.
// ---------------------------------------------------------------------------
export interface BuffettIndicatorRegime {
  category: string;          // deep_value|undervalued|fair_value_low|fair_value_high|modestly_overvalued|significantly_overvalued|extreme_overvalued
  label: string;
  color: string;             // emerald|cyan|yellow|orange|red
}
export interface BuffettIndicatorLatest {
  buffett_pct:       number; // e.g. 218.14
  equity_mcap_usd_b: number; // e.g. 69511.6
  gdp_usd_b:         number; // e.g. 31865.7
}
export interface BuffettIndicatorHistorySummary {
  min: number;
  max: number;
  mean: number;
  median: number;
  min_date: string;
  max_date: string;
  data_points: number;
}
export interface BuffettIndicatorRegimeThreshold {
  min_pct: number;
  max_pct: number;
  category: string;
  label: string;
  color: string;
}
export interface BuffettIndicatorSeriesPoint {
  date: string;
  buffett_pct: number;
  equity_mcap_usd_b: number;
  gdp_usd_b: number;
}
export interface BuffettIndicatorResponse {
  as_of: string;
  latest: BuffettIndicatorLatest;
  regime: BuffettIndicatorRegime;
  percentile_rank: number;
  history_summary: BuffettIndicatorHistorySummary;
  regime_thresholds: BuffettIndicatorRegimeThreshold[];
  data_points: number;
  window_points: number;
  window_period: string;
  series: BuffettIndicatorSeriesPoint[];
  interpretation: string;
  methodology: string;
  error?: string;
}

// ---------- Equity Earnings Yield (Session 36) ----------

export interface EquityYieldLatest {
  yield_pct:           number; // e.g. 6.84 (real corporate profits / mcap * 100)
  pe_proxy:            number; // implicit trailing P/E = 100 / yield_pct (e.g. 14.6)
  equity_mcap_usd_b:   number; // NCBEILQ027S / 1000 (USD Billions)
  annualized_profits_b: number; // A053RC1Q027SBEA (USD Billions, SAAR)
}

export interface EquityYieldHistorySummary {
  min: number;
  max: number;
  mean: number;
  median: number;
  data_points: number;
  min_date: string;
  max_date: string;
}

export interface EquityYieldSeriesPoint {
  date: string;
  yield_pct: number;
  pe_proxy: number;
  equity_mcap_usd_b: number;
  annualized_profits_b: number;
}

export interface EquityYieldResponse {
  as_of: string;
  latest: EquityYieldLatest;
  regime: BuffettIndicatorRegime;  // reused — same shape (category/label/color)
  percentile_rank: number;
  history_summary: EquityYieldHistorySummary;
  regime_thresholds: BuffettIndicatorRegimeThreshold[];
  data_points: number;
  window_points: number;
  window_period: string;
  series: EquityYieldSeriesPoint[];
  interpretation: string;
  methodology: string;
  error?: string;
}

// ---------------------------------------------------------------------------
// Tobin's Q (Session 37) — US nonfinancial equity mcap / corporate net worth.
// Replaces retired NCBINDFUNDRESEQ027S with BOGZ1LM102090005Q.
// ---------------------------------------------------------------------------
export interface TobinQLatest {
  q_value:           number; // e.g. 1.82
  equity_mcap_usd_b: number; // e.g. 69511.6
  net_worth_usd_b:   number; // e.g. 38219.0
}
export interface TobinQRegimeThreshold {
  min_q:   number;
  max_q:   number; // may be Infinity
  category: string;
  label:   string;
  color:   string;
}
export interface TobinQSeriesPoint {
  date:              string;
  q_value:           number;
  equity_mcap_usd_b: number;
  net_worth_usd_b:   number;
}
export interface TobinQResponse {
  as_of: string;
  latest: TobinQLatest;
  regime: BuffettIndicatorRegime;
  percentile_rank: number;
  history_summary: {
    min: number; max: number; mean: number; median: number;
    min_date: string; max_date: string; data_points: number;
  };
  regime_thresholds: TobinQRegimeThreshold[];
  data_points: number; window_points: number; window_period: string;
  series: TobinQSeriesPoint[];
  interpretation: string;
  methodology: string;
  error?: string;
}

// ---------------------------------------------------------------------------
// Shiller CAPE (Session 37) — 5y (20-quarter) trailing earnings proxy.
// FRED SP500 starts 2016-07, so canonical 10y Shiller can only be computed
// from 2026Q3 onwards. 5y proxy is clearly labeled.
// ---------------------------------------------------------------------------
export interface ShillerCapeLatest {
  cape_proxy:                 number; // e.g. 16.6
  sp500_close:                number; // e.g. 6528.5
  trailing_5y_real_earnings_b: number; // e.g. 3929.3
}
export interface ShillerCapeRegimeThreshold {
  min_cape: number;
  max_cape: number;
  category: string;
  label:   string;
  color:   string;
}
export interface ShillerCapeSeriesPoint {
  date:                        string;
  cape_proxy:                  number;
  sp500_close:                 number;
  trailing_5y_real_earnings_b: number;
}
export interface ShillerCapeResponse {
  as_of: string;
  latest: ShillerCapeLatest;
  regime: BuffettIndicatorRegime;
  percentile_rank: number;
  history_summary: {
    min: number; max: number; mean: number; median: number;
    min_date: string; max_date: string; data_points: number;
  };
  regime_thresholds: ShillerCapeRegimeThreshold[];
  data_points: number; window_points: number; window_period: string;
  series: ShillerCapeSeriesPoint[];
  interpretation: string;
  methodology: string;
  is_proxy?:     boolean;
  proxy_reason?: string;
  error?: string;
}

// ---------------------------------------------------------------------------
// Trailing P/E (Session 37) — SP500 / 4-quarter trailing real earnings.
// Date-alignment fix in compute_trailing_pe: quarter-start normalization
// (was returning 0 joined rows due to +1 day offset).
// ---------------------------------------------------------------------------
export interface TrailingPELatest {
  pe_proxy:                 number; // e.g. 14.8
  sp500_close:              number;
  trailing_4q_real_earnings_b: number;
}
export interface TrailingPERegimeThreshold {
  min_pe: number;
  max_pe: number;
  category: string;
  label:   string;
  color:   string;
}
export interface TrailingPESeriesPoint {
  date:                       string;
  pe_proxy:                   number;
  sp500_close:                number;
  trailing_4q_real_earnings_b: number;
}
export interface TrailingPEResponse {
  as_of: string;
  latest: TrailingPELatest;
  regime: BuffettIndicatorRegime;
  percentile_rank: number;
  history_summary: {
    min: number; max: number; mean: number; median: number;
    min_date: string; max_date: string; data_points: number;
  };
  regime_thresholds: TrailingPERegimeThreshold[];
  data_points: number; window_points: number; window_period: string;
  series: TrailingPESeriesPoint[];
  interpretation: string;
  methodology: string;
  error?: string;
}

// ---------------------------------------------------------------------------
// Cycle Macro Context (Phase 10B) — works for any symbol, not BTC-only.
// Mirrors the BTC macro overlay shape from Phase 8 (CPI, FEDFUNDS, DXY_FRED
// via FRED + regime verdict + correlations + shared monthly timeseries) but
// uses the chosen asset's own price series instead of being hardcoded to BTC.
// ---------------------------------------------------------------------------
export interface CycleMacroContextResponse {
  symbol: string;
  as_of: string;
  data_points: number;
  price_latest: number;
  macros: BTCMacrosBlockLike;
  regime: BTCMacroRegime;
  correlations: {
    btc_vs_cpi:      BTCMacroCorrelationTriple;
    btc_vs_fedfunds: BTCMacroCorrelationTriple;
    btc_vs_dxy:      BTCMacroCorrelationTriple;
  };
  timeseries: {
    price:       BTCMacroTimeseriesPoint[];
    cpi_level:   BTCMacroTimeseriesPoint[];
    cpi_yoy_pct: BTCMacroTimeseriesPoint[];
    fedfunds:    BTCMacroTimeseriesPoint[];
    dxy:         BTCMacroTimeseriesPoint[];
    common_index: string[];
  };
  warning?: string;
  symbol_requested?: string;
  symbol_resolved?: string;
}
type BTCMacrosBlockLike = NonNullable<BTCMacroContextResponse['macros']>;

// Cycle closes (Phase 10D) — downsampled real close prices for ribbon overlay
export interface CycleClosesResponse {
  symbol: string;
  period: string;
  freq: string;
  data_points: number;
  start_date: string | null;
  end_date: string | null;
  dates: string[];
  closes: (number | null)[];
  symbol_requested?: string;
  symbol_resolved?: string;
}

// ---------------------------------------------------------------------------
// BTC Cycles & on-chain types
// ---------------------------------------------------------------------------

export interface BTCDominanceHistoryPoint {
  date: string;
  value: number | null;
}

export interface BTCDominanceStatBlock {
  current: number | null;
  min: number | null;
  max: number | null;
  avg: number | null;
  min_date: string | null;
  max_date: string | null;
  current_date: string | null;
}

export interface BTCDominanceHistoryResponse {
  period: string;
  days: number;
  data_points: number;
  start_date: string;
  end_date: string;
  top_n: number;
  coins_used: string[];
  total_proxy_mcap_usd_latest: number;
  coverage_pct_estimate: number;
  coverage_note: string;
  series: {
    btc_dominance:    BTCDominanceHistoryPoint[];
    eth_dominance:    BTCDominanceHistoryPoint[];
    stablecoin_share: BTCDominanceHistoryPoint[];
    alt_share:        BTCDominanceHistoryPoint[];
  };
  stats: {
    btc_dominance:    BTCDominanceStatBlock;
    eth_dominance:    BTCDominanceStatBlock;
    stablecoin_share: BTCDominanceStatBlock;
    alt_share:        BTCDominanceStatBlock;
  };
  interpretation: string;
  source: string;
}

export interface BTCDominanceResponse {
  source: 'cache' | 'live';
  updated_at: string;
  total_market_cap_usd: number;
  total_market_cap_display: string;
  total_volume_24h_usd: number;
  total_volume_24h_display: string;
  active_cryptocurrencies: number;
  btc_dominance_pct: number | null;
  eth_dominance_pct: number | null;
  stablecoin_dominance_pct: number | null;
  market_cap_percentage: Record<string, number>;
  interpretation: string;
}

export interface BTCOnchainSeriesPoint {
  date: string;
  value: number | null;
}

export interface BTCOnchainMetric {
  name: string;
  latest_value: number | null;
  latest_date: string | null;
  history: BTCOnchainSeriesPoint[];
  error?: string;
}

export interface BTCOnchainResponse {
  source: string;
  timespan: string;
  current_block_height: number | null;
  series: {
    'hash-rate': BTCOnchainMetric;
    'difficulty': BTCOnchainMetric;
    'miners-revenue': BTCOnchainMetric;
  };
  errors: Array<{ metric: string; error: string }>;
}

export interface BTCSentimentZone {
  zone: 'extreme_fear' | 'fear' | 'neutral' | 'greed' | 'extreme_greed';
  label: string;
  description: string;
}

export interface BTCSentimentAverages {
  '7d': number | null;
  '30d': number | null;
  '90d': number | null;
  '365d': number | null;
  zone_30d: BTCSentimentZone | null;
}

export interface BTCSentimentHistoryPoint {
  date: string;
  value: number;
  classification: string;
}

export interface BTCSentimentResponse {
  source: string;
  current_value: number;
  current_classification: string;
  current_zone: BTCSentimentZone;
  averages: BTCSentimentAverages;
  history: BTCSentimentHistoryPoint[];
  data_points: number;
  interpretation: string;
}

export interface BTCMayerMultiple {
  value: number | null;
  ma_200d: number | null;
  price: number | null;
  status:
    | 'bottom_buy'
    | 'fair'
    | 'expensive'
    | 'top_warning'
    | 'insufficient_data'
    | 'unknown';
  interpretation: string;
}

export interface BTC200WMA {
  ma_200w: number | null;
  price: number | null;
  distance_pct: number | null;
  weeks_of_data: number;
  status:
    | 'extreme_below'
    | 'below_floor'
    | 'normal'
    | 'above_typical'
    | 'extreme_above'
    | 'insufficient_data'
    | 'no_data';
  interpretation: string;
}

export interface BTCPiCycle {
  ma_111d: number | null;
  ma_350d: number | null;
  ma_350d_x2: number | null;
  top_proximity_pct: number | null;
  status:
    | 'far'
    | 'normal'
    | 'approach'
    | 'top_signal'
    | 'post_top'
    | 'insufficient_data'
    | 'unknown';
  interpretation: string;
}

export interface BTCDistanceExtremes {
  ath: number | null;
  ath_date: string | null;
  atl: number | null;
  atl_date: string | null;
  current_price: number | null;
  distance_from_ath_pct: number | null;
  distance_from_atl_pct: number | null;
}

export interface BTCVolatility {
  vol_30d: number | null;
  vol_90d: number | null;
  vol_365d: number | null;
  unit: string;
}

export interface BTCCyclePosition {
  last_halving_block: number;
  last_halving_date: string;
  current_block: number | null;
  next_halving_block: number;
  days_since_halving: number;
  days_to_next_halving_estimate: number;
  eta_source: 'block_based' | 'calendar_estimate';
  phase:
    | 'early_bull'
    | 'mid_bull'
    | 'late_bull_euphoria'
    | 'distribution_top'
    | 'bear_market'
    | 'accumulation'
    | 'approaching_next';
  phase_description: string;
  phase_detection?: 'multi_signal' | 'calendar_only' | 'calendar_only_no_history';
  drawdown_from_local_high_pct?: number | null;
  local_high_window_days?: number | null;
  vol_30d_annualised_pct?: number | null;
  interpretation: string;
}

export interface BTCRiskSummary {
  score: number | null;
  verdict: string;
  headline: string;
  components: {
    mayer_score: number | null;
    ma_200w_score: number | null;
    pi_cycle_score: number | null;
    phase_adjustment: number;
  };
}

export interface BTCCycleResponse {
  symbol: string;
  period: string;
  current_price_usd: number;
  data_points: number;
  start_date: string | null;
  end_date: string | null;
  mayer_multiple: BTCMayerMultiple;
  ma_200w: BTC200WMA;
  pi_cycle: BTCPiCycle;
  distance: BTCDistanceExtremes;
  volatility: BTCVolatility;
  cycle_position: BTCCyclePosition;
  risk_summary: BTCRiskSummary;
}
export default apiService;
