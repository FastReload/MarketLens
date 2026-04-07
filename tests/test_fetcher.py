"""Unit tests for data pipeline modules (fetcher and cleaner)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import pytest

from src.data_pipeline.cleaner import clean_ohlcv, align_dates, detect_anomalies


# ---------------------------------------------------------------------------
# Cleaner tests (no network required)
# ---------------------------------------------------------------------------

def _make_ohlcv(n=100, seed=42):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=n)
    close = 100 + np.cumsum(rng.normal(0, 1, n))
    df = pd.DataFrame({
        "Open":  close * 0.999,
        "High":  close * 1.005,
        "Low":   close * 0.995,
        "Close": close,
        "Adj Close": close,
        "Volume": rng.integers(1_000_000, 10_000_000, n).astype(float),
    }, index=dates)
    return df


def test_clean_ohlcv_basic():
    df = _make_ohlcv()
    cleaned = clean_ohlcv(df, "TEST")
    assert not cleaned.empty
    assert "Close" in cleaned.columns
    assert isinstance(cleaned.index, pd.DatetimeIndex)
    assert cleaned.index.is_monotonic_increasing


def test_clean_ohlcv_removes_negative_prices():
    df = _make_ohlcv()
    df.iloc[5]["Close"] = -1.0
    # Reconstruct properly
    df2 = df.copy()
    df2.loc[df2.index[5], "Close"] = -1.0
    cleaned = clean_ohlcv(df2, "TEST")
    assert (cleaned["Close"] > 0).all()


def test_clean_ohlcv_handles_missing_close():
    df = _make_ohlcv()
    df.iloc[10, df.columns.get_loc("Close")] = np.nan
    cleaned = clean_ohlcv(df, "TEST")
    # Row with missing Close should be dropped
    assert len(cleaned) < len(df)


def test_clean_ohlcv_empty_input():
    empty = pd.DataFrame()
    result = clean_ohlcv(empty, "EMPTY")
    assert result.empty


def test_align_dates_common_index():
    dates_a = pd.date_range("2020-01-01", periods=10)
    dates_b = pd.date_range("2020-01-05", periods=10)  # offset by 5 days
    df_a = pd.DataFrame({"Close": range(10)}, index=dates_a)
    df_b = pd.DataFrame({"Close": range(10)}, index=dates_b)
    aligned = align_dates({"A": df_a, "B": df_b})
    assert len(aligned["A"]) == len(aligned["B"])
    assert aligned["A"].index.equals(aligned["B"].index)


def test_detect_anomalies_price_spike():
    df = _make_ohlcv()
    # Inject a 100% price spike
    df.loc[df.index[50], "Close"] = df.loc[df.index[49], "Close"] * 3
    result = detect_anomalies(df)
    assert "anomaly" in result.columns
    assert result["anomaly"].iloc[51]  # pct_change at index 51 will be large


def test_detect_anomalies_zero_volume():
    df = _make_ohlcv()
    df.loc[df.index[10], "Volume"] = 0
    result = detect_anomalies(df)
    assert result["anomaly"].iloc[10]
