"""
One-command pipeline: fetch -> clean -> compute KPIs -> store.

Usage:
    python scripts/run_pipeline.py
    python scripts/run_pipeline.py --tickers AAPL MSFT GOOGL
    python scripts/run_pipeline.py --refresh   # re-download (ignore cache)
"""

import argparse
import logging
import os
import sys
from pathlib import Path

# Allow imports from project root
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import TOP_TICKERS, INDEX_TICKER, SQLITE_PATH
from src.data_pipeline.fetcher import fetch_batch, fetch_sp500_index
from src.data_pipeline.cleaner import clean_ohlcv, align_dates
from src.data_pipeline.storage import (
    init_database,
    save_prices_to_db,
    save_kpis_to_db,
    save_to_csv,
    processed_path,
)
from src.kpi.price_metrics import compute_all_price_metrics
from src.kpi.moving_averages import compute_all_moving_averages
from src.kpi.volatility import compute_all_volatility
from src.kpi.volume_metrics import compute_all_volume_metrics

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("pipeline")


def compute_all_kpis(df):
    """Chain all KPI computations on a single ticker's OHLCV DataFrame."""
    df = compute_all_price_metrics(df)
    df = compute_all_moving_averages(df)
    df = compute_all_volatility(df)
    df = compute_all_volume_metrics(df)
    return df


def run(tickers: list, use_cache: bool = True):
    logger.info(f"Starting pipeline for {len(tickers)} tickers + {INDEX_TICKER}")

    # 1. Initialize DB
    init_database(SQLITE_PATH)

    # 2. Fetch raw data
    all_tickers = list(set(tickers + [INDEX_TICKER]))
    raw_data = fetch_batch(all_tickers, use_cache=use_cache)
    logger.info(f"Fetched data for {len(raw_data)} tickers")

    # 3. Clean each ticker
    cleaned = {}
    for ticker, df in raw_data.items():
        cleaned_df = clean_ohlcv(df, ticker)
        if not cleaned_df.empty:
            cleaned[ticker] = cleaned_df

    logger.info(f"Cleaned {len(cleaned)} tickers")

    # 4. Compute KPIs and store
    processed = 0
    for ticker, df in cleaned.items():
        logger.info(f"Computing KPIs for {ticker}...")
        kpi_df = compute_all_kpis(df)

        # Save to SQLite
        save_prices_to_db(df, ticker)
        save_kpis_to_db(kpi_df, ticker)

        # Save processed CSV
        save_to_csv(kpi_df, processed_path(ticker))
        processed += 1

    logger.info(f"Pipeline complete. Processed {processed} tickers. DB at {SQLITE_PATH}")
    return cleaned


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="S&P 500 KPI Pipeline")
    parser.add_argument("--tickers", nargs="+", default=None, help="Tickers to process")
    parser.add_argument("--refresh", action="store_true", help="Re-download (ignore cache)")
    args = parser.parse_args()

    tickers = args.tickers if args.tickers else TOP_TICKERS
    run(tickers, use_cache=not args.refresh)
