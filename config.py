"""
Central configuration for the S&P 500 KPI Dashboard.
All parameters live here — change once, applies everywhere.
"""

from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# Date range: 5 years of historical data
# ---------------------------------------------------------------------------
END_DATE = datetime.today().strftime("%Y-%m-%d")
START_DATE = (datetime.today() - timedelta(days=5 * 365)).strftime("%Y-%m-%d")

# ---------------------------------------------------------------------------
# Ticker universe — top 50 S&P 500 constituents by market weight
# Full 500-ticker list available in src/utils/constants.py
# ---------------------------------------------------------------------------
TOP_TICKERS = [
    "AAPL", "MSFT", "AMZN", "NVDA", "GOOGL", "META", "BRK-B", "TSLA",
    "UNH", "JNJ", "JPM", "V", "PG", "XOM", "HD", "MA", "CVX", "MRK",
    "ABBV", "PEP", "KO", "AVGO", "LLY", "COST", "TMO", "WMT", "MCD",
    "CSCO", "ACN", "ABT", "DHR", "NEE", "LIN", "TXN", "PM", "RTX",
    "CMCSA", "BMY", "HON", "UNP", "AMGN", "ORCL", "COP", "LOW", "INTC",
    "QCOM", "AMD", "GS", "CAT", "BA",
]

# S&P 500 index proxy
INDEX_TICKER = "SPY"

# ---------------------------------------------------------------------------
# Moving averages
# ---------------------------------------------------------------------------
SMA_WINDOWS = [20, 50, 200]
EMA_WINDOWS = [12, 26]

# ---------------------------------------------------------------------------
# Volatility
# ---------------------------------------------------------------------------
VOLATILITY_WINDOW = 20          # rolling window (trading days)
ATR_PERIOD = 14
ANNUALIZATION_FACTOR = 252      # trading days per year

# ---------------------------------------------------------------------------
# Volume spike detection
# ---------------------------------------------------------------------------
VOLUME_SPIKE_MULTIPLIER = 2.0   # volume > 2x 20-day avg = spike
VOLUME_SMA_WINDOW = 20

# ---------------------------------------------------------------------------
# Volatility jump detection (for correlation analysis)
# ---------------------------------------------------------------------------
VOLATILITY_JUMP_MULTIPLIER = 1.5  # realized vol > 1.5x 20-day avg = jump

# ---------------------------------------------------------------------------
# Portfolio defaults
# ---------------------------------------------------------------------------
DEFAULT_PORTFOLIO = {
    "AAPL": 0.25,
    "MSFT": 0.20,
    "AMZN": 0.20,
    "GOOGL": 0.20,
    "JPM":  0.15,
}
DEFAULT_INITIAL_CAPITAL = 100_000.0
RISK_FREE_RATE = 0.04           # 4% annual, used for Sharpe/Sortino

# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------
SQLITE_PATH = "data/sp500.db"
RAW_DATA_DIR = "data/raw"
PROCESSED_DATA_DIR = "data/processed"
EXPORTS_DIR = "data/exports"
