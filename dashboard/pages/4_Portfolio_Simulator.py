"""
Page 4: Portfolio Simulator
- Ticker selection with weight sliders
- Portfolio value over time vs. SPY benchmark
- Risk-adjusted metrics: Sharpe, Sortino, max drawdown, CAGR
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import streamlit as st

from config import TOP_TICKERS, INDEX_TICKER, SQLITE_PATH, DEFAULT_PORTFOLIO, DEFAULT_INITIAL_CAPITAL
from src.data_pipeline.storage import query_db
from src.kpi.portfolio import (
    simulate_portfolio,
    compute_portfolio_summary,
    build_returns_matrix,
)
from dashboard.components.charts import portfolio_value_chart, drawdown_chart, cumulative_returns_chart
from dashboard.components.kpi_cards import format_pct
from dashboard.components.sidebar import render_date_filter
from dashboard.styles import inject_styles

st.set_page_config(page_title="Portfolio Simulator", page_icon="💼", layout="wide")
inject_styles()
st.title("💼 Portfolio Simulator")
st.caption("Build a custom portfolio and analyze risk-adjusted returns vs. SPY benchmark.")

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.header("Portfolio Settings")
start_date, end_date = render_date_filter(default_days=3 * 365)

initial_capital = st.sidebar.number_input(
    "Initial Capital ($)",
    min_value=1_000,
    max_value=10_000_000,
    value=int(DEFAULT_INITIAL_CAPITAL),
    step=10_000,
)

available_tickers = [INDEX_TICKER] + TOP_TICKERS
selected_tickers = st.sidebar.multiselect(
    "Portfolio Tickers",
    options=available_tickers,
    default=list(DEFAULT_PORTFOLIO.keys()),
    max_selections=10,
)

# ---------------------------------------------------------------------------
# Weight sliders
# ---------------------------------------------------------------------------
st.sidebar.subheader("Weights")
weights = {}
remaining = 100.0
for i, t in enumerate(selected_tickers):
    default_w = int(DEFAULT_PORTFOLIO.get(t, 1.0 / max(len(selected_tickers), 1)) * 100)
    w = st.sidebar.slider(f"{t} (%)", 0, 100, value=default_w, step=5)
    weights[t] = w / 100.0
    remaining -= w

total_w = sum(weights.values())
if abs(total_w - 1.0) > 0.01:
    st.sidebar.warning(f"Weights sum to {total_w*100:.0f}% (will be normalized to 100%)")

# ---------------------------------------------------------------------------
# Load returns data
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def get_all_returns(tickers, start, end):
    frames = {}
    for t in tickers:
        df = query_db(
            "SELECT date, daily_return FROM kpis WHERE ticker = ? ORDER BY date",
            SQLITE_PATH, (t,)
        )
        if df.empty:
            continue
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date")
        df = df[(df.index.date >= start) & (df.index.date <= end)]
        frames[t] = df["daily_return"]
    if not frames:
        return pd.DataFrame()
    return pd.DataFrame(frames).dropna(how="all")


if not selected_tickers:
    st.info("Select at least one ticker in the sidebar.")
    st.stop()

all_tickers_needed = list(set(selected_tickers + [INDEX_TICKER]))
returns_df = get_all_returns(tuple(all_tickers_needed), start_date, end_date)

if returns_df.empty:
    st.warning("No data found. Run `python scripts/run_pipeline.py` first.")
    st.stop()

# ---------------------------------------------------------------------------
# Simulate portfolio
# ---------------------------------------------------------------------------
portfolio_df = simulate_portfolio(
    returns_df,
    weights=weights,
    initial_capital=float(initial_capital),
)

# SPY benchmark
spy_returns = returns_df[[INDEX_TICKER]].rename(columns={INDEX_TICKER: "SPY"}) if INDEX_TICKER in returns_df.columns else pd.DataFrame()
benchmark_df = simulate_portfolio(spy_returns, {"SPY": 1.0}, initial_capital=float(initial_capital)) if not spy_returns.empty else None

summary = compute_portfolio_summary(portfolio_df)

# ---------------------------------------------------------------------------
# Summary metrics
# ---------------------------------------------------------------------------
c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    st.metric("Total Return", format_pct(summary.get("total_return")))
with c2:
    cagr = summary.get("cagr")
    st.metric("CAGR", f"{cagr*100:.2f}%" if cagr and not np.isnan(cagr) else "—")
with c3:
    sharpe = summary.get("sharpe_ratio")
    st.metric("Sharpe Ratio", f"{sharpe:.2f}" if sharpe and not np.isnan(sharpe) else "—", help="Risk-free rate = 4%")
with c4:
    sortino = summary.get("sortino_ratio")
    st.metric("Sortino Ratio", f"{sortino:.2f}" if sortino and not np.isnan(sortino) else "—")
with c5:
    mdd = summary.get("max_drawdown")
    st.metric("Max Drawdown", f"{mdd*100:.1f}%" if mdd and not np.isnan(mdd) else "—", delta_color="inverse")
with c6:
    final_val = summary.get("final_value")
    gain = final_val - float(initial_capital) if final_val else None
    st.metric(
        "Final Value",
        f"${final_val:,.0f}" if final_val else "—",
        delta=f"${gain:+,.0f}" if gain else None,
    )

st.divider()

# ---------------------------------------------------------------------------
# Portfolio value chart
# ---------------------------------------------------------------------------
st.subheader("Portfolio Value vs. SPY Benchmark")
fig_port = portfolio_value_chart(portfolio_df, benchmark_df, float(initial_capital))
st.plotly_chart(fig_port, use_container_width=True)

# ---------------------------------------------------------------------------
# Drawdown chart
# ---------------------------------------------------------------------------
st.subheader("Drawdown")
col_a, col_b = st.columns(2)
with col_a:
    fig_dd = drawdown_chart(portfolio_df["Drawdown"], "Portfolio")
    st.plotly_chart(fig_dd, use_container_width=True)
with col_b:
    if benchmark_df is not None:
        fig_dd_spy = drawdown_chart(benchmark_df["Drawdown"], "SPY")
        st.plotly_chart(fig_dd_spy, use_container_width=True)

# ---------------------------------------------------------------------------
# Cumulative returns comparison
# ---------------------------------------------------------------------------
st.subheader("Cumulative Returns: Portfolio vs. Individual Holdings")
cum_dict = {"Portfolio": portfolio_df["Cumulative_Return"]}
if benchmark_df is not None:
    cum_dict["SPY"] = benchmark_df["Cumulative_Return"]
for t in selected_tickers:
    if t in returns_df.columns:
        cum = (1 + returns_df[t].fillna(0)).cumprod() - 1
        cum_dict[t] = cum
fig_cum = cumulative_returns_chart(cum_dict, "Cumulative Returns")
st.plotly_chart(fig_cum, use_container_width=True)

# ---------------------------------------------------------------------------
# Current allocation
# ---------------------------------------------------------------------------
st.subheader("Portfolio Allocation")
alloc_df = pd.DataFrame(
    [{"Ticker": t, "Weight": f"{w*100:.1f}%"} for t, w in weights.items() if w > 0]
)
st.dataframe(alloc_df, use_container_width=True, hide_index=True)
