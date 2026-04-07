"""
S&P 500 ticker universe and sector mappings.
"""

# ---------------------------------------------------------------------------
# Top 50 constituents (used as default analysis universe)
# ---------------------------------------------------------------------------
TOP_50_TICKERS = [
    "AAPL", "MSFT", "AMZN", "NVDA", "GOOGL", "META", "BRK-B", "TSLA",
    "UNH", "JNJ", "JPM", "V", "PG", "XOM", "HD", "MA", "CVX", "MRK",
    "ABBV", "PEP", "KO", "AVGO", "LLY", "COST", "TMO", "WMT", "MCD",
    "CSCO", "ACN", "ABT", "DHR", "NEE", "LIN", "TXN", "PM", "RTX",
    "CMCSA", "BMY", "HON", "UNP", "AMGN", "ORCL", "COP", "LOW", "INTC",
    "QCOM", "AMD", "GS", "CAT", "BA",
]

# ---------------------------------------------------------------------------
# GICS sector assignments for top 50 tickers
# ---------------------------------------------------------------------------
SECTOR_MAP = {
    "AAPL":  "Information Technology",
    "MSFT":  "Information Technology",
    "AMZN":  "Consumer Discretionary",
    "NVDA":  "Information Technology",
    "GOOGL": "Communication Services",
    "META":  "Communication Services",
    "BRK-B": "Financials",
    "TSLA":  "Consumer Discretionary",
    "UNH":   "Health Care",
    "JNJ":   "Health Care",
    "JPM":   "Financials",
    "V":     "Financials",
    "PG":    "Consumer Staples",
    "XOM":   "Energy",
    "HD":    "Consumer Discretionary",
    "MA":    "Financials",
    "CVX":   "Energy",
    "MRK":   "Health Care",
    "ABBV":  "Health Care",
    "PEP":   "Consumer Staples",
    "KO":    "Consumer Staples",
    "AVGO":  "Information Technology",
    "LLY":   "Health Care",
    "COST":  "Consumer Staples",
    "TMO":   "Health Care",
    "WMT":   "Consumer Staples",
    "MCD":   "Consumer Discretionary",
    "CSCO":  "Information Technology",
    "ACN":   "Information Technology",
    "ABT":   "Health Care",
    "DHR":   "Health Care",
    "NEE":   "Utilities",
    "LIN":   "Materials",
    "TXN":   "Information Technology",
    "PM":    "Consumer Staples",
    "RTX":   "Industrials",
    "CMCSA": "Communication Services",
    "BMY":   "Health Care",
    "HON":   "Industrials",
    "UNP":   "Industrials",
    "AMGN":  "Health Care",
    "ORCL":  "Information Technology",
    "COP":   "Energy",
    "LOW":   "Consumer Discretionary",
    "INTC":  "Information Technology",
    "QCOM":  "Information Technology",
    "AMD":   "Information Technology",
    "GS":    "Financials",
    "CAT":   "Industrials",
    "BA":    "Industrials",
    "SPY":   "Index",
}

SECTORS = sorted(set(v for v in SECTOR_MAP.values() if v != "Index"))
