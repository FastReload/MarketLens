"""
Page 6: Options Analytics
For traders who use options — the most actionable quantitative framework:

  1. IV Rank & Percentile (VIX-based) → strategy selection signal
  2. HV vs IV comparison → vol premium / discount over time
  3. Volatility Cone → choose the right expiration
  4. Black-Scholes Pricer + Greeks calculator
  5. Expected Move calculator → 1σ and 2σ price bands
  6. Strategy recommendation signal
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import streamlit as st

from config import SQLITE_PATH, TOP_TICKERS, INDEX_TICKER, RISK_FREE_RATE
from src.data_pipeline.storage import load_kpis, load_prices, query_db
from src.options.black_scholes import black_scholes, black_scholes_pair
from src.options.iv_metrics import (
    compute_iv_rank,
    compute_iv_percentile,
    compute_hv_iv_ratio,
    compute_volatility_cone,
    compute_expected_move,
    compute_expected_move_series,
    options_strategy_signal,
)
from dashboard.components.sidebar import render_date_filter
from dashboard.styles import inject_styles

st.set_page_config(page_title="Options Analytics", page_icon="📐", layout="wide")
inject_styles()
st.title("📐 Options Analytics")
st.caption(
    "Quantitative framework for options traders: IV rank, volatility cone, "
    "Black-Scholes pricer, and expected move bands."
)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.header("Settings")
start_date, end_date = render_date_filter(default_days=2 * 365)
ticker = st.sidebar.selectbox(
    "Underlying Ticker",
    options=[INDEX_TICKER] + TOP_TICKERS[:20],
    index=0,
)

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def load_options_data(t, start, end):
    """Load KPIs, prices, and VIX for options analysis."""
    kpis = load_kpis(t, SQLITE_PATH)
    prices = load_prices(t, SQLITE_PATH)

    if not kpis.empty:
        kpis.index = pd.to_datetime(kpis.index)
        kpis = kpis[(kpis.index.date >= start) & (kpis.index.date <= end)]
    if not prices.empty:
        prices.index = pd.to_datetime(prices.index)
        prices.columns = [c.title() for c in prices.columns]
        prices = prices[(prices.index.date >= start) & (prices.index.date <= end)]

    # Load VIX
    vix_df = load_kpis("^VIX", SQLITE_PATH)
    if not vix_df.empty:
        vix_df.index = pd.to_datetime(vix_df.index)
        vix_series = vix_df["close"] if "close" in vix_df.columns else pd.Series(dtype=float)
        if vix_series.empty and not vix_df.empty:
            vix_series = vix_df.iloc[:, 0]
    else:
        vix_series = pd.Series(dtype=float)

    # Also try loading VIX prices
    vix_prices = load_prices("^VIX", SQLITE_PATH)
    if not vix_prices.empty:
        vix_prices.index = pd.to_datetime(vix_prices.index)
        vix_prices.columns = [c.title() for c in vix_prices.columns]
        vix_series = vix_prices["Close"].dropna() if "Close" in vix_prices.columns else vix_series

    vix_filtered = vix_series[(vix_series.index.date >= start) & (vix_series.index.date <= end)] if not vix_series.empty else vix_series

    return kpis, prices, vix_filtered


kpis, prices, vix = load_options_data(ticker, start_date, end_date)

if kpis.empty or prices.empty:
    st.warning("No data. Run `python scripts/run_pipeline.py` first.")
    st.stop()

# Current values
spot = float(prices["Close"].iloc[-1]) if not prices.empty else 100.0
hv_col = "annualized_volatility"
current_hv = float(kpis[hv_col].iloc[-1]) if hv_col in kpis.columns else 0.20
current_vix = float(vix.iloc[-1]) / 100.0 if not vix.empty else current_hv

# HV and IV series (align dates)
hv_series = kpis[hv_col].dropna() if hv_col in kpis.columns else pd.Series(dtype=float)
iv_series = (vix / 100.0) if not vix.empty else hv_series.rename("IV")

# ---------------------------------------------------------------------------
# ① IV Rank + Percentile + Strategy Signal
# ---------------------------------------------------------------------------
st.header("① IV Rank & Strategy Signal")

vix_pct = vix if not vix.empty else pd.Series(dtype=float)
if not vix_pct.empty:
    iv_rank_series = compute_iv_rank(vix_pct, lookback=252)
    iv_pct_series = compute_iv_percentile(vix_pct, lookback=252)
    current_iv_rank = float(iv_rank_series.iloc[-1]) if not iv_rank_series.empty else 50.0
    current_iv_pct = float(iv_pct_series.iloc[-1]) if not iv_pct_series.empty else 50.0
else:
    current_iv_rank, current_iv_pct = 50.0, 50.0
    iv_rank_series = pd.Series(dtype=float)

signal = options_strategy_signal(current_iv_rank)

# Signal banner
st.markdown(
    f"### {signal['color']} {signal['regime']}  \n"
    f"{signal['rationale']}"
)

c1, c2, c3, c4 = st.columns(4)
with c1:
    vix_label = f"{current_vix*100:.1f}%" if not vix.empty else "—"
    st.metric("Current VIX (IV Proxy)", vix_label,
              help="VIX = CBOE 30-day implied volatility for S&P 500 options")
with c2:
    st.metric("IV Rank", f"{current_iv_rank:.0f} / 100",
              help="0 = cheapest options in 1 year, 100 = most expensive")
with c3:
    st.metric("IV Percentile", f"{current_iv_pct:.0f}th",
              help="% of past 252 days where VIX was lower than today")
with c4:
    st.metric("Current HV (20d)", f"{current_hv*100:.1f}%",
              help="Realized historical volatility (annualized)")

# Strategy table
st.markdown("**Strategies indicated by this IV environment:**")
strat_cols = st.columns(len(signal["recommended_strategies"]))
strat_info = {
    "Short Strangle": "Sell OTM call + put. Profits if price stays in range.",
    "Iron Condor": "Defined-risk short strangle. Best at IV Rank > 50.",
    "Covered Call": "Own stock, sell OTM call. Reduces cost basis.",
    "Cash-Secured Put": "Sell put with cash secured. Bullish income strategy.",
    "Long Straddle": "Buy ATM call + put. Profits from large moves.",
    "Long Strangle": "Buy OTM call + put. Cheaper than straddle, needs bigger move.",
    "Debit Spread": "Buy spread. Directional with defined max loss.",
    "LEAPS": "Long-dated options. Low IV = cheap long-term exposure.",
    "Vertical Spread (debit or credit)": "Directional with capped profit/loss.",
    "Calendar Spread": "Sell near-term, buy far-term. Profits from stable vol.",
    "Diagonal Spread": "Calendar + strike difference. Flexible directional.",
}
for col, strat in zip(strat_cols, signal["recommended_strategies"]):
    with col:
        st.info(f"**{strat}**\n\n{strat_info.get(strat, '')}")

st.divider()

# ---------------------------------------------------------------------------
# ② HV vs IV Chart
# ---------------------------------------------------------------------------
st.header("② Historical Volatility vs. Implied Volatility (VIX)")

fig_hv_iv = go.Figure()

if not hv_series.empty:
    fig_hv_iv.add_trace(go.Scatter(
        x=hv_series.index, y=hv_series * 100,
        name=f"{ticker} HV (20d)", line=dict(color="#1f77b4", width=1.5),
    ))

if not iv_series.empty:
    common_idx = hv_series.index.intersection(iv_series.index)
    fig_hv_iv.add_trace(go.Scatter(
        x=iv_series.index, y=iv_series * 100,
        name="VIX (Implied Vol)", line=dict(color="#ff7f0e", width=1.5, dash="dot"),
    ))

    # Shade IV premium / discount
    if not hv_series.empty and len(common_idx) > 0:
        hv_c = hv_series.reindex(common_idx) * 100
        iv_c = iv_series.reindex(common_idx) * 100
        fig_hv_iv.add_trace(go.Scatter(
            x=common_idx, y=iv_c,
            fill="tonexty",
            fillcolor="rgba(255,127,14,0.1)",
            line=dict(color="rgba(0,0,0,0)"),
            showlegend=False,
            name="IV Premium",
        ))

fig_hv_iv.update_layout(
    title=f"{ticker}: Realized HV vs. VIX Implied Volatility",
    yaxis_title="Volatility (%)",
    template="plotly_dark",
    hovermode="x unified",
    legend=dict(orientation="h", y=1.02),
    margin=dict(l=40, r=20, t=50, b=20),
)
st.plotly_chart(fig_hv_iv, use_container_width=True)

col_a, col_b = st.columns(2)
with col_a:
    if not hv_series.empty and not iv_series.empty:
        common = hv_series.index.intersection(iv_series.index)
        hv_iv_ratio = compute_hv_iv_ratio(hv_series, iv_series.reindex(common))
        avg_ratio = float(hv_iv_ratio.mean())
        st.metric(
            "Avg HV/IV Ratio (period)",
            f"{avg_ratio:.3f}",
            help="< 1 = IV usually exceeds realized vol (sellers' edge). Historically ~0.80-0.90 for SPY."
        )
with col_b:
    iv_premium_days = (iv_series > hv_series.reindex(iv_series.index).fillna(0)).sum() if not iv_series.empty and not hv_series.empty else 0
    total = len(iv_series.dropna())
    if total > 0:
        st.metric(
            "Days where IV > HV",
            f"{iv_premium_days:,} / {total:,} ({iv_premium_days/total*100:.0f}%)",
            help="Most of the time, options overestimate realized moves — the seller's edge."
        )

st.divider()

# ---------------------------------------------------------------------------
# ③ Volatility Cone
# ---------------------------------------------------------------------------
st.header("③ Volatility Cone")
st.caption(
    "Historical distribution of realized volatility at each lookback window. "
    "Use this to benchmark current vol and select expiration timeframes."
)

returns = prices["Close"].pct_change().dropna() if not prices.empty else pd.Series(dtype=float)

if not returns.empty and len(returns) > 200:
    cone_df = compute_volatility_cone(returns)

    # Plot cone
    fig_cone = go.Figure()
    windows = cone_df.index.tolist()
    x = [w.replace("d", "") + "d" for w in windows]

    palette = {"p0": "#d62728", "p25": "#ff7f0e", "p50": "#1f77b4", "p75": "#ff7f0e", "p100": "#d62728"}

    for col_name, label, dash in [
        ("p0", "Min", "dot"), ("p25", "25th Pct", "dash"),
        ("p50", "Median", "solid"), ("p75", "75th Pct", "dash"), ("p100", "Max", "dot")
    ]:
        if col_name in cone_df.columns:
            fig_cone.add_trace(go.Scatter(
                x=x, y=cone_df[col_name] * 100,
                name=label,
                line=dict(color=palette.get(col_name, "#888"), dash=dash, width=1.5),
                mode="lines+markers",
            ))

    if "current" in cone_df.columns:
        fig_cone.add_trace(go.Scatter(
            x=x, y=cone_df["current"] * 100,
            name="Current HV",
            line=dict(color="#2ca02c", width=3),
            mode="lines+markers",
            marker=dict(size=10),
        ))

    fig_cone.update_layout(
        title=f"{ticker} Volatility Cone",
        xaxis_title="Lookback Window",
        yaxis_title="Annualized Volatility (%)",
        template="plotly_dark",
        legend=dict(orientation="h"),
        margin=dict(l=40, r=20, t=50, b=20),
    )
    st.plotly_chart(fig_cone, use_container_width=True)

    # Table
    display_cone = (cone_df * 100).round(1)
    display_cone.columns = [c.replace("p", "P").replace("current", "Current") for c in display_cone.columns]
    st.dataframe(display_cone.style.format("{:.1f}%"), use_container_width=True)
    st.caption(
        "**How to use:** If current HV (green) is near the median, vol is 'normal.' "
        "Near the max → expect mean reversion, consider selling vol. "
        "Near the min → cheap vol environment, consider buying premium."
    )
else:
    st.info("Not enough data for volatility cone (need > 200 trading days).")

st.divider()

# ---------------------------------------------------------------------------
# ④ Expected Move Calculator
# ---------------------------------------------------------------------------
st.header("④ Expected Move")
st.caption("The 1σ and 2σ price range implied by current volatility — what options are 'pricing in.'")

em_col1, em_col2 = st.columns([1, 2])
with em_col1:
    em_days = st.slider("Days to expiration", 1, 180, 30)
    em_sigma = st.number_input(
        "Volatility (annualized %)",
        min_value=1.0,
        max_value=200.0,
        value=round(current_hv * 100, 1),
        step=0.5,
        help="Defaults to current 20-day HV. Override with VIX or custom IV."
    )
    em_use_vix = st.checkbox("Use VIX instead", value=False)
    if em_use_vix and current_vix > 0:
        em_sigma = current_vix * 100

em_result_1s = compute_expected_move(spot, em_sigma / 100, em_days, 0.68)
em_result_2s = compute_expected_move(spot, em_sigma / 100, em_days, 0.95)

with em_col2:
    mc1, mc2, mc3 = st.columns(3)
    with mc1:
        st.metric("Current Price", f"${spot:.2f}")
        st.metric("±1σ Move ($)", f"±${em_result_1s['move_dollar']:.2f}")
        st.metric("±2σ Move ($)", f"±${em_result_2s['move_dollar']:.2f}")
    with mc2:
        st.metric("±1σ Range", f"${em_result_1s['lower']:.2f} – ${em_result_1s['upper']:.2f}")
        st.metric("±1σ Move (%)", f"±{em_result_1s['move_pct']*100:.1f}%")
        st.metric("Approx ATM Straddle", f"${em_result_1s['straddle_approx']:.2f}",
                  help="0.68 × S × σ × √(T/252). Rough ATM straddle price estimate.")
    with mc3:
        st.metric("±2σ Range", f"${em_result_2s['lower']:.2f} – ${em_result_2s['upper']:.2f}")
        st.metric("±2σ Move (%)", f"±{em_result_2s['move_pct']*100:.1f}%")
        st.metric("σ used", f"{em_sigma:.1f}%")

# Expected move band chart on price history
if not prices.empty and not hv_series.empty:
    em_bands = compute_expected_move_series(prices["Close"], hv_series.reindex(prices.index).fillna(method="ffill"), days=em_days)
    fig_em = go.Figure()
    fig_em.add_trace(go.Scatter(x=em_bands.index, y=em_bands["Price"], name="Price",
                                line=dict(color="#1f77b4", width=2)))
    fig_em.add_trace(go.Scatter(x=em_bands.index, y=em_bands["Upper_Band"], name="+1σ Band",
                                line=dict(color="#2ca02c", width=1, dash="dot"), opacity=0.7))
    fig_em.add_trace(go.Scatter(x=em_bands.index, y=em_bands["Lower_Band"], name="-1σ Band",
                                fill="tonexty", fillcolor="rgba(44,160,44,0.1)",
                                line=dict(color="#2ca02c", width=1, dash="dot"), opacity=0.7))
    fig_em.update_layout(
        title=f"{ticker} Price with ±1σ Expected Move Bands ({em_days}d)",
        yaxis_title="Price ($)",
        template="plotly_dark",
        hovermode="x unified",
        margin=dict(l=40, r=20, t=50, b=20),
    )
    st.plotly_chart(fig_em, use_container_width=True)
    st.caption(
        "Green bands = ±1σ rolling expected move. "
        "Price should stay inside ~68% of the time. "
        "Breaches above/below signal above-expected realized vol."
    )

st.divider()

# ---------------------------------------------------------------------------
# ⑤ Black-Scholes Pricer + Greeks
# ---------------------------------------------------------------------------
st.header("⑤ Black-Scholes Options Pricer + Greeks")
st.caption(
    "European-style pricing model. "
    "Enter contract parameters to get theoretical price and all five Greeks."
)

bs_col1, bs_col2 = st.columns([1, 1])

with bs_col1:
    st.subheader("Contract Inputs")
    bs_spot = st.number_input("Spot Price (S)", value=round(spot, 2), step=0.50, min_value=0.01)
    bs_strike = st.number_input("Strike Price (K)", value=round(spot * 1.0, 2), step=0.50, min_value=0.01)
    bs_dte = st.slider("Days to Expiration (DTE)", 1, 730, 30)
    bs_vol = st.number_input("Implied Volatility (%)", value=round(current_hv * 100, 1), step=0.5, min_value=0.1, max_value=500.0)
    bs_rate = st.number_input("Risk-Free Rate (%)", value=round(RISK_FREE_RATE * 100, 1), step=0.1, min_value=0.0, max_value=20.0)
    bs_type = st.radio("Option Type", ["call", "put"], horizontal=True)

    call_result, put_result = black_scholes_pair(
        S=bs_spot,
        K=bs_strike,
        T=bs_dte,
        sigma=bs_vol / 100.0,
        r=bs_rate / 100.0,
    )
    result = call_result if bs_type == "call" else put_result

with bs_col2:
    st.subheader("Theoretical Output")

    otm_pct = ((bs_strike - bs_spot) / bs_spot * 100) if bs_type == "call" else ((bs_spot - bs_strike) / bs_spot * 100)
    moneyness = "ATM" if abs(otm_pct) < 1 else (f"{'OTM' if otm_pct > 0 else 'ITM'} {abs(otm_pct):.1f}%")

    r1, r2, r3 = st.columns(3)
    with r1:
        st.metric("Theoretical Price", f"${result.price:.4f}")
        st.metric("Intrinsic Value", f"${result.intrinsic_value:.4f}")
        st.metric("Time Value", f"${result.time_value:.4f}")
    with r2:
        st.metric("Breakeven at Expiry", f"${result.breakeven:.2f}")
        st.metric("Moneyness", moneyness)
        st.metric("d1 / d2", f"{result.d1:.3f} / {result.d2:.3f}")
    with r3:
        st.metric("Contracts = $1,000 notional", f"{int(1000 / max(result.price * 100, 0.01))} contracts")

    st.subheader("The Greeks")
    g1, g2, g3 = st.columns(3)
    with g1:
        st.metric("Delta (Δ)", f"{result.delta:.4f}",
                  help="$ change in option price per $1 move in underlying. Call: 0→1, Put: -1→0")
        st.metric("Gamma (Γ)", f"{result.gamma:.6f}",
                  help="Rate of change of delta per $1 move. High gamma = delta changes fast.")
    with g2:
        st.metric("Theta (Θ)", f"${result.theta:.4f}/day",
                  help="Daily time decay in $ per day. This is what option sellers earn.")
        st.metric("Vega (ν)", f"${result.vega:.4f} per 1% IV",
                  help="$ change per 1% rise in implied volatility. Long options = long vega.")
    with g3:
        st.metric("Rho (ρ)", f"${result.rho:.4f} per 1% rate",
                  help="$ change per 1% rise in risk-free rate.")
        st.metric("Theta/Vega Ratio", f"{abs(result.theta/result.vega):.4f}" if result.vega != 0 else "—",
                  help="Daily decay relative to vol exposure. Higher = more decay per unit of vol risk.")

st.divider()

# ---------------------------------------------------------------------------
# ⑥ Greeks Sensitivity (P&L profile)
# ---------------------------------------------------------------------------
st.header("⑥ P&L Profile at Expiry")

price_range = np.linspace(bs_spot * 0.7, bs_spot * 1.3, 300)
if bs_type == "call":
    pnl = np.maximum(price_range - bs_strike, 0) - result.price
else:
    pnl = np.maximum(bs_strike - price_range, 0) - result.price

fig_pnl = go.Figure()
fig_pnl.add_trace(go.Scatter(
    x=price_range, y=pnl * 100,  # per contract = × 100 shares
    name=f"{'Long' if True else 'Short'} {bs_type.title()} @ ${bs_strike}",
    line=dict(color="#1f77b4", width=2),
    fill="tozeroy",
    fillcolor="rgba(31,119,180,0.15)",
))
fig_pnl.add_hline(y=0, line_dash="dash", line_color="#888")
fig_pnl.add_vline(x=bs_spot, line_dash="dot", line_color="#ff7f0e",
                  annotation_text=f"Current: ${bs_spot:.2f}")
fig_pnl.add_vline(x=result.breakeven, line_dash="dot", line_color="#2ca02c",
                  annotation_text=f"Breakeven: ${result.breakeven:.2f}")
fig_pnl.update_layout(
    title=f"P&L at Expiry: Long {bs_type.title()} K={bs_strike} (per contract, 100 shares)",
    xaxis_title="Price at Expiry ($)",
    yaxis_title="P&L per Contract ($)",
    template="plotly_dark",
    margin=dict(l=40, r=20, t=50, b=20),
)
st.plotly_chart(fig_pnl, use_container_width=True)

# Greeks vs. price (delta profile)
deltas = []
gammas = []
for p in price_range:
    r_temp = black_scholes(p, bs_strike, bs_dte, bs_vol / 100.0, bs_rate / 100.0, bs_type)
    deltas.append(r_temp.delta)
    gammas.append(r_temp.gamma)

fig_greeks = make_subplots(rows=1, cols=2, subplot_titles=["Delta vs. Price", "Gamma vs. Price"])
fig_greeks.add_trace(go.Scatter(x=price_range, y=deltas, name="Delta",
                                line=dict(color="#1f77b4")), row=1, col=1)
fig_greeks.add_trace(go.Scatter(x=price_range, y=gammas, name="Gamma",
                                line=dict(color="#ff7f0e")), row=1, col=2)
for col in [1, 2]:
    fig_greeks.add_vline(x=bs_spot, line_dash="dot", line_color="#888", row=1, col=col)
    fig_greeks.add_vline(x=bs_strike, line_dash="dash", line_color="#2ca02c",
                         annotation_text="Strike", row=1, col=col)
fig_greeks.update_layout(
    template="plotly_dark",
    height=350,
    showlegend=False,
    margin=dict(l=40, r=20, t=50, b=20),
)
st.plotly_chart(fig_greeks, use_container_width=True)
st.caption(
    "Delta profile shows how directional exposure changes as price moves. "
    "Gamma peaks at-the-money — that's why ATM options are most sensitive to price movements."
)
