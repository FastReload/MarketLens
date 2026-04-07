"""Unit tests for KPI computation modules."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import pytest

from src.kpi.price_metrics import compute_daily_returns, compute_cumulative_returns, compute_drawdown
from src.kpi.moving_averages import compute_sma, compute_ema
from src.kpi.volatility import compute_rolling_volatility, compute_atr
from src.kpi.volume_metrics import compute_volume_sma, detect_volume_spikes, compute_relative_volume
from src.kpi.portfolio import (
    simulate_portfolio,
    compute_sharpe_ratio,
    compute_max_drawdown,
    compute_cagr,
)


# ---------------------------------------------------------------------------
# Price metrics
# ---------------------------------------------------------------------------

def test_daily_returns_known_values():
    close = pd.Series([100.0, 110.0, 105.0], name="Close")
    returns = compute_daily_returns(close)
    assert np.isnan(returns.iloc[0])
    assert abs(returns.iloc[1] - 0.1) < 1e-9
    assert abs(returns.iloc[2] - (-5.0 / 110.0)) < 1e-9


def test_cumulative_returns_monotone_up():
    returns = pd.Series([0.01, 0.01, 0.01])
    cum = compute_cumulative_returns(returns)
    assert cum.is_monotonic_increasing
    assert cum.iloc[-1] > 0


def test_drawdown_no_loss():
    """When prices only go up, drawdown should be 0."""
    returns = pd.Series([0.01] * 10)
    cum = compute_cumulative_returns(returns)
    dd = compute_drawdown(cum)
    assert (dd.abs() < 1e-9).all()


def test_drawdown_with_loss():
    """After a drawdown, values should be negative."""
    returns = pd.Series([0.1, -0.2, 0.05])
    cum = compute_cumulative_returns(returns)
    dd = compute_drawdown(cum)
    assert dd.min() < 0


# ---------------------------------------------------------------------------
# Moving averages
# ---------------------------------------------------------------------------

def test_sma_known_value():
    series = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    sma = compute_sma(series, window=3)
    assert np.isnan(sma.iloc[0])
    assert np.isnan(sma.iloc[1])
    assert abs(sma.iloc[2] - 2.0) < 1e-9
    assert abs(sma.iloc[4] - 4.0) < 1e-9


def test_ema_converges():
    """EMA should converge toward a constant series."""
    series = pd.Series([10.0] * 50)
    ema = compute_ema(series, span=10)
    assert abs(ema.iloc[-1] - 10.0) < 0.01


# ---------------------------------------------------------------------------
# Volatility
# ---------------------------------------------------------------------------

def test_volatility_annualization():
    """Constant daily return should give 0 volatility."""
    returns = pd.Series([0.01] * 50)
    vol = compute_rolling_volatility(returns, window=20)
    assert (vol.dropna().abs() < 1e-9).all()


def test_volatility_positive():
    """Random returns should give positive annualized volatility."""
    rng = np.random.default_rng(42)
    returns = pd.Series(rng.normal(0.0005, 0.01, 100))
    vol = compute_rolling_volatility(returns, window=20)
    assert (vol.dropna() > 0).all()


def test_atr_positive():
    dates = pd.date_range("2020-01-01", periods=50)
    df = pd.DataFrame({
        "High": np.linspace(105, 120, 50),
        "Low": np.linspace(95, 110, 50),
        "Close": np.linspace(100, 115, 50),
    }, index=dates)
    atr = compute_atr(df, period=14)
    assert (atr.dropna() > 0).all()


# ---------------------------------------------------------------------------
# Volume metrics
# ---------------------------------------------------------------------------

def test_volume_spike_detection():
    volume = pd.Series([100] * 19 + [300])  # last day is 3x avg = spike
    vol_sma = compute_volume_sma(volume, window=20)
    spikes = detect_volume_spikes(volume, vol_sma, multiplier=2.0)
    # The last day should be flagged
    assert spikes.iloc[-1] == True


def test_relative_volume():
    volume = pd.Series([100.0] * 20)
    vol_sma = compute_volume_sma(volume, window=20)
    rvol = compute_relative_volume(volume, vol_sma)
    assert abs(rvol.iloc[-1] - 1.0) < 1e-9


# ---------------------------------------------------------------------------
# Portfolio
# ---------------------------------------------------------------------------

def test_simulate_portfolio_single_asset():
    """100% allocation to asset with known returns should match."""
    dates = pd.date_range("2020-01-01", periods=5)
    returns_df = pd.DataFrame({"AAPL": [0.01, 0.02, -0.01, 0.0, 0.03]}, index=dates)
    port = simulate_portfolio(returns_df, {"AAPL": 1.0}, initial_capital=100_000)
    assert not port.empty
    assert "Portfolio_Value" in port.columns
    assert port["Portfolio_Value"].iloc[0] > 100_000  # first return is positive


def test_sharpe_ratio_positive_returns():
    returns = pd.Series([0.001] * 252)
    sharpe = compute_sharpe_ratio(returns, risk_free_rate=0.0)
    assert sharpe > 0


def test_max_drawdown_negative():
    cum_ret = pd.Series([0.0, 0.1, 0.05, -0.1, -0.2, 0.0])
    mdd = compute_max_drawdown(cum_ret)
    assert mdd < 0


def test_cagr_positive():
    cum_ret = pd.Series([0.0] + [0.001 * i for i in range(1, 253)])
    cagr = compute_cagr(cum_ret, periods=252)
    assert cagr > 0
