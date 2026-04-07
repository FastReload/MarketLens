"""
Data fetcher: downloads OHLCV data from Yahoo Finance via yfinance.
Caches raw downloads to data/raw/ so the pipeline is idempotent.
"""

import os
import time
import logging
from pathlib import Path

import pandas as pd
import yfinance as yf

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import START_DATE, END_DATE, RAW_DATA_DIR, INDEX_TICKER

logger = logging.getLogger(__name__)


def _cache_path(ticker: str) -> Path:
    return Path(RAW_DATA_DIR) / f"{ticker.replace('-', '_')}.csv"


def fetch_ticker_data(
    ticker: str,
    start: str = START_DATE,
    end: str = END_DATE,
    use_cache: bool = True,
) -> pd.DataFrame:
    """
    Download OHLCV data for a single ticker.
    Returns a DataFrame with columns: Open, High, Low, Close, Adj Close, Volume.
    Index is DatetimeIndex.
    """
    path = _cache_path(ticker)

    if use_cache and path.exists():
        df = pd.read_csv(path, index_col=0, parse_dates=True)
        logger.info(f"Loaded {ticker} from cache ({len(df)} rows)")
        return df

    logger.info(f"Downloading {ticker} from Yahoo Finance...")
    for attempt in range(3):
        try:
            df = yf.download(ticker, start=start, end=end, progress=False, auto_adjust=False)
            if df.empty:
                raise ValueError(f"Empty data returned for {ticker}")
            # Flatten MultiIndex columns if present
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df.index.name = "Date"
            os.makedirs(RAW_DATA_DIR, exist_ok=True)
            df.to_csv(path)
            logger.info(f"Saved {ticker} to {path} ({len(df)} rows)")
            return df
        except Exception as e:
            logger.warning(f"Attempt {attempt+1} failed for {ticker}: {e}")
            if attempt < 2:
                time.sleep(2 ** attempt)

    logger.error(f"Failed to fetch {ticker} after 3 attempts")
    return pd.DataFrame()


def fetch_batch(
    tickers: list,
    start: str = START_DATE,
    end: str = END_DATE,
    use_cache: bool = True,
) -> dict:
    """
    Download OHLCV data for a list of tickers.
    Returns dict mapping ticker -> DataFrame.
    Skips tickers that are already cached unless use_cache=False.
    """
    results = {}
    uncached = []

    for t in tickers:
        if use_cache and _cache_path(t).exists():
            results[t] = fetch_ticker_data(t, start, end, use_cache=True)
        else:
            uncached.append(t)

    if uncached:
        logger.info(f"Batch downloading {len(uncached)} tickers...")
        try:
            raw = yf.download(
                uncached,
                start=start,
                end=end,
                group_by="ticker",
                threads=True,
                progress=False,
                auto_adjust=False,
            )
            os.makedirs(RAW_DATA_DIR, exist_ok=True)
            for ticker in uncached:
                try:
                    if isinstance(raw.columns, pd.MultiIndex):
                        df = raw[ticker].copy()
                    else:
                        df = raw.copy()
                    df = df.dropna(how="all")
                    if df.empty:
                        logger.warning(f"No data for {ticker}, skipping")
                        continue
                    df.index.name = "Date"
                    df.to_csv(_cache_path(ticker))
                    results[ticker] = df
                except Exception as e:
                    logger.warning(f"Could not extract {ticker} from batch: {e}")
                    # Fall back to individual fetch
                    results[ticker] = fetch_ticker_data(ticker, start, end, use_cache=False)
        except Exception as e:
            logger.error(f"Batch download failed: {e}. Falling back to individual downloads.")
            for ticker in uncached:
                results[ticker] = fetch_ticker_data(ticker, start, end, use_cache=False)

    return {t: df for t, df in results.items() if not df.empty}


def fetch_sp500_index(
    start: str = START_DATE,
    end: str = END_DATE,
    use_cache: bool = True,
) -> pd.DataFrame:
    """Download SPY as S&P 500 index proxy."""
    return fetch_ticker_data(INDEX_TICKER, start, end, use_cache)
