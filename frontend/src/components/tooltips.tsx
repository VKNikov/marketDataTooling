/*
*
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

  rolling_correlation:
    "Pearson ρ between two assets' daily returns, computed over a sliding window (default 30 days). Plots the correlation as a time series so you can see when two assets decouple (ρ→0, good for diversification) or suddenly move together (ρ→+1, classic risk-on/off shift). Watch for sign changes (regime changes) — they often mark market turning points. Use the window selector: short windows (30d) catch regime shifts early but are noisy; long windows (180d) smooth noise but lag real shifts by months.",

  risk_parity:
    "Risk parity allocates capital so that each asset contributes the SAME fraction of total portfolio risk (1/N). The naive alternative (1/N dollar weights) gives the same money to a low-vol and a high-vol asset — so the high-vol asset dominates the total risk of the portfolio. Risk parity fixes this by weight ∝ 1/σ (inverse-vol, the simple form) or by iterative optimisation (ERC) where each asset's risk contribution is forced to ≈ 1/N. The ERC-full method also accounts for correlation: if two assets tend to crash together, each gets less weight than its raw vol would suggest, since their risks overlap.",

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
  
  // === BTC Cycles tab (Step 2 MVP) ===
  fear_greed_today:
    "Today's Fear & Greed Index value (0 = Extreme Fear, 100 = Extreme Greed). Daily snapshot from alternative.me — historically, sustained Extreme Fear (under 25) is a strong buy zone, while sustained Extreme Greed (above 75) is a strong sell signal.",

  fear_greed_30d:
    "30-day rolling average of the Fear & Greed Index. Smooths out daily noise. Useful for seeing whether we're in a sustained fear regime (typically a slow-burn buying window) or sustained greed (often late-cycle).",

  fear_greed_history:
    "Daily Fear & Greed values plotted over the last 6 months. Helps spot regime shifts: a move from Fear to Greed over weeks often coincides with strong rallies; a rapid drop from Greed to Fear often precedes corrections.",

  btc_risk_summary:
    "Synthesised 0–100 risk score that combines Mayer Multiple, 200-week MA distance, Pi Cycle proximity and a small phase adjustment. 0 = deep value, 100 = euphoria. It's a heuristic, not a guarantee — use it as one signal among many.",

  btc_cycle_phase:
    "Where we are in Bitcoin's roughly 4-year halving cycle. Early Bull (0–365 days post-halving) has historically been a recovery phase; Late Bull / Euphoria (730–1095 days) has historically been where cycle tops form; Bear Market (1095–1460 days) is the drawdown window.",

  btc_cycle_progress:
    "Percentage of the ~4-year cycle completed since the last halving. Computed live using the block height from mempool.space — when you reach the 100% mark, you're roughly at the next halving (~Apr 2028).",

  btc_risk_components:
    "The four ingredients of the cycle risk score. Mayer Multiple (price vs 200d MA), 200-week MA (long-term floor), Pi Cycle (short MA vs 2× long MA — historical top signal), and a small phase adjustment based on days-since-halving. Each is scored 0–100 then averaged.",

  // === BTC Cycles tab — Cycle Risk (Step 3) ===
  btc_risk_overview:
    "Six indicators in one panel: Mayer Multiple (short-term), 200-week MA (long-term floor), Pi Cycle Top proximity (historical top signal), distance from all-time-high, all-time-low, and three windows of realised volatility. Together they show whether BTC is cheap, expensive, or somewhere in between — without needing a paid Glassnode subscription.",

  mayer_multiple:
    "Mayer Multiple = BTC price divided by its 200-day moving average. A classic short-term cycle indicator. < 0.8 is historically deep value (buy zone), 0.8–1.5 is mid-cycle, 1.5–2.4 is euphoric, > 2.4 has previously marked cycle tops. Best used with other signals — it can stay overbought for months.",

  ma_200w:
    "The 200-week moving average — Bitcoin’s ‘floor’. Computed by resampling daily closes to weekly, then taking a 200-week rolling average. BTC has tested this level only a handful of times since 2013 — each was a multi-year bottom. Distance > 0 = trading above the floor; < 0 = trading below (rare, often a strong buy signal).",

  pi_cycle_top:
    "Pi Cycle Top: when the 111-day moving average crosses above 2× the 350-day moving average, it has historically marked the 1–2 week top of a Bitcoin bull cycle (2013, 2017, 2021). ‘Proximity’ measures how close 111DMA is to the 2×350DMA level — small values mean the cross is imminent or has just happened.",

  distance_from_ath:
    "How far below the all-time-high BTC currently trades, expressed as a percentage (negative). Useful context: BTC often bottoms 50–85% below ATH. This number alone isn’t a buy or sell signal — but extreme drawdowns (>70%) typically correspond with cycle bottoms.",

  distance_from_atl:
    "How far above the all-time-low BTC trades, as a percentage (positive). Helps frame where we are in the multi-year range. Gains of 100×–1000× from ATL are common over a full Bitcoin cycle, but mid-cycle corrections are 50%+ from local highs.",

  realized_volatility:
    "Annualised standard deviation of daily BTC returns, computed over three rolling windows. 30d captures the current regime (panics and rallies), 90d smooths out single-event shocks, 365d reflects the longer cycle. Reading: if 30d is high while 365d is steady, the current regime is unusually volatile.",
// === BTC Cycles tab — Network & Dominance (Step 4) ===
  network_health_overview:
    "Bitcoin’s on-chain network health, sourced free from blockchain.com. Hash rate (security), difficulty (mining competition), and miner revenue (sell pressure proxy). Together they tell you whether miners are confident (rising hash) or capitulating (falling hash).",

  hash_rate:
    "Estimated total hash power securing the Bitcoin network, in TH/s (tera-hashes per second). Multiplied by 1 million gives EH/s. Rising hash rate = more miners competing = stronger network security. Sharp drops often coincide with miner capitulation (price below mining cost).",

  difficulty:
    "How hard it is to mine a new Bitcoin block. Auto-adjusts every ~2,016 blocks (~2 weeks) so blocks come in every 10 min on average. Halvings cut block rewards in half, then difficulty rises to compensate. Big upward jumps reflect more hash power joining the network.",

  miners_revenue:
    "Daily USD revenue to all Bitcoin miners combined — block subsidy (currently 3.125 BTC per block × 144 blocks/day = 450 BTC) plus transaction fees. Spikes often coincide with bull runs (high fees from on-chain demand). Persistent drops can signal miner stress.",

  market_dominance_overview:
    "Bitcoin’s share of the total cryptocurrency market cap, plus a breakdown of major altcoins and stablecoins. From CoinGecko’s free /global snapshot (cached 30 min). Useful for spotting regime changes: rising BTC dom = risk-off (capital rotating into Bitcoin), falling = alt-season.",

  btc_dominance:
    "Bitcoin’s percentage share of the total crypto market cap. Historically moves in cycles: rises during bear markets (capital flees to BTC), falls during alt-seasons (capital rotates to alts). Currently 55–60% is mid-cycle territory; below 40% has marked prior cycle tops.",

  eth_dominance:
    "Ethereum’s share of total crypto market cap. Ethereum is the second-largest crypto asset and tends to lead ‘smart contract platform’ narrative. ETH dominance typically rises during DeFi/NFT cycles and falls when alternative L1s (Solana, etc.) gain narrative share.",

  stablecoin_dominance:
    "Combined USDT + USDC (and other major stablecoins) market-cap share. Rising stablecoin dominance = ‘dry powder’ waiting on the sidelines — historically a bullish forward signal, since stablecoins are the on-ramp for new crypto purchases.",

  total_market_cap:
    "Sum of market caps of all cryptocurrencies. A clean measure of how much capital is parked in crypto overall. Used as the denominator for all dominance percentages.",

  altcoin_breakdown:
    "The top 10 altcoins by market-cap share (excluding BTC, ETH and stablecoins). Lets you see which specific projects are capturing market share. Useful for spotting rotations into specific narratives (e.g., AI tokens, RWA, L2s).",

  btc_dominance_history:
    "Daily BTC / ETH / stablecoin / alts dominance series, derived from yfinance price history × current circulating supply (single CoinGecko /coins/markets call, cached 24h). Four lines stacked so you can visually compare shifts: orange = BTC, blue = ETH, green = stablecoins, dashed-slate = alts. Top‑N defaults to 20 (~92% coverage). Use this to spot dominancy fractal levels — recurring support/resistance zones where dominance turns — and to time alt-season rotations (BTC.D falling while ETH.D / alts rise). Absolute % differs from CoinMarketCap because the proxy sums top‑20 market caps rather than all 8000+ micro‑caps, but trends and key levels are accurate.",

  // === Phase 10: Multi-Asset Cycles ===
  cycles_overview:
    "Multi-asset Cycle Analyzer — applies cycle-phase mapping, DTW pattern matching, and FFT-based dominant-cycle detection to any yfinance-supported ticker (BTC, SPY, GC=F, TLT, QQQ, IWM, ETH-USD). For BTC-specific deep dives (onchain, halving position, dominance, fear & greed), use the dedicated 'BTC Cycles' tab.",

  cycles_asset:
    "Pick a pre-defined asset (BTC-USD, ^GSPC, GC=F, QQQ, IWM, TLT, ETH-USD, SPY) or select 'Custom' to type a free-form yfinance ticker. Common aliases are normalised: 'BTC' → 'BTC-USD', 'SPX' → '^GSPC', 'GOLD' → 'GC=F'. Custom tickers work for any yfinance-supported symbol — historical depth depends on what Yahoo has for that ticker.",

  cycles_period:
    "How much price history to use. 2y / 5y / 10y / 20y / max. Longer windows give more cycle statistics but the DTW pattern search slows down (3000-7000 candidates scanned). For presidential-cycle analysis 10y is a sensible default (covers ≥2 full 4-year cycles).",

  cycles_presidential_overlay:
    "Maps each trading day of the chosen ticker to a 1-4 Presidential cycle year using election/inauguration dates from 1928 onward (Year 1 = post-election, Year 4 = election year). The four KPI tiles show avg return / vol / max DD per cycle year across the available history; the line chart shows a quarterly-compounded ribbon of those averages so you can see the 'shape' of an average cycle. Event-coloured zones underneath indicate which calendar year each bar belongs to, and dashed vertical lines mark election / inauguration days. For US equity indexes (^GSPC, SPY, QQQ, IWM, DJI) the per-cycle-year stats apply cleanly; for crypto/commodities the shading is still a useful visual anchor but the historical averages over 4-year cycles are less meaningful.",

  cycles_phase_ribbon:
    "Quarterly-compounded price ribbon built from each cycle-year's average annual return. Visualises the 'shape' of an average Presidential cycle: a Year 3 (pre-election) with high avg return grows faster than a Year 2 (mid-term) with low/negative avg return. Compare the current cycle's price against this ribbon to spot whether the asset is tracking its historical year-on-year pattern or diverging.",

  cycles_pattern_finder:
    "DTW-based fractal search. Pick a template window (start, end dates) — the backend slides a same-length window across the symbol's full history, z-scores both, ranks candidates by Pearson correlation (cheap), then DTW-re-scores the top 250. Returns the top N matches with their forward-30d return so you can see what the market typically did after a similar pattern. Useful for answering 'the last time it looked like this, what happened next?'. Distance 0 = identical; < 0.5 = strong match; > 3.0 = weak.",

  cycles_pattern_search_period:
    "How far back the search scans. 5y/10y/20y/max. Longer windows improve statistical significance of 'after this pattern, X usually happens' but slow the search (each candidate gets a DTW pass). 10y is a balanced default. max uses everything yfinance has (BTC since 2014, S&P since 1928).",

  cycles_pattern_distance:
    "Distance metric. 'DTW' (default) is Dynamic Time Warping — flexible to time distortions (a slow 90-day pattern aligns to a fast 90-day pattern correctly). 'Pearson' is fast but strict — only finds windows that move at the same tempo. Use Pearson for an exploratory pass over a long window; use DTW for final ranking.",

  cycles_dominant:
    "FFT-based spectral decomposition of log-prices on the chosen ticker. Returns up to 8 dominant cycle periods (in trading days) plus share of total cycle power. Background-coloured bars group cycles into named buckets: lunar (≤35 d), annual seasonal, Kitchin (1000 d / 3.3 yr), halving/Presidential (1461 d), Juglar (2300 d / 9.2 yr). The Phase 10D polish replaces the original 5-tap boxcar PSD smoother with a Gaussian kernel (default σ=2, 17-tap width) — Gaussian side-lobes vanish monotonically, so peak identification no longer suffers from rectangular-kernel spectral leakage. The 'Power spectrum' line chart overlays raw and σ-smoothed curves so you can see the isolation effect. Note: with only 5–10 years of data the FFT resolution may still mis-tag near-periods (e.g. 1217 d flagged instead of true 1460 d halving because of bin-alignment) — that's a fundamental N×d-f limit, not a smoothing artefact.",

  cycles_cross_correlation:
    "Pairwise N x N correlation matrix across the 8-asset universe (BTC-USD, ETH-USD, ^GSPC, SPY, QQQ, IWM, GC=F, TLT) computed by default on DAILY LOG RETURNS over a 2y window. The matrix uses log returns rather than raw prices because that's the standard input for portfolio-risk analysis (Markowitz / Black-Litterman expected covariance). The colour scale runs red (negative co-movement) → slate (uncorrelated) → cyan (positive co-movement); diagonal cells are always 1.0. The 'Tightest coupling' list shows the 3 most positively-correlated pairs (move together the most); the 'Best diversifier' list shows the 3 least-correlated pairs (best to combine for risk reduction). Common reads: BTC × ETH ~0.7-0.85 (tight crypto coupling), BTC × TLT ~0 (BTC decorrelated from bonds → strong diversifier), SPY × TLT ranges widely depending on the rate regime. Switch between 1y / 2y / 5y to see how regime shifts change pair correlations — e.g. SPY × TLT flips sign in inflation surprises.",

  cycles_macro_overlay:
    "Same macro overlay as the BTC tab but for any yfinance ticker. Combines the chosen asset's monthly price returns with three FRED macro indicators (CPI inflation, Federal Funds Rate, Trade-Weighted USD Index) on a common monthly time axis. Surfaces a regime verdict (Fed stance + inflation regime + dollar regime) and Pearson correlations of monthly returns over 3 windows (3M / 12M / full-period). For SPY/GC=F/TLT this answers 'given the macro backdrop, is this asset moving with or against the tide of liquidity?'. Correlation labels still say 'asset_vs_X' inside the JSON but the math is on your selected ticker.",

  cycles_macro_regime:
    "Three-axis score from inflation regime + Fed stance + dollar regime. Verdict categories: 'tailwind' (e.g. Fed cutting, CPI elevated→cooling, USD weakening → favourable for risk), 'headwind' (Fed hiking + USD rallying + inflation hot → unfavourable), or 'mixed'. Calibrated against BTC historically but the same logic applies to SPY, GC=F, TLT — easing + weak USD has generally been positive for crypto, gold, and growth stocks alike; tightening has been negative.",

  cycles_macro_chart:
    "Dual-axis chart: chosen asset's price on the left axis (cyan), a macro indicator (CPI level / Fed Funds rate / Trade-Weighted USD) on the right axis (purple). Look for visual divergences — e.g. asset flat while Fed Funds drops = bullish; asset flat while DXY rallies = bearish. Macro series are resampled to month-end to match the asset's monthly closes.",

  cycles_macro_correlations:
    "Pearson correlation between monthly percentage returns of the asset and the macro series, computed over three rolling windows: 3M (very short, noisy — often null because too few data points), 12M (one year, good balance), full (entire overlap with the macro series — most statistically robust but reflects the entire history). -1 = perfect inverse, 0 = uncorrelated, +1 = moves together. For Bitcoin vs DXY these are usually mildly negative (-0.2 to -0.5 over the full sample); for gold vs CPI around zero (gold is an inflation hedge but the relationship is noisy).",

  buffett_indicator_overview:
    "The Buffett Indicator = US total equity market cap (FRED NCBEILQ027S \u2014 Fed Z.1 Nonfinancial Corporate Business; Corporate Equities; Liability, Level) divided by US GDP (FRED GDP, Real Gross Domestic Product) \xD7 100. Buffett\u2019s own framing (Fortune 2001, Carol Loomis interview): \u2018the ratio of the market cap of all publicly traded stocks in a country to that country\u2019s GDP is probably the best single measure of where valuations stand at any given moment.\u2019 7-bucket regime classifier (deep_value \u2264 50%, undervalued 50-75%, fair_value_low 75-100%, fair_value_high 100-125%, modestly_overvalued 125-150%, significantly_overvalued 150-200%, extreme_overvalued \u2265 200%) calibrated to Advisor Perspectives\u2019s long-run distribution. The chart shows quarterly history for the chosen lookback (5y/10y/20y/max) plus percentile rank against the full FRED history (1945-Q4 onward). Note on units: FRED NCBEILQ027S is published in USD Millions and we convert to USD Billions internally so the chart values match what public trackers (Advisor Perspectives, Longview, GuruFocus) publish. Caveats: (1) only the non-financial corporate sector is captured (no foreign-listed shares), but the bias is small for US-listed-equity tracking; (2) the indicator is LEVEL-based not REAL (we use nominal GDP), so high readings partly reflect inflation \u2014 but that\u2019s also how the public trackers present it; (3) the indicator is RANK-coherent, not level-coherent \u2014 levels near 200% now vs 60% in 2009 should be compared across regime buckets rather than raw deltas.",

  btc_cycle_phase_detection:
    "Multi-signal logic. Phase is decided by price action first, calendar second: (1) drawdown >30% from post-halving local high + compressed 30d volatility (<50%) → accumulation; (2) drawdown >20% → bear market; (3) within 10% of local high AND 730–1095 days post-halving → late-bull euphoria; etc. The pure-calendar days-only path is only used as a fallback when price data is too short. This matches the actual 4-year Bitcoin cycle (bull ~3 years, bear ~1 year).",
btc_backtest_overview:
    "Replays our 4 cycle indicators on the 2017 and 2021 bull cycles (2013 is out of data range — yfinance BTC-USD starts Sep 2014). For each cycle we report what Mayer Multiple, 200-week MA, Pi Cycle proximity, and our multi-signal phase would have said 90/30/0 days before the ATH peak and 90/30/0 days around the cycle trough. Useful sanity check: bottom signals are reliable (we correctly flagged 2018 and 2022 troughs as accumulation/bear-market), but top signals are noisier (the 2021 peak fired only 1/4 heated indicators). Do not rely on the framework alone to time tops; use position sizing instead.",

  // === BTC Macro Overlay (Phase 8) ===
  btc_macro_overview:
    "Pulls the macro backdrop behind Bitcoin’s price cycle. Combines BTC with three FRED macro indicators (CPI inflation, Federal Funds Rate, Trade-Weighted USD Index) on a common monthly time axis. Surfaces a regime verdict (Fed stance + inflation regime + dollar regime) and Pearson correlations of monthly returns over 3 windows (3M / 12M / full-period). This is the open-data analogue of IntoTheCryptoverse’s macro overlay — it answers ‘given the macro backdrop, is BTC fighting tailwinds or headwinds right now?’",

  cpi_macro:
    "Consumer Price Index (FRED: CPIAUCSL) — a basket-of-goods inflation gauge. The YoY % change is what the market watches: above 3% is ‘elevated’, above 5% is ‘hot’. The Fed targets ~2% so anything persistently above that tends to delay rate cuts (bad for risk assets) and below it tends to enable cuts (good for risk assets).",

  fedfunds_macro:
    "Effective Federal Funds Rate (FRED: FEDFUNDS) — the overnight rate US banks charge each other, set by the FOMC. This is the ‘price of money’ that drives everything from mortgages to credit conditions. Changes ripple through risk assets within months. Cutting cycles have historically been bullish for BTC; hiking cycles have been neutral-to-bearish, especially late in the cycle.",

  dxy_macro:
    "Trade-Weighted USD Index (FRED: DTWEXBGS) — the US dollar measured against a basket of major trading partners. Strong dollar = tighter global financial conditions (especially for emerging markets) and tends to be a headwind for risk assets including BTC. Weakening dollar = looser global conditions, historically a tailwind.",

  btc_macro_chart:
    "Dual-axis line chart: BTC price on the left axis, a macro indicator on the right axis. Look for divergences — e.g. BTC flat while Fed Funds dropping = bullish setup; BTC flat while DXY ripping higher = bearish setup. Aligns monthly macro data with month-end BTC closes so both series share the same time axis.",

  btc_macro_correlation:
    "Pearson correlation of monthly returns between BTC and a macro indicator. +1 = perfectly parallel, −1 = perfectly inverse, 0 = no relationship. Strong negative correlation with the dollar (BTC↑ when USD↓) and with the Fed Funds Rate (BTC↑ when rates fall) has been the dominant macro pattern in past cycles. Short windows (3M) are very noisy — trust 12M and full-period more.",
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
