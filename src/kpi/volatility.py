"""
KPIs 6 & 7: Rolling volatility, annualized volatility, ATR, volatility regimes.
"""

import numpy as np
import pandas as pd

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import VOLATILITY_WINDOW, ATR_PERIOD, ANNUALIZATION_FACTOR


def compute_rolling_volatility(returns: pd.Series, window: int = VOLATILITY_WINDOW) -> pd.Series:
    """
    Annualized rolling standard deviation of daily returns.
    vol = rolling_std(returns, window) * sqrt(252)
    """
    return (
        returns.rolling(window=window, min_periods=window).std() * np.sqrt(ANNUALIZATION_FACTOR)
    ).rename(f"Volatility_{window}d")


def compute_atr(df: pd.DataFrame, period: int = ATR_PERIOD) -> pd.Series:
    """
    Average True Range (ATR).
    True Range = max(High-Low, |High-PrevClose|, |Low-PrevClose|)
    ATR = EMA(TR, period)
    """
    high = df["High"]
    low = df["Low"]
    close = df["Close"]
    prev_close = close.shift(1)

    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs(),
    ], axis=1).max(axis=1)

    atr = tr.ewm(span=period, adjust=False).mean()
    return atr.rename(f"ATR_{period}")


def compute_volatility_regime(vol_series: pd.Series, n_periods: int = 252) -> pd.Series:
    """
    Classify volatility into regimes using rolling quantiles.
    Returns: 'Low', 'Medium', 'High'
    """
    rolling_q33 = vol_series.rolling(n_periods, min_periods=60).quantile(0.33)
    rolling_q67 = vol_series.rolling(n_periods, min_periods=60).quantile(0.67)

    regime = pd.Series("Medium", index=vol_series.index, name="Vol_Regime")
    regime[vol_series <= rolling_q33] = "Low"
    regime[vol_series > rolling_q67] = "High"
    return regime


def compute_all_volatility(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add Volatility_20d, Annualized_Volatility, ATR_14 columns.
    Expects 'Daily_Return', 'High', 'Low', 'Close' columns.
    """
    out = df.copy()
    out["Volatility_20d"] = compute_rolling_volatility(out["Daily_Return"], VOLATILITY_WINDOW)
    out["Annualized_Volatility"] = out["Volatility_20d"]  # already annualized
    out["ATR_14"] = compute_atr(out, ATR_PERIOD)
    return out
