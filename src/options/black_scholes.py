"""
Black-Scholes options pricing model.

Computes theoretical option prices and all five Greeks for European-style options.
Uses log-normal assumption: dS = μS dt + σS dW

All inputs are annualized unless noted.
"""

import numpy as np
from scipy.stats import norm
from dataclasses import dataclass
from typing import Literal


@dataclass
class BSResult:
    """Full Black-Scholes output for one option contract."""
    option_type: str        # 'call' or 'put'
    price: float            # theoretical option price ($)
    delta: float            # ∂V/∂S  — directional exposure
    gamma: float            # ∂²V/∂S² — curvature of delta
    theta: float            # ∂V/∂t  — daily time decay ($)
    vega: float             # ∂V/∂σ  — per 1% change in IV ($)
    rho: float              # ∂V/∂r  — per 1% change in rate ($)
    intrinsic_value: float  # max(S-K, 0) for call, max(K-S, 0) for put
    time_value: float       # price - intrinsic
    breakeven: float        # price at expiry needed to profit
    d1: float
    d2: float


def black_scholes(
    S: float,           # spot price
    K: float,           # strike price
    T: float,           # time to expiry in DAYS (converted to years internally)
    sigma: float,       # annualized implied volatility (e.g. 0.20 = 20%)
    r: float = 0.05,    # risk-free rate (annualized, e.g. 0.05 = 5%)
    option_type: Literal["call", "put"] = "call",
) -> BSResult:
    """
    Compute Black-Scholes price and Greeks.

    Parameters
    ----------
    S     : Current stock price
    K     : Option strike price
    T     : Days to expiration
    sigma : Annualized volatility (e.g., 0.25 for 25%)
    r     : Risk-free rate (e.g., 0.05 for 5%)
    option_type : 'call' or 'put'

    Returns BSResult with price and all five Greeks.
    """
    T_years = max(T / 365.0, 1e-8)  # avoid div-by-zero at expiry

    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T_years) / (sigma * np.sqrt(T_years))
    d2 = d1 - sigma * np.sqrt(T_years)

    n_d1 = norm.pdf(d1)

    if option_type == "call":
        price = S * norm.cdf(d1) - K * np.exp(-r * T_years) * norm.cdf(d2)
        delta = norm.cdf(d1)
        rho = K * T_years * np.exp(-r * T_years) * norm.cdf(d2) * 0.01
        intrinsic = max(S - K, 0.0)
        breakeven = K + price
    else:
        price = K * np.exp(-r * T_years) * norm.cdf(-d2) - S * norm.cdf(-d1)
        delta = norm.cdf(d1) - 1.0
        rho = -K * T_years * np.exp(-r * T_years) * norm.cdf(-d2) * 0.01
        intrinsic = max(K - S, 0.0)
        breakeven = K - price

    gamma = n_d1 / (S * sigma * np.sqrt(T_years))

    # Theta: daily decay (divide annual by 365)
    theta_annual = (
        -(S * n_d1 * sigma) / (2 * np.sqrt(T_years))
        - r * K * np.exp(-r * T_years) * (norm.cdf(d2) if option_type == "call" else norm.cdf(-d2))
    )
    theta = theta_annual / 365.0  # per calendar day

    # Vega: price change per 1% move in vol
    vega = S * n_d1 * np.sqrt(T_years) * 0.01

    return BSResult(
        option_type=option_type,
        price=round(price, 4),
        delta=round(delta, 4),
        gamma=round(gamma, 6),
        theta=round(theta, 4),
        vega=round(vega, 4),
        rho=round(rho, 4),
        intrinsic_value=round(intrinsic, 4),
        time_value=round(price - intrinsic, 4),
        breakeven=round(breakeven, 2),
        d1=round(d1, 4),
        d2=round(d2, 4),
    )


def black_scholes_pair(
    S: float, K: float, T: float, sigma: float, r: float = 0.05
) -> tuple:
    """Return (call_result, put_result) together."""
    return black_scholes(S, K, T, sigma, r, "call"), black_scholes(S, K, T, sigma, r, "put")


def implied_volatility(
    market_price: float,
    S: float,
    K: float,
    T: float,
    r: float = 0.05,
    option_type: str = "call",
    tol: float = 1e-5,
    max_iter: int = 100,
) -> float:
    """
    Back out implied volatility from a market price using Newton-Raphson.
    Returns IV as a decimal (e.g. 0.25 = 25%). Returns NaN if no solution.
    """
    sigma = 0.3  # initial guess
    for _ in range(max_iter):
        result = black_scholes(S, K, T, sigma, r, option_type)
        diff = result.price - market_price
        if abs(diff) < tol:
            return sigma
        vega_raw = result.vega / 0.01  # undo the 0.01 scaling
        if abs(vega_raw) < 1e-10:
            break
        sigma -= diff / vega_raw
        if sigma <= 0:
            sigma = 1e-4
    return float("nan")
