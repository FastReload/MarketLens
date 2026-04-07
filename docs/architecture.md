# Architecture

## Data Flow

```
Yahoo Finance (yfinance)
        │
        ▼
src/data_pipeline/fetcher.py    ← batch download, retry logic, CSV caching
        │
        ▼
src/data_pipeline/cleaner.py    ← validate, forward-fill, remove anomalies
        │
        ▼
src/data_pipeline/storage.py    ← save to data/processed/ (CSV) + data/sp500.db (SQLite)
        │
        ├──────────────────────────────────────────────────┐
        ▼                                                  ▼
src/kpi/                                          src/analysis/
  price_metrics.py  → daily/cumulative returns      correlation.py
  moving_averages.py → SMA/EMA                      statistical_tests.py
  volatility.py     → rolling vol, ATR
  volume_metrics.py → vol SMA, spikes
  portfolio.py      → weighted returns, Sharpe
        │                                                  │
        └──────────────────────┬───────────────────────────┘
                               ▼
                       dashboard/ (Streamlit)
                         pages/1_Market_Overview.py
                         pages/2_KPI_Explorer.py
                         pages/3_Correlation_Analysis.py
                         pages/4_Portfolio_Simulator.py
                         pages/5_Data_Export.py
                         pages/6_Options_Analytics.py
                               │
                               ▼
                       data/exports/ (CSV, Excel)
                               │
                               ▼
                       Tableau Desktop/Public
```

## Storage Strategy

**Dual storage** (CSV + SQLite) serves two different access patterns:

| Store | Location | Use case |
|-------|----------|----------|
| CSV (raw) | `data/raw/{ticker}.csv` | Idempotent pipeline cache; human-readable |
| CSV (processed) | `data/processed/{ticker}_kpis.csv` | Tableau import; Excel analysis |
| SQLite | `data/sp500.db` | Fast dashboard queries without loading all data |
| CSV (exports) | `data/exports/` | Tableau-ready flat files |

## Module Responsibilities

| Module | Responsibility |
|--------|---------------|
| `config.py` | Single source of truth for all parameters |
| `src/data_pipeline/` | Data acquisition and storage — pure I/O, no business logic |
| `src/kpi/` | KPI computation — pure functions, pandas in/out, no I/O |
| `src/analysis/` | Statistical analysis — scipy/statsmodels, returns dicts |
| `src/options/` | Black-Scholes pricing, Greeks, IV Rank, volatility cone, expected move |
| `dashboard/` | Presentation layer — Streamlit + Plotly, reads from SQLite |
| `scripts/` | Orchestration — runs the pipeline end-to-end |
| `tests/` | Unit tests — cover KPI math and statistical functions |
| `notebooks/` | Exploratory analysis — documents methodology |
