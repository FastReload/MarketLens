"""
Implied Volatility metrics derived from VIX and historical volatility.

Key metrics for options traders:
  - IV Rank: where current VIX sits in its 52-week range (0-100)
  - IV Percentile: % of past 252 days where VIX was lower than today
  - HV vs IV comparison: is the market "over-pricing" or "under-pricing" realized risk?
  - Volatility Cone: realized HV at multiple lookback windows
  - Expected Move: 1-sigma price band implied by current vol
"""

import numpy as np
import pandas as pd
from typing import Dict


# ---------------------------------------------------------------------------
# IV Rank & Percentile
# ---------------------------------------------------------------------------

def compute_iv_rank(
    vix_series: pd.Series,
    lookback: int = 252,
) -> pd.Series:
    """
    IV Rank = (current VIX - 52w low) / (52w high - 52w low) × 100

    Interpretation:
      0   = lowest IV in the past year → options are cheap → buy premium strategies
      100 = highest IV in the past year → options are expensive → sell premium strategies
      > 50 → elevated IV, selling premium (covered calls, CSPs, strangles) is attractive
    """
    rolling_min = vix_series.rolling(lookback, min_periods=lookback // 2).min()
    rolling_max = vix_series.rolling(lookback, min_periods=lookback // 2).max()
    iv_rank = 100 * (vix_series - rolling_min) / (rolling_max - rolling_min + 1e-8)
    return iv_rank.rename("IV_Rank")


def compute_iv_percentile(
    vix_series: pd.Series,
    lookback: int = 252,
) -> pd.Series:
    """
    IV Percentile = % of past `lookback` days where VIX was BELOW today's VIX.

    More robust than IV Rank when a single extreme spike distorts the range.
    Both metrics together give a fuller picture.
    """
    def _pct(window):
        if len(window) < 2:
            return np.nan
        current = window.iloc[-1]
        return 100.0 * (window.iloc[:-1] < current).mean()

    return vix_series.rolling(lookback, min_periods=lookback // 2).apply(
        _pct, raw=False
    ).rename("IV_Percentile")


def compute_hv_iv_ratio(
    hv_series: pd.Series,
    vix_series: pd.Series,
) -> pd.Series:
    """
    HV/IV ratio (also called "vol spread").
    > 1: realized vol > implied → market underestimated risk → options were "cheap"
    < 1: realized vol < implied → market overestimated risk → sellers profited
    Historically this ratio is < 1 (implied vol premium), meaning selling premium
    is the edge over time.
    """
    common = hv_series.index.intersection(vix_series.index)
    # VIX is expressed as %, HV from rolling std is also annualized %
    iv_decimal = vix_series.reindex(common) / 100.0
    hv_decimal = hv_series.reindex(common)
    return (hv_decimal / (iv_decimal + 1e-8)).rename("HV_IV_Ratio")


# ---------------------------------------------------------------------------
# Volatility Cone
# ---------------------------------------------------------------------------

def compute_volatility_cone(
    returns: pd.Series,
    windows: list = None,
    quantiles: list = None,
) -> pd.DataFrame:
    """
    Volatility Cone: realized HV at multiple lookback windows.

    For each window, computes the historical distribution of annualized rolling HV.
    Returns a DataFrame with percentile rows and window columns.

    Options use: shows where current volatility sits relative to history
    for each expiration timeframe. Helps choose the right expiry.

    Example output:
                  10d    20d    30d    60d   90d  180d
    min         0.08   0.09   0.10   0.11  0.12  0.13
    25th pct    0.12   0.13   0.14   0.15  0.15  0.16
    median      0.17   0.17   0.18   0.18  0.18  0.19
    75th pct    0.23   0.22   0.21   0.20  0.20  0.20
    max         0.78   0.65   0.58   0.52  0.48  0.44
    current     0.15   0.16   0.17   0.18  0.18  0.19
    """
    if windows is None:
        windows = [10, 20, 30, 60, 90, 180]
    if quantiles is None:
        quantiles = [0, 0.25, 0.50, 0.75, 1.0]

    cone = {}
    for w in windows:
        rolling_hv = returns.rolling(w, min_periods=w).std() * np.sqrt(252)
        valid = rolling_hv.dropna()
        stats = {
            f"p{int(q*100)}": valid.quantile(q) for q in quantiles
        }
        stats["current"] = float(valid.iloc[-1]) if len(valid) else np.nan
        cone[f"{w}d"] = stats

    df = pd.DataFrame(cone).T
    df.index.name = "Window"
    return df


# ---------------------------------------------------------------------------
# Expected Move
# ---------------------------------------------------------------------------

def compute_expected_move(
    spot: float,
    sigma: float,
    days: int = 30,
    confidence: float = 0.68,
) -> dict:
    """
    Expected move based on volatility — the range implied by a 1-sigma move.

    confidence = 0.68 → ±1σ (68% probability the price stays within this range)
    confidence = 0.95 → ±2σ (95% probability)

    This is exactly what options market makers use to price at-the-money straddles.
    ATM straddle price ≈ 0.68 × spot × sigma × sqrt(T/252)

    Returns dict with: move_dollar, move_pct, upper, lower, straddle_approx
    """
    from scipy.stats import norm
    z = norm.ppf((1 + confidence) / 2)
    sigma_period = sigma * np.sqrt(days / 252)
    move_pct = z * sigma_period
    move_dollar = spot * move_pct

    return {
        "spot": spot,
        "sigma_annualized": sigma,
        "days": days,
        "confidence": confidence,
        "move_pct": move_pct,
        "move_dollar": move_dollar,
        "upper": spot + move_dollar,
        "lower": spot - move_dollar,
        "straddle_approx": 0.68 * spot * sigma_period,  # rough ATM straddle estimate
    }


def compute_expected_move_series(
    price_series: pd.Series,
    hv_series: pd.Series,
    days: int = 30,
) -> pd.DataFrame:
    """
    Rolling expected move over time — adds upper/lower bands to the price chart.
    Returns DataFrame with Upper_Band and Lower_Band columns aligned to price index.
    """
    common = price_series.index.intersection(hv_series.index)
    S = price_series.reindex(common)
    hv = hv_series.reindex(common)

    sigma_period = hv * np.sqrt(days / 252)
    move = S * 0.68 * sigma_period

    return pd.DataFrame({
        "Price": S,
        "Upper_Band": S + move,
        "Lower_Band": S - move,
        "Expected_Move_Pct": sigma_period * 0.68 * 100,
    }, index=common)


# ---------------------------------------------------------------------------
# Strategy signal
# ---------------------------------------------------------------------------

def options_strategy_signal(iv_rank: float, hv_iv_ratio: float = None) -> dict:
    """
    Simple rules-based options strategy recommendation based on IV Rank.

    This does NOT constitute financial advice. It illustrates the quantitative
    framework options traders use to select strategy type.

    IV Rank > 50 → vol is expensive → favor selling premium (net short vega)
    IV Rank < 20 → vol is cheap → favor buying premium (net long vega)
    20-50 → neutral → directional or spread strategies
    """
    strategies = {
        "high_iv": ["Short Strangle", "Iron Condor", "Covered Call", "Cash-Secured Put"],
        "neutral_iv": ["Vertical Spread (debit or credit)", "Calendar Spread", "Diagonal Spread"],
        "low_iv": ["Long Straddle", "Long Strangle", "Debit Spread", "LEAPS"],
    }

    if iv_rank >= 50:
        regime = "High IV (Sell Premium)"
        recommended = strategies["high_iv"]
        color = "🔴"
        rationale = (
            f"IV Rank {iv_rank:.0f}/100 — options are expensive relative to the past year. "
            "Premium sellers have statistical edge. Focus on theta-positive strategies "
            "with defined risk (iron condors, credit spreads) or undefined risk (strangles) "
            "with strict management rules."
        )
    elif iv_rank >= 20:
        regime = "Neutral IV"
        recommended = strategies["neutral_iv"]
        color = "🟡"
        rationale = (
            f"IV Rank {iv_rank:.0f}/100 — options are fairly priced. "
            "Directional plays via vertical spreads reduce IV sensitivity. "
            "Calendar spreads benefit if vol stays stable."
        )
    else:
        regime = "Low IV (Buy Premium)"
        recommended = strategies["low_iv"]
        color = "🟢"
        rationale = (
            f"IV Rank {iv_rank:.0f}/100 — options are cheap relative to the past year. "
            "Long premium strategies have better expected value. Straddles and LEAPS "
            "benefit if realized moves exceed what's priced in."
        )

    return {
        "regime": regime,
        "color": color,
        "recommended_strategies": recommended,
        "rationale": rationale,
        "iv_rank": iv_rank,
    }
