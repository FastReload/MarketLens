"""Unit tests for correlation and statistical analysis modules."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import pytest

from src.analysis.correlation import compute_phi_coefficient, rolling_correlation, correlation_matrix
from src.analysis.statistical_tests import pearson_with_ci, chi_squared_independence, t_test_spike_vs_non_spike


# ---------------------------------------------------------------------------
# Phi coefficient
# ---------------------------------------------------------------------------

def test_phi_perfect_agreement():
    """Perfectly correlated binary series → phi = 1."""
    n = 100
    a = pd.Series([True, False] * (n // 2))
    phi, p = compute_phi_coefficient(a, a.copy())
    assert abs(phi - 1.0) < 1e-9


def test_phi_perfect_disagreement():
    """Perfectly anti-correlated binary series → phi = -1."""
    n = 100
    a = pd.Series([True, False] * (n // 2))
    b = pd.Series([False, True] * (n // 2))
    phi, p = compute_phi_coefficient(a, b)
    assert abs(phi + 1.0) < 1e-9


def test_phi_independent():
    """Completely independent binary series → phi near 0."""
    rng = np.random.default_rng(0)
    n = 1000
    a = pd.Series(rng.choice([True, False], n))
    b = pd.Series(rng.choice([True, False], n))
    phi, p = compute_phi_coefficient(a, b)
    assert abs(phi) < 0.15  # should be near 0 with high probability


def test_phi_p_value_significant():
    """Strongly correlated series should have very small p-value."""
    n = 500
    a = pd.Series([True] * (n // 2) + [False] * (n // 2))
    # b mostly agrees
    b = pd.Series([True] * (n // 2 - 10) + [False] * 10 + [False] * (n // 2 - 10) + [True] * 10)
    _, p = compute_phi_coefficient(a, b)
    assert p < 0.05


# ---------------------------------------------------------------------------
# Rolling correlation
# ---------------------------------------------------------------------------

def test_rolling_correlation_perfect():
    """Rolling correlation of identical series = 1.0."""
    dates = pd.date_range("2020-01-01", periods=200)
    s = pd.Series(np.random.randn(200), index=dates)
    roll = rolling_correlation(s, s.copy(), window=60)
    assert (roll.dropna().round(6) == 1.0).all()


def test_rolling_correlation_range():
    """Rolling correlation should always be in [-1, 1]."""
    dates = pd.date_range("2020-01-01", periods=200)
    a = pd.Series(np.random.randn(200), index=dates)
    b = pd.Series(np.random.randn(200), index=dates)
    roll = rolling_correlation(a, b, window=60)
    assert (roll.dropna().abs() <= 1.0 + 1e-9).all()


# ---------------------------------------------------------------------------
# Pearson with CI
# ---------------------------------------------------------------------------

def test_pearson_known_r():
    """Perfectly correlated series → r = 1."""
    n = 100
    x = pd.Series(np.linspace(0, 1, n))
    y = x * 2 + 3
    result = pearson_with_ci(x, y, n_bootstrap=100)
    assert abs(result["r"] - 1.0) < 1e-9


def test_pearson_ci_contains_r():
    """Bootstrap CI should contain the point estimate most of the time."""
    rng = np.random.default_rng(7)
    x = pd.Series(rng.standard_normal(200))
    y = 0.5 * x + rng.standard_normal(200) * 0.5
    result = pearson_with_ci(x, y, n_bootstrap=500)
    assert result["ci_lower"] <= result["r"] <= result["ci_upper"]


# ---------------------------------------------------------------------------
# Chi-squared test
# ---------------------------------------------------------------------------

def test_chi_squared_independent_series():
    """Independent series should not reject null hypothesis at strict alpha."""
    rng = np.random.default_rng(42)
    n = 1000
    a = pd.Series(rng.choice([True, False], n))
    b = pd.Series(rng.choice([True, False], n))
    result = chi_squared_independence(a, b)
    assert result["p_value"] > 0.001  # shouldn't be highly significant


def test_chi_squared_dependent_series():
    """Strongly dependent series should be highly significant."""
    n = 500
    a = pd.Series([True] * (n // 2) + [False] * (n // 2))
    b = pd.Series([True] * (n // 2 - 5) + [False] * 5 + [False] * (n // 2 - 5) + [True] * 5)
    result = chi_squared_independence(a, b)
    assert result["p_value"] < 0.001


# ---------------------------------------------------------------------------
# T-test
# ---------------------------------------------------------------------------

def test_t_test_spike_higher_vol():
    """Mean should be higher on spike days when constructed to be so."""
    rng = np.random.default_rng(1)
    n = 500
    metric = pd.Series(rng.standard_normal(n))
    spike_flag = pd.Series([False] * n)
    # Set spike days to have higher metric
    spike_idx = rng.choice(n, size=50, replace=False)
    spike_flag.iloc[spike_idx] = True
    metric.iloc[spike_idx] += 3.0  # clear difference

    result = t_test_spike_vs_non_spike(metric, spike_flag)
    assert result["mean_spike_days"] > result["mean_non_spike_days"]
    assert result["p_value"] < 0.001
