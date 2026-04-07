"""
KPIs 8 & 9: Volume moving average, spike detection, relative volume.
"""

import pandas as pd

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import VOLUME_SMA_WINDOW, VOLUME_SPIKE_MULTIPLIER


def compute_volume_sma(volume: pd.Series, window: int = VOLUME_SMA_WINDOW) -> pd.Series:
    """20-day simple moving average of volume."""
    return volume.rolling(window=window, min_periods=window).mean().rename(f"Volume_SMA_{window}")


def compute_relative_volume(volume: pd.Series, volume_sma: pd.Series) -> pd.Series:
    """
    Relative Volume (RVOL) = Volume / Volume_SMA_20.
    Values > 1 mean above-average activity; spikes typically > 2.
    """
    return (volume / volume_sma).rename("Relative_Volume")


def detect_volume_spikes(
    volume: pd.Series,
    volume_sma: pd.Series,
    multiplier: float = VOLUME_SPIKE_MULTIPLIER,
) -> pd.Series:
    """
    Boolean Series: True on days where volume > multiplier * volume_sma.
    These are the event days used in the volume-volatility correlation analysis.
    """
    return (volume > multiplier * volume_sma).rename("Volume_Spike")


def compute_all_volume_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add Volume_SMA_20, Relative_Volume, Volume_Spike columns.
    Expects 'Volume' column.
    """
    out = df.copy()
    out["Volume_SMA_20"] = compute_volume_sma(out["Volume"])
    out["Relative_Volume"] = compute_relative_volume(out["Volume"], out["Volume_SMA_20"])
    out["Volume_Spike"] = detect_volume_spikes(out["Volume"], out["Volume_SMA_20"])
    return out
