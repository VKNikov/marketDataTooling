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
};

export default apiService;
