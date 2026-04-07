"""
Storage: save/load DataFrames to CSV and SQLite.
"""

import logging
import os
import sqlite3
from pathlib import Path

import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import SQLITE_PATH, PROCESSED_DATA_DIR

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# CSV helpers
# ---------------------------------------------------------------------------

def save_to_csv(df: pd.DataFrame, path: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    df.to_csv(path)
    logger.info(f"Saved {len(df)} rows to {path}")


def load_from_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    logger.info(f"Loaded {len(df)} rows from {path}")
    return df


def processed_path(ticker: str) -> str:
    return os.path.join(PROCESSED_DATA_DIR, f"{ticker.replace('-', '_')}_kpis.csv")


# ---------------------------------------------------------------------------
# SQLite helpers
# ---------------------------------------------------------------------------

def _get_conn(db_path: str = SQLITE_PATH) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    return sqlite3.connect(db_path)


def init_database(db_path: str = SQLITE_PATH) -> None:
    """Create tables if they don't exist."""
    with _get_conn(db_path) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS prices (
                date       TEXT NOT NULL,
                ticker     TEXT NOT NULL,
                open       REAL,
                high       REAL,
                low        REAL,
                close      REAL,
                adj_close  REAL,
                volume     INTEGER,
                PRIMARY KEY (date, ticker)
            );

            CREATE TABLE IF NOT EXISTS kpis (
                date                  TEXT NOT NULL,
                ticker                TEXT NOT NULL,
                daily_return          REAL,
                cumulative_return     REAL,
                drawdown              REAL,
                sma_20                REAL,
                sma_50                REAL,
                sma_200               REAL,
                ema_12                REAL,
                ema_26                REAL,
                volatility_20d        REAL,
                annualized_volatility REAL,
                atr_14                REAL,
                volume_sma_20         REAL,
                relative_volume       REAL,
                volume_spike          INTEGER,
                PRIMARY KEY (date, ticker)
            );

            CREATE TABLE IF NOT EXISTS portfolio_results (
                date             TEXT NOT NULL,
                portfolio_value  REAL,
                daily_return     REAL,
                cumulative_return REAL,
                drawdown         REAL,
                PRIMARY KEY (date)
            );

            CREATE INDEX IF NOT EXISTS idx_prices_ticker ON prices(ticker);
            CREATE INDEX IF NOT EXISTS idx_kpis_ticker   ON kpis(ticker);
        """)
    logger.info(f"Database initialized at {db_path}")


def save_prices_to_db(df: pd.DataFrame, ticker: str, db_path: str = SQLITE_PATH) -> None:
    """Upsert OHLCV rows for a ticker into the prices table."""
    rows = []
    for date, row in df.iterrows():
        rows.append((
            str(date.date()),
            ticker,
            float(row.get("Open", 0) or 0),
            float(row.get("High", 0) or 0),
            float(row.get("Low", 0) or 0),
            float(row.get("Close", 0) or 0),
            float(row.get("Adj_Close", row.get("Adj Close", row.get("Close", 0))) or 0),
            int(row.get("Volume", 0) or 0),
        ))
    with _get_conn(db_path) as conn:
        conn.executemany(
            """INSERT OR REPLACE INTO prices
               (date, ticker, open, high, low, close, adj_close, volume)
               VALUES (?,?,?,?,?,?,?,?)""",
            rows,
        )
    logger.info(f"Upserted {len(rows)} price rows for {ticker}")


def save_kpis_to_db(df: pd.DataFrame, ticker: str, db_path: str = SQLITE_PATH) -> None:
    """Upsert KPI rows for a ticker into the kpis table."""
    col_map = {
        "Daily_Return": "daily_return",
        "Cumulative_Return": "cumulative_return",
        "Drawdown": "drawdown",
        "SMA_20": "sma_20",
        "SMA_50": "sma_50",
        "SMA_200": "sma_200",
        "EMA_12": "ema_12",
        "EMA_26": "ema_26",
        "Volatility_20d": "volatility_20d",
        "Annualized_Volatility": "annualized_volatility",
        "ATR_14": "atr_14",
        "Volume_SMA_20": "volume_sma_20",
        "Relative_Volume": "relative_volume",
        "Volume_Spike": "volume_spike",
    }

    def _get(row, key):
        val = row.get(key)
        if val is None or (hasattr(val, '__class__') and val.__class__.__name__ == 'float' and str(val) == 'nan'):
            return None
        try:
            return float(val)
        except Exception:
            return None

    rows = []
    for date, row in df.iterrows():
        rows.append((
            str(date.date()), ticker,
            _get(row, "Daily_Return"), _get(row, "Cumulative_Return"), _get(row, "Drawdown"),
            _get(row, "SMA_20"), _get(row, "SMA_50"), _get(row, "SMA_200"),
            _get(row, "EMA_12"), _get(row, "EMA_26"),
            _get(row, "Volatility_20d"), _get(row, "Annualized_Volatility"), _get(row, "ATR_14"),
            _get(row, "Volume_SMA_20"), _get(row, "Relative_Volume"),
            int(row.get("Volume_Spike", 0) or 0),
        ))

    with _get_conn(db_path) as conn:
        conn.executemany(
            """INSERT OR REPLACE INTO kpis
               (date, ticker, daily_return, cumulative_return, drawdown,
                sma_20, sma_50, sma_200, ema_12, ema_26,
                volatility_20d, annualized_volatility, atr_14,
                volume_sma_20, relative_volume, volume_spike)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            rows,
        )
    logger.info(f"Upserted {len(rows)} KPI rows for {ticker}")


def query_db(query: str, db_path: str = SQLITE_PATH, params: tuple = ()) -> pd.DataFrame:
    """Execute a SELECT query and return results as a DataFrame."""
    with _get_conn(db_path) as conn:
        return pd.read_sql_query(query, conn, params=params)


def load_prices(ticker: str, db_path: str = SQLITE_PATH) -> pd.DataFrame:
    df = query_db(
        "SELECT * FROM prices WHERE ticker = ? ORDER BY date", db_path, (ticker,)
    )
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date")
    return df


def load_kpis(ticker: str, db_path: str = SQLITE_PATH) -> pd.DataFrame:
    df = query_db(
        "SELECT * FROM kpis WHERE ticker = ? ORDER BY date", db_path, (ticker,)
    )
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date")
    return df


def load_all_kpis(db_path: str = SQLITE_PATH) -> pd.DataFrame:
    """Load KPIs for all tickers into a single long-format DataFrame."""
    df = query_db("SELECT * FROM kpis ORDER BY ticker, date", db_path)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
    return df
