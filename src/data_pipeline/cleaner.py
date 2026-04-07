"""
Data cleaner: validates and cleans raw OHLCV DataFrames.
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

REQUIRED_COLS = {"Open", "High", "Low", "Close", "Volume"}


def clean_ohlcv(df: pd.DataFrame, ticker: str = "") -> pd.DataFrame:
    """
    Clean a raw OHLCV DataFrame:
    - Validate schema
    - Drop rows with missing Close
    - Forward-fill remaining NaNs (weekends/holidays already excluded by yfinance)
    - Remove rows with non-positive prices or negative volume
    - Ensure DatetimeIndex sorted ascending
    Returns cleaned DataFrame.
    """
    if df.empty:
        logger.warning(f"{ticker}: empty DataFrame, skipping clean")
        return df

    # Normalize column names
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]

    # Rename 'Adj Close' if present
    if "Adj Close" in df.columns and "Adj_Close" not in df.columns:
        df.rename(columns={"Adj Close": "Adj_Close"}, inplace=True)

    # Check required columns
    missing = REQUIRED_COLS - set(df.columns)
    if missing:
        logger.warning(f"{ticker}: missing columns {missing}; filling with NaN")
        for col in missing:
            df[col] = np.nan

    # Ensure DatetimeIndex
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)
    df = df.sort_index()

    # Drop rows where Close is missing (can't compute returns)
    before = len(df)
    df = df.dropna(subset=["Close"])
    dropped = before - len(df)
    if dropped:
        logger.info(f"{ticker}: dropped {dropped} rows with missing Close")

    # Remove non-positive prices and negative volume
    df = df[(df["Close"] > 0) & (df["Open"] > 0) & (df["High"] > 0) & (df["Low"] > 0)]
    df = df[df["Volume"] >= 0]

    # Forward-fill remaining NaNs (e.g. Adj_Close gaps)
    df = df.ffill()

    logger.info(f"{ticker}: cleaned — {len(df)} rows")
    return df


def align_dates(dfs: dict) -> dict:
    """
    Ensure all tickers share the same DatetimeIndex (intersection of trading days).
    Returns dict with aligned DataFrames.
    """
    if not dfs:
        return dfs

    # Find common dates
    common_idx = None
    for ticker, df in dfs.items():
        if df.empty:
            continue
        idx = df.index
        common_idx = idx if common_idx is None else common_idx.intersection(idx)

    if common_idx is None or len(common_idx) == 0:
        logger.warning("No common dates found across tickers")
        return dfs

    aligned = {}
    for ticker, df in dfs.items():
        if df.empty:
            aligned[ticker] = df
        else:
            aligned[ticker] = df.reindex(common_idx).ffill()

    logger.info(f"Aligned {len(aligned)} tickers to {len(common_idx)} common trading days")
    return aligned


def detect_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """
    Flag rows with suspicious values.
    Returns DataFrame with an 'anomaly' boolean column.
    """
    df = df.copy()
    df["anomaly"] = False

    # Price spike: single-day move > 50%
    returns = df["Close"].pct_change().abs()
    df.loc[returns > 0.5, "anomaly"] = True

    # Zero volume on a non-NaN row
    df.loc[df["Volume"] == 0, "anomaly"] = True

    # High < Low (data error)
    df.loc[df["High"] < df["Low"], "anomaly"] = True

    n_anomalies = df["anomaly"].sum()
    if n_anomalies:
        logger.warning(f"Detected {n_anomalies} anomalous rows")

    return df
