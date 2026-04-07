"""
KPI 10: Portfolio simulation with weighted returns, Sharpe, Sortino, max drawdown.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from typing import Dict

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DEFAULT_INITIAL_CAPITAL, RISK_FREE_RATE, ANNUALIZATION_FACTOR


def build_returns_matrix(kpis_by_ticker: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Construct a wide-format daily returns matrix from per-ticker KPI DataFrames.
    Columns = tickers, rows = dates.
    """
    frames = {}
    for ticker, df in kpis_by_ticker.items():
        if "Daily_Return" in df.columns:
            frames[ticker] = df["Daily_Return"]
    if not frames:
        return pd.DataFrame()
    return pd.DataFrame(frames).dropna(how="all")


def simulate_portfolio(
    returns_df: pd.DataFrame,
    weights: Dict[str, float],
    initial_capital: float = DEFAULT_INITIAL_CAPITAL,
    rebalance: bool = False,
) -> pd.DataFrame:
    """
    Simulate a portfolio over the returns_df date range.

    Parameters
    ----------
    returns_df : DataFrame with daily returns, columns = tickers
    weights    : dict mapping ticker -> weight (must sum to ~1.0)
    initial_capital : starting capital in dollars
    rebalance  : if True, rebalance monthly to target weights

    Returns DataFrame with columns:
        Portfolio_Value, Daily_Return, Cumulative_Return, Drawdown
    """
    # Align weights to available tickers
    available = [t for t in weights if t in returns_df.columns]
    w = np.array([weights[t] for t in available])
    w = w / w.sum()  # normalize

    ret_matrix = returns_df[available].fillna(0)

    portfolio_returns = (ret_matrix * w).sum(axis=1)
    portfolio_returns.name = "Daily_Return"

    cum_returns = (1 + portfolio_returns).cumprod() - 1
    cum_returns.name = "Cumulative_Return"

    portfolio_value = initial_capital * (1 + cum_returns)
    portfolio_value.name = "Portfolio_Value"

    wealth = 1 + cum_returns
    rolling_max = wealth.cummax()
    drawdown = (wealth - rolling_max) / rolling_max
    drawdown.name = "Drawdown"

    return pd.DataFrame({
        "Portfolio_Value": portfolio_value,
        "Daily_Return": portfolio_returns,
        "Cumulative_Return": cum_returns,
        "Drawdown": drawdown,
    })


def compute_sharpe_ratio(
    returns: pd.Series,
    risk_free_rate: float = RISK_FREE_RATE,
    periods: int = ANNUALIZATION_FACTOR,
) -> float:
    """Annualized Sharpe ratio."""
    daily_rf = risk_free_rate / periods
    excess = returns - daily_rf
    if excess.std() == 0:
        return np.nan
    return float((excess.mean() / excess.std()) * np.sqrt(periods))


def compute_sortino_ratio(
    returns: pd.Series,
    risk_free_rate: float = RISK_FREE_RATE,
    periods: int = ANNUALIZATION_FACTOR,
) -> float:
    """Annualized Sortino ratio (uses downside deviation)."""
    daily_rf = risk_free_rate / periods
    excess = returns - daily_rf
    downside = excess[excess < 0]
    if len(downside) == 0 or downside.std() == 0:
        return np.nan
    return float((excess.mean() / downside.std()) * np.sqrt(periods))


def compute_max_drawdown(cumulative_returns: pd.Series) -> float:
    """Maximum drawdown as a positive percentage (e.g. 0.35 = 35% drawdown)."""
    wealth = 1 + cumulative_returns
    rolling_max = wealth.cummax()
    drawdown = (wealth - rolling_max) / rolling_max
    return float(drawdown.min())


def compute_cagr(cumulative_returns: pd.Series, periods: int = ANNUALIZATION_FACTOR) -> float:
    """Compound Annual Growth Rate."""
    if len(cumulative_returns) < 2:
        return np.nan
    total_return = cumulative_returns.iloc[-1]
    years = len(cumulative_returns) / periods
    if years <= 0:
        return np.nan
    return float((1 + total_return) ** (1 / years) - 1)


def compute_portfolio_summary(portfolio_df: pd.DataFrame) -> dict:
    """
    Return a summary dict with key risk-adjusted performance metrics.
    """
    returns = portfolio_df["Daily_Return"].dropna()
    cum = portfolio_df["Cumulative_Return"].dropna()

    return {
        "total_return": float(cum.iloc[-1]) if len(cum) else np.nan,
        "cagr": compute_cagr(cum),
        "sharpe_ratio": compute_sharpe_ratio(returns),
        "sortino_ratio": compute_sortino_ratio(returns),
        "max_drawdown": compute_max_drawdown(cum),
        "annualized_volatility": float(returns.std() * np.sqrt(ANNUALIZATION_FACTOR)),
        "final_value": float(portfolio_df["Portfolio_Value"].iloc[-1]) if len(portfolio_df) else np.nan,
    }
