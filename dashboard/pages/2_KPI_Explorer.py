"""
Page 2: KPI Explorer
- Multi-ticker, multi-KPI comparison
- Sortable latest-values table
- CSV download
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from config import TOP_TICKERS, INDEX_TICKER, SQLITE_PATH
from src.data_pipeline.storage import load_kpis, query_db
from dashboard.components.sidebar import render_date_filter
from dashboard.styles import inject_styles

st.set_page_config(page_title="KPI Explorer", page_icon="🔍", layout="wide")
inject_styles()
st.title("🔍 KPI Explorer")
st.caption("Compare financial KPIs across S&P 500 equities")

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.header("Filters")
start_date, end_date = render_date_filter(default_days=365)

all_options = [INDEX_TICKER] + TOP_TICKERS
selected_tickers = st.sidebar.multiselect(
    "Select Tickers",
    options=all_options,
    default=["SPY", "AAPL", "MSFT", "AMZN"],
)

KPI_OPTIONS = {
    "Daily Return (%)": "daily_return",
    "Cumulative Return (%)": "cumulative_return",
    "Drawdown (%)": "drawdown",
    "SMA 20": "sma_20",
    "SMA 50": "sma_50",
    "SMA 200": "sma_200",
    "EMA 12": "ema_12",
    "EMA 26": "ema_26",
    "Annualized Volatility (%)": "annualized_volatility",
    "ATR 14": "atr_14",
    "Relative Volume": "relative_volume",
}

selected_kpi_label = st.sidebar.selectbox("KPI to Chart", options=list(KPI_OPTIONS.keys()), index=1)
selected_kpi_col = KPI_OPTIONS[selected_kpi_label]

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def get_kpis_for_tickers(tickers, start, end):
    result = {}
    for t in tickers:
        df = load_kpis(t, SQLITE_PATH)
        if df.empty:
            continue
        df.index = pd.to_datetime(df.index)
        df = df[(df.index.date >= start) & (df.index.date <= end)]
        result[t] = df
    return result


kpi_data = get_kpis_for_tickers(tuple(selected_tickers), start_date, end_date)

if not kpi_data:
    st.warning("No data found. Run `python scripts/run_pipeline.py` first.")
    st.stop()

# ---------------------------------------------------------------------------
# Multi-ticker KPI chart
# ---------------------------------------------------------------------------
st.subheader(f"{selected_kpi_label} — Selected Tickers")

fig = go.Figure()
palette = px.colors.qualitative.Plotly
is_pct = "%" in selected_kpi_label or selected_kpi_col in ("daily_return", "cumulative_return", "drawdown", "annualized_volatility")

for i, (ticker, df) in enumerate(kpi_data.items()):
    if selected_kpi_col not in df.columns:
        continue
    y = df[selected_kpi_col] * 100 if is_pct else df[selected_kpi_col]
    fig.add_trace(go.Scatter(
        x=df.index, y=y,
        name=ticker,
        line=dict(color=palette[i % len(palette)], width=1.5),
    ))

y_title = selected_kpi_label
fig.update_layout(
    yaxis_title=y_title,
    template="plotly_dark",
    hovermode="x unified",
    legend=dict(orientation="h", y=1.02),
    margin=dict(l=40, r=20, t=30, b=20),
)
st.plotly_chart(fig, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Latest values table
# ---------------------------------------------------------------------------
st.subheader("Latest KPI Values")

rows = []
for ticker, df in kpi_data.items():
    if df.empty:
        continue
    r = df.iloc[-1]
    rows.append({
        "Ticker": ticker,
        "Daily Return": f"{float(r.get('daily_return', np.nan))*100:.2f}%" if r.get('daily_return') is not None else "—",
        "Cum. Return": f"{float(r.get('cumulative_return', np.nan))*100:.1f}%" if r.get('cumulative_return') is not None else "—",
        "Ann. Volatility": f"{float(r.get('annualized_volatility', np.nan))*100:.1f}%" if r.get('annualized_volatility') is not None else "—",
        "SMA 20": f"{float(r.get('sma_20', np.nan)):.2f}" if r.get('sma_20') is not None else "—",
        "SMA 50": f"{float(r.get('sma_50', np.nan)):.2f}" if r.get('sma_50') is not None else "—",
        "SMA 200": f"{float(r.get('sma_200', np.nan)):.2f}" if r.get('sma_200') is not None else "—",
        "Rel. Volume": f"{float(r.get('relative_volume', np.nan)):.2f}x" if r.get('relative_volume') is not None else "—",
        "Spike Today": "🔴 Yes" if r.get("volume_spike") else "No",
        "Drawdown": f"{float(r.get('drawdown', np.nan))*100:.1f}%" if r.get('drawdown') is not None else "—",
    })

if rows:
    table_df = pd.DataFrame(rows)
    st.dataframe(table_df, use_container_width=True, hide_index=True)

st.divider()

# ---------------------------------------------------------------------------
# Download filtered data
# ---------------------------------------------------------------------------
st.subheader("Download Data")
export_rows = []
for ticker, df in kpi_data.items():
    df_export = df.copy()
    df_export["ticker"] = ticker  # overwrite if column already exists from SELECT *
    export_rows.append(df_export)

if export_rows:
    export_df = pd.concat(export_rows)
    csv = export_df.to_csv()
    st.download_button(
        "Download KPI Data (CSV)",
        data=csv,
        file_name="sp500_kpis.csv",
        mime="text/csv",
    )
