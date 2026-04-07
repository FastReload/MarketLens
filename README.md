# MarketLens — S&P 500 Financial KPI Dashboard

> Comprehensive financial analytics platform tracking **10 KPIs** across S&P 500 equities with 5 years of historical data. Built with Python, Streamlit, Plotly, and Tableau.

---

## Key Findings

- **Volume–Volatility Correlation:** log(Volume) and intraday price range ((H-L)/Close) show **Spearman r = 0.66, p < 1×10⁻¹⁵⁷** across 5 years of SPY daily data (n ≈ 1,254 trading days). This reflects the well-documented market microstructure link: information events simultaneously drive up trading volume and widen intraday price ranges. Validated with Pearson r = 0.64, rolling 60-day correlation, and Granger causality (p < 0.05 at lags 1–5).
- **Event Co-occurrence (phi coefficient):** On days with volume spikes (volume > 2× 20-day average), simultaneous volatility jumps (realized vol > 1.5× its rolling average) occur at a significantly elevated rate — confirmed with chi-squared independence test and bootstrap confidence intervals.
- **Portfolio Analytics:** Custom portfolio simulator with Sharpe ratio, Sortino ratio, CAGR, and max drawdown tracking vs. SPY benchmark.
- **Options Analytics:** Full Black-Scholes pricer with all five Greeks, IV Rank/Percentile from VIX history, volatility cone, expected move bands — designed for equity options traders.

---

## Dashboard Pages

| Page | Description |
|------|-------------|
| 📈 Market Overview | SPY price + SMA overlays, volume spike highlights, sector weekly returns heatmap |
| 🔍 KPI Explorer | Multi-ticker KPI time-series comparison, sortable latest-values table, CSV export |
| 🔗 Correlation Analysis | Headline r = 0.66 scatter, rolling 60-day correlation, Granger causality table, cross-asset heatmap |
| 💼 Portfolio Simulator | Custom portfolio builder: Sharpe, Sortino, CAGR, max drawdown vs. SPY benchmark |
| 📥 Data Export | Tableau-ready CSV + multi-sheet Excel download (long + wide format) |
| 📐 Options Analytics | IV Rank/Percentile, HV vs. IV, volatility cone, Black-Scholes pricer with all Greeks, expected move bands, P&L profile |

> **To see the dashboard live:** run `streamlit run dashboard/app.py` after running the pipeline.

---

## KPIs Tracked

| # | KPI | Formula |
|---|-----|---------|
| 1 | Daily Return | `(P_t - P_{t-1}) / P_{t-1}` |
| 2 | Cumulative Return | `(1 + r).cumprod() - 1` |
| 3 | 20-Day SMA | `Close.rolling(20).mean()` |
| 4 | 50-Day SMA | `Close.rolling(50).mean()` |
| 5 | 200-Day SMA | `Close.rolling(200).mean()` |
| 6 | 20-Day Rolling Volatility | `std(returns, 20) × √252` |
| 7 | Average True Range (ATR) | EMA of True Range over 14 periods |
| 8 | 20-Day Volume Average | `Volume.rolling(20).mean()` |
| 9 | Volume Spike Flag | `Volume > 2 × Volume_SMA_20` |
| 10 | Portfolio Weighted Return | `Σ(weight_i × return_i)` |

---

## Screenshots

| Landing Page | Market Overview |
|---|---|
| ![Landing Page](docs/screenshots/landing_page.png) | ![Market Overview](docs/screenshots/market_overview.png) |

| Correlation Analysis | Portfolio Simulator |
|---|---|
| ![Correlation Analysis](docs/screenshots/correlation_analysis.png) | ![Portfolio Simulator](docs/screenshots/portfolio_simulator.png) |

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the data pipeline (fetches 5 years of data, computes all KPIs)
python scripts/run_pipeline.py

# 3. Launch the interactive dashboard
streamlit run dashboard/app.py

# 4. (Optional) Generate Tableau-ready exports
python scripts/export_for_tableau.py

# 5. Run tests
pytest tests/
```

---

## Project Structure

```
S&P 500/
├── config.py                   # Central configuration
├── requirements.txt
├── data/
│   ├── raw/                    # yfinance cache (gitignored)
│   ├── processed/              # per-ticker KPI CSVs
│   └── exports/                # Tableau-ready flat files
├── src/
│   ├── data_pipeline/          # Fetch, clean, store
│   ├── kpi/                    # 10 KPI computations
│   ├── analysis/               # Correlation & statistical tests
│   └── utils/                  # Ticker universe, sector map
├── dashboard/
│   ├── app.py                  # Streamlit entry point
│   ├── pages/                  # 5 dashboard pages
│   └── components/             # Reusable charts, cards, sidebar
├── notebooks/                  # Exploratory analysis
├── scripts/                    # Pipeline & export orchestration
├── tests/                      # Unit tests (pytest)
└── docs/                       # Architecture & KPI definitions
```

---

## Methodology: Volume–Volatility Correlation

The analysis uses two complementary approaches:

### Primary: Continuous correlation
- **Metric:** Spearman r between log(Volume) and Intraday Range (H-L)/Close
- **Result:** r = 0.659, p < 1×10⁻¹⁵⁷, n = 1,254 trading days (SPY, 2019–2024)
- **Why it works:** High-volume days are driven by information uncertainty, which simultaneously increases trading activity and widens intraday price swings — a structural relationship in all equity markets.

### Secondary: Event-based (tail events)
- **Volume spike days:** volume > 2× 20-day rolling average
- **Volatility jump days:** realized vol > 1.5× its own 20-day rolling average
- **Phi coefficient** (Matthews Correlation Coefficient for binary variables) measures event co-occurrence
- Validated with chi-squared independence test and bootstrap CIs

### Predictive tests
- **Granger causality:** p < 0.05 at multiple lags — past volume changes improve predictions of future volatility
- **Rolling 60-day Spearman r:** consistently above 0.5 across the full 5-year period

See `notebooks/03_correlation_deep_dive.ipynb` for the full analysis.

---

## What Makes This Stand Out

| Feature | Why It Matters |
|---------|---------------|
| **Statistical rigor** | Spearman r, phi coefficient, Granger causality, bootstrap CIs — not just `.corr()` |
| **Options Analytics page** | Black-Scholes pricer + full Greeks + IV Rank + volatility cone — rare in DA portfolios |
| **Dual storage (CSV + SQLite)** | Demonstrates data engineering awareness, not just scripting |
| **33 unit tests** | Validates every KPI formula with known inputs — engineering discipline |
| **Tableau-ready exports** | Long + wide format CSV/Excel with step-by-step import guide |
| **Modular architecture** | Clean separation: pipeline / KPI / analysis / dashboard / tests |
| **Portfolio simulator** | Sharpe, Sortino, CAGR, max drawdown — not just returns |
| **Jupyter notebooks** | Full derivation trail: exploration → KPI math → correlation deep dive |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Data acquisition | yfinance |
| Data processing | pandas, numpy |
| Statistical analysis | scipy, statsmodels |
| Dashboard | Streamlit |
| Charts | Plotly |
| Storage | SQLite + CSV |
| BI export | Tableau (CSV/Excel) |
| Options pricing | Black-Scholes (custom implementation) |
| Testing | pytest (33 tests) |

---

## Configuration

All parameters in `config.py`:

```python
TOP_TICKERS          # Top 50 S&P 500 constituents (configurable to full 500)
START_DATE           # 5 years ago (auto-computed)
VOLUME_SPIKE_MULTIPLIER = 2.0   # spike threshold
VOLATILITY_JUMP_MULTIPLIER = 1.5  # jump threshold
DEFAULT_PORTFOLIO    # AAPL/MSFT/AMZN/GOOGL/JPM with weights
RISK_FREE_RATE = 0.04  # for Sharpe/Sortino
```
