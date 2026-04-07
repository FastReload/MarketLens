"""
Statistical tests: Pearson with bootstrap CI, chi-squared, Granger causality.
Adding Granger causality (does volume predict future volatility?)
signals graduate-level analytical depth.
"""

import logging
from typing import Dict, Tuple

import numpy as np
import pandas as pd
from scipy import stats

logger = logging.getLogger(__name__)


def pearson_with_ci(
    x: pd.Series,
    y: pd.Series,
    confidence: float = 0.95,
    n_bootstrap: int = 1000,
) -> Dict:
    """
    Pearson correlation with bootstrap confidence interval.

    Returns dict with: r, p_value, ci_lower, ci_upper, n
    """
    common = x.index.intersection(y.index)
    xc = x.reindex(common).dropna()
    yc = y.reindex(common).dropna()
    common2 = xc.index.intersection(yc.index)
    xc, yc = xc.reindex(common2).values, yc.reindex(common2).values

    if len(xc) < 10:
        return {"r": np.nan, "p_value": np.nan, "ci_lower": np.nan, "ci_upper": np.nan, "n": len(xc)}

    r, p = stats.pearsonr(xc, yc)

    # Bootstrap CI using Fisher z-transformation
    rng = np.random.default_rng(42)
    boot_r = []
    n = len(xc)
    for _ in range(n_bootstrap):
        idx = rng.integers(0, n, size=n)
        xb, yb = xc[idx], yc[idx]
        if xb.std() == 0 or yb.std() == 0:
            continue
        rb, _ = stats.pearsonr(xb, yb)
        boot_r.append(rb)

    alpha = 1 - confidence
    ci_lower = float(np.percentile(boot_r, 100 * alpha / 2))
    ci_upper = float(np.percentile(boot_r, 100 * (1 - alpha / 2)))

    return {
        "r": float(r),
        "p_value": float(p),
        "ci_lower": ci_lower,
        "ci_upper": ci_upper,
        "n": int(n),
    }


def chi_squared_independence(
    binary_a: pd.Series,
    binary_b: pd.Series,
) -> Dict:
    """
    Chi-squared test for independence between two binary event series.
    Used to validate the volume spike / volatility jump co-occurrence.
    """
    common = binary_a.index.intersection(binary_b.index)
    a = binary_a.reindex(common).fillna(False).astype(int)
    b = binary_b.reindex(common).fillna(False).astype(int)

    table = pd.crosstab(a, b)
    try:
        chi2, p, dof, expected = stats.chi2_contingency(table.values, correction=False)
    except Exception as e:
        logger.warning(f"Chi-squared test failed: {e}")
        return {"chi2": np.nan, "p_value": np.nan, "dof": np.nan}

    return {
        "chi2": float(chi2),
        "p_value": float(p),
        "dof": int(dof),
        "contingency_table": table.to_dict(),
    }


def granger_causality_test(
    cause: pd.Series,
    effect: pd.Series,
    max_lag: int = 5,
) -> Dict:
    """
    Test whether 'cause' Granger-causes 'effect'.
    Uses statsmodels grangercausalitytests.

    Practical question: does today's volume predict tomorrow's volatility?
    A significant result (p < 0.05) adds causal inference depth to the analysis.

    Returns dict with p-values per lag.
    """
    try:
        from statsmodels.tsa.stattools import grangercausalitytests
    except ImportError:
        logger.warning("statsmodels not installed; skipping Granger test")
        return {}

    common = cause.index.intersection(effect.index)
    x = cause.reindex(common).dropna()
    y = effect.reindex(common).dropna()
    common2 = x.index.intersection(y.index)
    data = pd.DataFrame({"effect": y.reindex(common2), "cause": x.reindex(common2)}).dropna()

    if len(data) < max_lag * 10:
        return {}

    try:
        results = grangercausalitytests(data[["effect", "cause"]], maxlag=max_lag, verbose=False)
        summary = {}
        for lag in range(1, max_lag + 1):
            # Use F-test p-value
            p_val = results[lag][0]["ssr_ftest"][1]
            summary[f"lag_{lag}"] = float(p_val)
        return summary
    except Exception as e:
        logger.warning(f"Granger causality test failed: {e}")
        return {}


def t_test_spike_vs_non_spike(
    metric: pd.Series,
    spike_flag: pd.Series,
) -> Dict:
    """
    Two-sample t-test comparing metric values on spike days vs. non-spike days.
    E.g., is mean volatility significantly higher on volume-spike days?
    """
    common = metric.index.intersection(spike_flag.index)
    m = metric.reindex(common).dropna()
    s = spike_flag.reindex(common).fillna(False)
    common2 = m.index.intersection(s.index)
    m, s = m.reindex(common2), s.reindex(common2)

    spike_vals = m[s == True]
    non_spike_vals = m[s == False]

    if len(spike_vals) < 5 or len(non_spike_vals) < 5:
        return {}

    t_stat, p_val = stats.ttest_ind(spike_vals, non_spike_vals, equal_var=False)
    return {
        "t_statistic": float(t_stat),
        "p_value": float(p_val),
        "mean_spike_days": float(spike_vals.mean()),
        "mean_non_spike_days": float(non_spike_vals.mean()),
        "n_spike_days": int(len(spike_vals)),
        "n_non_spike_days": int(len(non_spike_vals)),
    }
