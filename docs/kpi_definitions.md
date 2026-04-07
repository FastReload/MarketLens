# KPI Definitions

All 10 KPIs tracked in the S&P 500 Financial KPI Dashboard.

| # | KPI | Column | Formula | Notes |
|---|-----|--------|---------|-------|
| 1 | Daily Return | `daily_return` | `(Close_t - Close_{t-1}) / Close_{t-1}` | Percentage change; NaN on first day |
| 2 | Cumulative Return | `cumulative_return` | `(1 + r).cumprod() - 1` | Compounded from series start |
| 3 | 20-Day SMA | `sma_20` | `Close.rolling(20).mean()` | Short-term trend signal |
| 4 | 50-Day SMA | `sma_50` | `Close.rolling(50).mean()` | Medium-term trend signal |
| 5 | 200-Day SMA | `sma_200` | `Close.rolling(200).mean()` | Long-term trend signal; requires 200 days of data |
| 6 | 20-Day Rolling Volatility | `volatility_20d` / `annualized_volatility` | `std(returns, 20) * sqrt(252)` | Annualized; higher = riskier |
| 7 | Average True Range (ATR) | `atr_14` | `EMA(TrueRange, 14)` | Measures intra-day price range; used in risk management |
| 8 | 20-Day Volume Average | `volume_sma_20` | `Volume.rolling(20).mean()` | Baseline for spike detection |
| 9 | Volume Spike Flag | `volume_spike` | `Volume > 2 × Volume_SMA_20` | Boolean; event-level indicator |
| 10 | Portfolio Weighted Return | computed in portfolio simulator | `Σ(weight_i × return_i)` | Requires user-defined allocations |

## Additional Derived Metrics

| Metric | Description |
|--------|-------------|
| `drawdown` | Running loss from peak: `(wealth - peak) / peak` |
| `relative_volume` | `Volume / Volume_SMA_20`; values > 2 = spike |
| `ema_12`, `ema_26` | Exponential moving averages used in MACD construction |

## Statistical Analysis Metrics

| Metric | Description |
|--------|-------------|
| Phi Coefficient | Matthews Correlation Coefficient between volume spikes and volatility jumps (binary events) |
| Granger Causality | Tests whether past volume predicts future volatility (causal inference) |
| Sharpe Ratio | `(mean_excess_return / std) * sqrt(252)` using 4% risk-free rate |
| Sortino Ratio | Like Sharpe but penalizes only downside deviation |
| CAGR | Compound Annual Growth Rate: `(1 + total_return)^(1/years) - 1` |
| Max Drawdown | Largest peak-to-trough decline over the period |
