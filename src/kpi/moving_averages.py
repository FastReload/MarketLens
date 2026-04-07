"""
KPIs 3-5: Simple and Exponential Moving Averages.
"""

import pandas as pd

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import SMA_WINDOWS, EMA_WINDOWS


def compute_sma(series: pd.Series, window: int) -> pd.Series:
    """Simple Moving Average over given window."""
    return series.rolling(window=window, min_periods=window).mean().rename(f"SMA_{window}")


def compute_ema(series: pd.Series, span: int) -> pd.Series:
    """Exponential Moving Average with given span."""
    return series.ewm(span=span, adjust=False).mean().rename(f"EMA_{span}")


def compute_all_moving_averages(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add SMA_20, SMA_50, SMA_200, EMA_12, EMA_26 columns.
    Expects 'Close' column.
    """
    out = df.copy()
    close = out["Close"]
    for w in SMA_WINDOWS:
        out[f"SMA_{w}"] = compute_sma(close, w)
    for s in EMA_WINDOWS:
        out[f"EMA_{s}"] = compute_ema(close, s)
    return out


def price_above_sma(close: pd.Series, sma: pd.Series) -> pd.Series:
    """Boolean: True when price is above its moving average (bullish signal)."""
    return (close > sma).rename(f"Above_{sma.name}")


def golden_cross(sma_short: pd.Series, sma_long: pd.Series) -> pd.Series:
    """
    Golden cross signal: 1 when short SMA crosses above long SMA,
    -1 when it crosses below (death cross), 0 otherwise.
    """
    above = sma_short > sma_long
    signal = above.astype(int).diff()
    return signal.rename(f"Cross_{sma_short.name}_{sma_long.name}")
