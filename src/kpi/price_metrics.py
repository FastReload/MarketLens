"""
KPI 1 & 2: Daily returns, cumulative returns, drawdown.
"""

import numpy as np
import pandas as pd


def compute_daily_returns(close: pd.Series) -> pd.Series:
    """Percentage daily return: (P_t - P_{t-1}) / P_{t-1}."""
    return close.pct_change().rename("Daily_Return")


def compute_cumulative_returns(daily_returns: pd.Series) -> pd.Series:
    """Cumulative return from series start: (1+r).cumprod() - 1."""
    return ((1 + daily_returns).cumprod() - 1).rename("Cumulative_Return")


def compute_drawdown(cumulative_returns: pd.Series) -> pd.Series:
    """
    Running drawdown from peak.
    Drawdown_t = (CumReturn_t - max(CumReturn_0..t)) / (1 + max(CumReturn_0..t))
    Values are negative (loss from peak).
    """
    wealth = 1 + cumulative_returns
    rolling_max = wealth.cummax()
    drawdown = (wealth - rolling_max) / rolling_max
    return drawdown.rename("Drawdown")


def compute_all_price_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add Daily_Return, Cumulative_Return, Drawdown columns to DataFrame.
    Expects 'Close' column.
    """
    out = df.copy()
    out["Daily_Return"] = compute_daily_returns(out["Close"])
    out["Cumulative_Return"] = compute_cumulative_returns(out["Daily_Return"])
    out["Drawdown"] = compute_drawdown(out["Cumulative_Return"])
    return out
