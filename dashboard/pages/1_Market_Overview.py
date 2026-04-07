"""
Page 1: Market Overview
- SPY price with SMA overlays
- Volume bar chart (spike highlights)
- Sector daily returns heatmap
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import streamlit as st

from config import INDEX_TICKER, SQLITE_PATH, TOP_TICKERS
from src.data_pipeline.storage import load_kpis, load_prices, query_db
from src.utils.constants import SECTOR_MAP
from dashboard.components.charts import (
    price_with_sma_chart,
    volume_chart,
    cumulative_returns_chart,
    sector_heatmap,
)
from dashboard.components.kpi_cards import format_pct
from dashboard.components.sidebar import render_date_filter, render_ma_selector
from dashboard.styles import inject_styles

st.set_page_config(page_title="Market Overview", page_icon="📈", layout="wide")
inject_styles()
st.title("📈 Market Overview")
st.caption("S&P 500 index (SPY) price, volume, and sector performance")

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.header("Filters")
start_date, end_date = render_date_filter(default_days=365)
sma_windows = render_ma_selector()

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def get_spy_data(start, end):
    df = load_kpis(INDEX_TICKER, SQLITE_PATH)
    if df.empty:
        return df
    df.index = pd.to_datetime(df.index)
    return df[(df.index.date >= start) & (df.index.date <= end)]


@st.cache_data(ttl=3600)
def get_spy_prices(start, end):
    df = load_prices(INDEX_TICKER, SQLITE_PATH)
    if df.empty:
        return df
    df.index = pd.to_datetime(df.index)
    # Rename columns for chart compatibility
    df.columns = [c.title() for c in df.columns]
    return df[(df.index.date >= start) & (df.index.date <= end)]


@st.cache_data(ttl=3600)
def get_sector_returns(start, end):
    """Compute avg daily return per sector, resampled weekly."""
    try:
        all_kpis = query_db(
            "SELECT date, ticker, daily_return FROM kpis ORDER BY date", SQLITE_PATH
        )
        if all_kpis.empty:
            return pd.DataFrame()
        all_kpis["date"] = pd.to_datetime(all_kpis["date"])
        all_kpis = all_kpis[(all_kpis["date"].dt.date >= start) & (all_kpis["date"].dt.date <= end)]
        all_kpis["sector"] = all_kpis["ticker"].map(SECTOR_MAP).fillna("Other")
        all_kpis = all_kpis[all_kpis["sector"] != "Index"]

        # Weekly average return by sector
        all_kpis = all_kpis.set_index("date")
        sector_weekly = (
            all_kpis.groupby([pd.Grouper(freq="W"), "sector"])["daily_return"]
            .mean()
            .unstack("sector")
            .fillna(0)
        )
        return sector_weekly.tail(52)  # last 52 weeks
    except Exception:
        return pd.DataFrame()


spy_kpis = get_spy_data(start_date, end_date)
spy_prices = get_spy_prices(start_date, end_date)

if spy_kpis.empty:
    st.warning("No data found. Run `python scripts/run_pipeline.py` first.")
    st.stop()

# Merge KPIs into price df for charting
if not spy_prices.empty:
    for col in ["sma_20", "sma_50", "sma_200", "volume_spike", "volume_sma_20"]:
        col_title = col.replace("_", " ").title().replace(" ", "_")
        # Map from KPI df
        if col in spy_kpis.columns:
            spy_prices[col_title] = spy_kpis[col].reindex(spy_prices.index)
    # Ensure SMA column names match chart expectations
    for w in [20, 50, 200]:
        kpi_col = f"sma_{w}"
        chart_col = f"SMA_{w}"
        if kpi_col in spy_kpis.columns:
            spy_prices[chart_col] = spy_kpis[kpi_col].reindex(spy_prices.index)
    if "volume_spike" in spy_kpis.columns:
        spy_prices["Volume_Spike"] = spy_kpis["volume_spike"].reindex(spy_prices.index)
    if "volume_sma_20" in spy_kpis.columns:
        spy_prices["Volume_SMA_20"] = spy_kpis["volume_sma_20"].reindex(spy_prices.index)

# ---------------------------------------------------------------------------
# KPI Cards
# ---------------------------------------------------------------------------
latest = spy_kpis.iloc[-1]
prev = spy_kpis.iloc[-2] if len(spy_kpis) > 1 else latest

c1, c2, c3, c4 = st.columns(4)
with c1:
    cum_ret = latest.get("cumulative_return", np.nan)
    st.metric("Period Return", format_pct(cum_ret), delta=format_pct(latest.get("daily_return")))
with c2:
    vol = latest.get("annualized_volatility", np.nan)
    st.metric("Annualized Volatility", f"{float(vol)*100:.1f}%" if vol and not np.isnan(float(vol)) else "—")
with c3:
    spikes = int(spy_kpis["volume_spike"].sum()) if "volume_spike" in spy_kpis.columns else 0
    st.metric("Volume Spike Days", str(spikes))
with c4:
    if not spy_prices.empty:
        latest_price = spy_prices["Close"].iloc[-1] if "Close" in spy_prices.columns else "—"
        prev_price = spy_prices["Close"].iloc[-2] if len(spy_prices) > 1 and "Close" in spy_prices.columns else None
        delta_price = f"${float(latest_price)-float(prev_price):.2f}" if prev_price else None
        st.metric("SPY Price", f"${float(latest_price):.2f}" if latest_price != "—" else "—", delta=delta_price)
    else:
        st.metric("SPY Price", "—")

st.divider()

# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
if not spy_prices.empty:
    st.subheader("SPY Price & Volume")
    fig = price_with_sma_chart(spy_prices, INDEX_TICKER, sma_windows)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Price data not available.")

# Cumulative return
st.subheader("SPY Cumulative Return")
if "cumulative_return" in spy_kpis.columns:
    cum_series = spy_kpis["cumulative_return"].rename("SPY")
    fig2 = cumulative_returns_chart({"SPY": cum_series})
    st.plotly_chart(fig2, use_container_width=True)

# Sector heatmap
st.subheader("Sector Returns Heatmap (Weekly Average)")
sector_df = get_sector_returns(start_date, end_date)
if not sector_df.empty:
    fig3 = sector_heatmap(sector_df)
    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info("Sector data not available — run the pipeline with multiple tickers.")
