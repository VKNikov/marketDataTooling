/**
 * Centralised glossary + tooltip helpers.
 *
 * One source of truth for metric explanations and option descriptions so:
 *   1. Wording stays consistent across the app
 *   2. We can add new tooltips without duplicating copy
 *   3. Plain text is kept separate from JSX (tooltip components still use the
 *      <MetricInfo> JSX wrapper so we get consistent placement/anchor icon)
 *
 * Tone: concise, beginner-friendly but technically correct. Bias toward
 * "what it tells you + how to use it" rather than academic definitions.
 */

import { Info } from 'lucide-react';

// ---------------------------------------------------------------------------
// Metric explanations — one entry per metric we surface in the UI
// ---------------------------------------------------------------------------

export const METRIC_EXPLANATIONS = {
  // === Backtest metrics ===
  final_value:
    "Portfolio value at the end of the test window. Compare it to the initial capital to see how much you've grown (or lost).",

  total_return_pct:
    "Total percentage gain or loss over the test window, including reinvestment and net of transaction costs. Negative = lost money.",

  cagr_pct:
    "Compound Annual Growth Rate — the average yearly return if the portfolio grew at a steady pace. Useful for comparing investments of different durations. Bitcoin's long-term CAGR is ~50%; S&P 500 is ~10%.",

  sharpe_ratio:
    "Risk-adjusted return: how much excess return you got per unit of volatility. >1 is good, >2 is excellent, <0 means the risk-free asset beat you. Treat anything below 1 as 'not worth the headache' for the volatility taken.",

  sortino_ratio:
    "Like Sharpe but only penalises downside volatility. Better metric than Sharpe for strategies where upside swings are welcome (e.g. crypto). Higher is better; >1 is decent, >2 is great.",

  max_drawdown_pct:
    "Worst peak-to-trough drop during the window. Tells you 'if I had the worst timing, how badly could I have been hurt?' Crypto routinely hits -50% to -80%. Critical for understanding psychological pain.",

  volatility_pct:
    "Annualised standard deviation of returns. Higher = bigger price swings. BTC regularly runs 50-80%; broad equity ETFs like SPY sit around 15-20%. Used as the denominator in Sharpe.",

  n_rebalances:
    "How many times the portfolio was rebalanced back to target weights during the test. Higher rebalance counts mean more transaction fees but tighter weight discipline.",

  transaction_cost_pct:
    "Cost charged per rebalance, expressed as a fraction of traded volume (e.g. 0.001 = 10 bps = 0.1%). A 60/40 monthly rebalance with 10 bps fees over 5 years can eat 1-3% of your final value.",

  risk_free_rate:
    "Return of a 'risk-free' asset (e.g. 3-month T-bills). Used to compute Sharpe/Sortino. Anything above this is your 'excess' return for taking risk. Typical 2024-2025 values: 4-5%.",

  alpha_return_pct:
    "How much MORE (or less) you made vs the benchmark, in percentage points. Positive alpha = you beat the benchmark after risk adjustment. 5pp alpha over 5 years is genuinely hard to sustain.",

  alpha_sharpe:
    "Sharpe ratio of your portfolio minus Sharpe ratio of the benchmark. Positive = better risk-adjusted returns. Don't trust a single high number; verify with multiple rolling windows.",

  drawdown_difference_pct:
    "Your max drawdown minus the benchmark's max drawdown. Negative = you had a milder crash. This is often the most useful single number for evaluating a portfolio's defensive properties.",

  // === DCA metrics ===
  average_cost:
    "Effective per-unit price you paid across all DCA purchases — your break-even cost. If the current price is above this, you're in profit (ignoring fees).",

  total_invested:
    "Sum of all DCA purchases over the period. Not the same as current value — that's the actual worth of your holdings.",

  total_units:
    "Total amount of the asset you've accumulated. With DCA this naturally smooths out — you buy more units when prices are low.",

  data_points:
    "Number of daily price observations in the test window. Longer windows with more data give more reliable statistics.",

  first_purchase_date:
    "First DCA buy executed. If you set a custom start date that lands on a weekend/holiday, the first buy happens on the next available trading day.",

  last_purchase_date:
    "Last DCA buy executed. The window may extend further (for drawdown tracking) but purchases stop here based on your frequency.",

  // === General options ===
  rebalance_frequency: {
    none:
      "Buy & hold — set weights once and let them drift. Minimises fees but means winners take an ever-larger share of your portfolio.",
    monthly:
      "Reset to target weights on the first trading day of every month. Common default — captures most of the diversification benefit without over-trading.",
    quarterly:
      "Reset every 3 months. Lower fees than monthly, almost as much diversification benefit. The sweet spot for most retail investors.",
  },

  initial_capital:
    "Starting dollar amount at t=0. The simulator scales all results linearly, so $10k and $100k produce identical percentages — only the absolute numbers change.",

  benchmark:
    "Reference asset to compare against (default SPY = S&P 500). Pick something that represents 'what you'd do if you didn't try' — usually a broad equity index for traditional portfolios, BTC for crypto-heavy portfolios.",

  period:
    "Lookback window for the backtest. Longer windows include more market regimes (bull, bear, sideways) but BTC only has ~12 years of clean data, so MAX ≈ 10y for most assets.",

  weights:
    "Target allocation as fractions of total capital. Must sum to 100%. The simulator enforces this before running.",

  // === Overview tab — Risk metrics ===
  volatility:
    "Annualised standard deviation of daily returns. Higher = bigger price swings. BTC routinely 50–80%; broad equity ETFs like SPY 15–20%. Tells you how 'bumpy the ride is' — not the direction, just the amplitude.",

  calmar_ratio:
    "CAGR divided by max drawdown. Measures return-per-pain: how much annual growth you got per unit of worst-case loss. >1 is decent, >3 is excellent. Especially useful for strategies with long flat periods and occasional crashes.",

  var_95_pct:
    "Value-at-Risk at 95% confidence: the worst daily loss you'd expect on a 'bad' day, 5% of the time. VaR 95 = -3% means there's a 5% chance of losing more than 3% in a single day. Says nothing about HOW MUCH worse the worst 5% actually get (that's CVaR).",

  var_99_pct:
    "Value-at-Risk at 99% confidence: the worst daily loss you'd expect 1% of the time. More conservative than VaR 95 — useful for sizing positions or margin requirements. Tighter threshold means a bigger shock needs to occur to breach it.",

  cvar_95:
    "Conditional VaR (aka Expected Shortfall) at 95%: the AVERAGE loss on the worst 5% of days. Unlike VaR which only gives a threshold, CVaR tells you 'when things go bad, HOW bad on average'. Always worse (more negative) than VaR 95. The gold standard for tail-risk reporting.",

  // === Macro tab — FRED series & yield curve ===
  yield_2y:
    "2-Year US Treasury yield — the market's expectation of Fed policy over the next 2 years. Spikes when the Fed is expected to hike; drops fast when recession fears hit (flight to safety). Closely watched as a leading recession indicator.",

  yield_10y:
    "10-Year US Treasury yield — the long-term risk-free rate that drives mortgage rates, corporate borrowing costs, and DCF valuations. Reflects growth + inflation expectations over a decade. Often called 'the most important number in finance'.",

  yield_spread:
    "10Y minus 2Y yield (in basis points = hundredths of a percent). A positive spread is normal; it means investors demand MORE yield for locking money up longer. The steepness is a rough proxy for how much growth the market expects.",

  yield_curve_inversion:
    "When short-term yields are HIGHER than long-term yields — the spread goes negative. Historically, an inversion has preceded every US recession since 1955, with a 6–24 month lead time. The market is signalling that it expects the Fed to cut rates soon (because the economy is weakening). The bond market has NEVER been wrong about a recession in the post-war era.",

  inversion_days:
    "How many of the last 6 months (~130 trading days) the yield curve has been inverted. Single brief inversion = noise; persistent inversion for weeks or months = much stronger recession signal. Watch the 2Y/10Y spread daily once it's near zero.",

  recession_signal:
    "Rule of thumb: yield curve inversion has preceded every US recession since the 1950s with 6–24 month lead time. NOT a market-timing tool — the inversion can stay for 12+ months before recession starts. Also: 2022's brief inversion was 'shallow and short' which some interpret as a weaker signal.",

  fed_funds_rate:
    "The interest rate the Federal Reserve charges banks for overnight lending. The Fed's main policy lever. When it rises, money gets more expensive (good for the dollar, bad for risk assets). When it falls, the opposite. Watch Fed meetings (8 per year) for changes.",

  cpi:
    "Consumer Price Index — the most-watched US inflation gauge. Tracks prices of a basket of goods (food, housing, transport, etc). Annualised change >3% = hot inflation; <1% = worrying deflation; 2% is the Fed's sweet spot.",

  pce:
    "Personal Consumption Expenditures price index — the Fed's PREFERRED inflation gauge (over CPI). Tends to run lower than CPI because it adjusts for substitution (you buy chicken when beef gets expensive). The 2% target uses PCE, not CPI.",

  gdp:
    "Gross Domestic Product — total value of goods and services produced. The headline number for whether the economy is growing or shrinking. Quarterly release; YoY growth of 2–3% is healthy; two consecutive negative quarters = technical recession (though the NBER has the final word).",

  unemployment:
    "Percentage of the labour force actively looking for work but jobless. Low (3–4%) = tight labour market = wage pressure = inflationary. High (6%+) = slack labour market = Fed can cut rates. The Sahm Rule: when the 3-month moving average rises 0.5pp above its 12-month low, recession has typically already started.",

  m2_money_supply:
    "M2 = cash + checking + savings + small CDs. Tracks the total dollars sloshing around the economy. Rapid M2 growth (like 2020–2021) tends to fuel inflation 6–18 months later. Contraction (like 2022–2023) is a powerful deflationary force.",

  real_yield:
    "Treasury yield minus expected inflation. Represents the ACTUAL return you keep after prices rise. Positive real yield = you get richer in real terms; negative = you're losing purchasing power even with the bond 'paying you'. Currently the most important number for crypto/gold valuations.",

  macro_indicator_summary:
    "Statistical summary (current, 1y change, percentile vs 5y history) for any FRED series. Percentile >80 = historically high; <20 = historically low. Useful for spotting regime shifts — e.g. CPI percentile dropping from 95 to 40 in 6 months means inflation is rapidly normalising.",

  dxy_usd_index:
    "Trade-Weighted US Dollar Index — measures the dollar's strength against a basket of major trading partners (EUR, JPY, GBP, CAD, SEK, CHF). Strong dollar = headwind for crypto, commodities, and emerging markets (everything priced in USD gets more expensive). Weak dollar = tailwind. Watch for DXY breaking out of a multi-year range as a regime-shift signal.",

  // === Portfolio Optimizer (Mean-Variance) ===
  expected_return:
    "Annualised expected return of the optimised portfolio, based on historical mean returns. NOT a forecast — it's just the average the optimiser assumes will continue. Past performance ≠ future returns, but with 5+ years of data it gives a reasonable working number.",

  diversification:
    "Score from 0 to 1: how well-spread your risk is across assets vs concentrated in one. 1 = perfectly diversified (each asset contributes equal risk); 0 = all risk in one position. Above 0.8 is excellent; below 0.4 means one asset is dominating your risk profile and you're not actually getting the diversification benefit you think.",

  risk_contribution:
    "What percentage of total portfolio volatility comes from each asset. Often very different from weight: a 10% position in a high-vol asset can contribute 35% of risk. The risk-parity approach equalises RISK CONTRIBUTION rather than weights — a more robust diversification strategy.",

  marginal_contribution:
    "How much total portfolio volatility changes if you add 1% more to this asset (and subtract from others). Positive = adds risk; negative = actually REDUCES risk (rare; usually happens with negatively-correlated assets). Useful for stress-testing 'should I add more of X?' decisions.",

  efficient_frontier:
    "The set of optimal portfolios that give the highest expected return for each level of risk (or lowest risk for each level of return). Anything below/right of the curve is dominated — you can get the same return with less risk by moving onto the frontier itself. Plot shows thousands of random portfolios + the curve as the upper boundary.",

  max_sharpe_portfolio:
    "The single point on the efficient frontier with the highest Sharpe ratio — i.e. the best risk-adjusted return. Often called the 'tangency portfolio'. If you have to pick one allocation and never touch it, this is usually the answer. Can be highly concentrated though — check the actual weights before committing.",

  min_volatility_portfolio:
    "The leftmost point of the efficient frontier — the lowest-risk portfolio that achieves any reasonable return. NOT the same as 'all cash' — it uses the correlations between assets to reduce risk below the weighted average. Often heavily concentrated in bonds/low-vol assets.",

  equal_weight_portfolio:
    "Naive benchmark: 1/N in each asset. Markowitz-style optimisers routinely beat this in backtests, BUT only after the fact — out-of-sample, equal-weight often wins because it's robust to estimation errors in expected returns. Use as a sanity check: if your optimiser can't beat equal-weight reliably, it's probably overfitting.",

  optimize_mode: {
    max_sharpe:
      "Maximise risk-adjusted return (Sharpe ratio). The classic Markowitz answer — best return per unit of risk. Best for: long-term investors with no specific return target.",
    min_volatility:
      "Minimise portfolio volatility regardless of return. Best for: capital preservation, near-retirees, anyone who can't stomach -50% drawdowns. May sacrifice a lot of upside.",
    target_return:
      "Hit a specific annualised return target with minimum risk. Useful for: pension funds, endowment models, anyone with a return hurdle. If your target is impossible, the optimiser returns the closest achievable portfolio.",
    target_risk:
      "Hit a specific volatility target with maximum expected return. Useful for: risk-budgeting strategies, leveraged portfolios where vol = implicit leverage, target-date funds.",
    efficient_frontier:
      "Compute the entire frontier — the curve of optimal portfolios across all risk levels. Heavier calculation but lets you visually pick where on the risk/return tradeoff you want to sit.",
  },

  risk_free_rate_portfolio:
    "Same as backtest — return of a 'risk-free' asset (3-month T-bills). Used as the baseline for Sharpe calculation. Affects both the optimiser's choice of optimal weights and how it ranks portfolios. Default 2% is a reasonable 2024-2025 estimate; raise to 4-5% if you believe short rates stay elevated.",

  current_selection_portfolio:
    "The portfolio the optimiser produced for your chosen mode (max Sharpe, min vol, target return, etc.). Compare it to the three benchmarks above (Max Sharpe / Min Vol / Equal Weight) to see if your custom constraints moved you off the optimal path. If Current Selection underperforms Max Sharpe significantly, your constraints are costing you return.",

  // === Compare tab — Asset comparison table ===
  latest_price:
    "Most recent closing price for the asset. Compare across assets to see relative valuations. NOT a forecast — just yesterday's close. Pair with volatility to gauge how much that price typically moves around.",

  var_95_daily:
    "Daily Value-at-Risk at 95% confidence: the worst single-day loss you'd expect 5% of the time. If a row shows -3%, that means 'roughly 1 trading day in 20, this asset drops more than 3% in a single session'. Useful for sizing positions: never risk more on one trade than you can stomach losing in a worst-case day.",

  correlation_coefficient:
    "Pearson correlation between two assets' daily returns, ranging from -1 to +1. +1 = move in perfect lockstep (no diversification benefit); -1 = mirror opposites (rare, ideal hedge); 0 = independent. Diversification works by combining assets with LOW or NEGATIVE correlation. Note: correlations are unstable — they spike to +1 in crashes when you need diversification most.",

  correlation_matrix:
    "Heatmap of pairwise correlations. Read down/across the diagonal: each cell shows how closely two assets move together. Cooler colours (blue) = better for diversification; warmer colours (red) = assets moving together. A good portfolio has lots of blue and green cells, few red ones. The matrix uses DAILY returns, which is the right horizon for short-term trading but overstates diversification for long-term holders.",

  high_correlation_pair:
    "Assets with correlation > 0.7 — they essentially move as one. Owning both gives you almost no diversification; you might as well pick one and own more of it. Common offenders: BTC/ETH (0.7+), all major tech stocks (>0.8), all S&P 500 sectors during stress (>0.9).",

  low_correlation_pair:
    "Assets with correlation < 0.3 — the diversification workhorses. Adding one to a portfolio of the other reduces total risk more than its weight would suggest. Best long-term hedges against equities: gold (GLD), Treasuries (TLT), and uncorrelated strategies. Crypto pairs can also be uncorrelated to each other across different narratives (BTC vs alt-coin utility tokens).",

  average_correlation:
    "Mean correlation across all asset pairs in the universe. Higher = assets move more together on average. For a diversified portfolio, aim for <0.5. For a portfolio that should weather different market regimes, target <0.3. Watch this metric over time — correlations rise in crises (the 'diversification fails when you need it most' effect).",

  // === Macro indicator summaries ===
  macro_change_pill:
    "Period change pill (1M / 3M / 1Y) showing absolute and percentage change. Green = rose; red = fell. Useful for spotting momentum — e.g. CPI 1Y change of -2.3% means inflation has dropped 2.3 percentage points over the past year (rapid normalisation). Compare pills across periods to see acceleration/deceleration trends.",

  // === Global controls (always visible) ===
  global_asset_selector:
    "The asset whose metrics drive the Overview tab. Pick a single asset here; the Compare tab uses the multi-select universe instead. Crypto assets trade 24/7; traditional ETFs (SPY, QQQ, GLD) trade only on US market hours, so their data has gaps overnight and on weekends.",

  global_period_selector: {
    '1mo': "1 month — captures very recent volatility and momentum. Sharpe ratios over 1 month are essentially noise. Useful for: short-term traders, recent news impact.",
    '3mo': "3 months — first quarter of analysis. A regime shift becomes visible here. Used by many short-term hedge funds as their reporting horizon.",
    '6mo': "6 months — half a year. Smooths out most single-event shocks. Good for: medium-term tactical positioning, recent trend strength.",
    '1y':  "1 year — captures a full market cycle for most assets. Standard horizon for retail investors checking their performance. 1Y Sharpe is reasonably reliable.",
    '2y':  "2 years — captures both bull and bear phases for most assets. Default here. Balances recency vs statistical reliability.",
    '5y':  "5 years — smooths out short-term noise significantly. Good for: long-term trend analysis, regime comparisons. Sharpe over 5y is highly reliable.",
  },
} as const;

// ---------------------------------------------------------------------------
// JSX helper — renders an info icon with a tooltip using react-tooltip
// ---------------------------------------------------------------------------

interface MetricInfoProps {
  metric: keyof typeof METRIC_EXPLANATIONS | string;
  /** Override tooltip text. If omitted, the lookup table is used. */
  text?: string;
  /** Optional anchor label (e.g. inline next to "CAGR"). Defaults to info icon. */
  label?: string;
  /** Anchor id suffix — pass a unique suffix when the same metric appears multiple times on a page */
  idSuffix?: string;
}

export function MetricInfo({ metric, text, label, idSuffix: _idSuffix = '' }: MetricInfoProps) {
  const tooltipText = text ?? (METRIC_EXPLANATIONS as any)[metric] ?? '';
  return (
    <span className="inline-flex items-center gap-1 align-middle">
      {label && <span>{label}</span>}
      <span
        data-tooltip-id="app-metric-tooltip"
        data-tooltip-content={tooltipText}
        className="inline-flex items-center justify-center w-3.5 h-3.5 rounded-full text-slate-500 hover:text-slate-300 cursor-help transition-colors"
        aria-label={`More info about ${metric}`}
      >
        <Info className="w-3 h-3" />
      </span>
    </span>
  );
}
