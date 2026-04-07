"""
Page 5: Data Export
- Preview and download KPI data as CSV or Excel (Tableau-ready)
- Wide format (one row per date per ticker) and long format
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import io
import numpy as np
import pandas as pd
import streamlit as st

from config import TOP_TICKERS, INDEX_TICKER, SQLITE_PATH
from src.data_pipeline.storage import load_kpis, query_db
from dashboard.components.sidebar import render_date_filter
from dashboard.styles import inject_styles

st.set_page_config(page_title="Data Export", page_icon="📥", layout="wide")
inject_styles()
st.title("📥 Data Export")
st.caption("Download KPI data in Tableau-ready formats (CSV and Excel).")

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.header("Export Settings")
start_date, end_date = render_date_filter(default_days=365)

all_options = [INDEX_TICKER] + TOP_TICKERS
selected_tickers = st.sidebar.multiselect(
    "Tickers to Export",
    options=all_options,
    default=[INDEX_TICKER, "AAPL", "MSFT"],
)

KPI_COLS = {
    "Daily Return": "daily_return",
    "Cumulative Return": "cumulative_return",
    "Drawdown": "drawdown",
    "SMA 20": "sma_20",
    "SMA 50": "sma_50",
    "SMA 200": "sma_200",
    "EMA 12": "ema_12",
    "EMA 26": "ema_26",
    "Annualized Volatility": "annualized_volatility",
    "ATR 14": "atr_14",
    "Volume SMA 20": "volume_sma_20",
    "Relative Volume": "relative_volume",
    "Volume Spike": "volume_spike",
}

selected_kpi_labels = st.sidebar.multiselect(
    "KPIs to Export",
    options=list(KPI_COLS.keys()),
    default=list(KPI_COLS.keys()),
)
selected_kpi_cols = [KPI_COLS[k] for k in selected_kpi_labels]

export_format = st.sidebar.radio("Export Format", ["Long (Tableau-native)", "Wide (one ticker per column)"])

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def load_export_data(tickers, start, end, kpi_cols):
    frames = []
    for t in tickers:
        df = load_kpis(t, SQLITE_PATH)
        if df.empty:
            continue
        df.index = pd.to_datetime(df.index)
        df = df[(df.index.date >= start) & (df.index.date <= end)]
        available_cols = [c for c in kpi_cols if c in df.columns]
        df = df[available_cols].copy()
        df.insert(0, "ticker", t)
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames).reset_index().rename(columns={"index": "date"})


if not selected_tickers or not selected_kpi_cols:
    st.info("Select tickers and KPIs in the sidebar.")
    st.stop()

data = load_export_data(tuple(selected_tickers), start_date, end_date, tuple(selected_kpi_cols))

if data.empty:
    st.warning("No data found. Run `python scripts/run_pipeline.py` first.")
    st.stop()

# ---------------------------------------------------------------------------
# Format
# ---------------------------------------------------------------------------
if export_format == "Wide (one ticker per column)":
    if len(selected_kpi_cols) == 1:
        wide = data.pivot(index="date", columns="ticker", values=selected_kpi_cols[0])
        display_df = wide
    else:
        st.info("Wide format works best with a single KPI selected. Showing long format preview.")
        display_df = data
else:
    display_df = data

# ---------------------------------------------------------------------------
# Preview
# ---------------------------------------------------------------------------
st.subheader(f"Preview ({min(len(display_df), 500):,} of {len(display_df):,} rows)")
st.dataframe(display_df.head(500), use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Download buttons
# ---------------------------------------------------------------------------
st.subheader("Download")
col1, col2 = st.columns(2)

with col1:
    csv_data = display_df.to_csv(index=True)
    st.download_button(
        "📄 Download CSV",
        data=csv_data,
        file_name=f"sp500_kpis_{start_date}_{end_date}.csv",
        mime="text/csv",
        help="Clean CSV ready for Tableau, Excel, or other BI tools",
    )

with col2:
    # Excel with multiple sheets
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        data.to_excel(writer, sheet_name="KPI Data (Long)", index=False)

        # Add a correlations sheet if SPY data is present
        spy_data = data[data["ticker"] == INDEX_TICKER]
        if not spy_data.empty and len(selected_kpi_cols) > 1:
            num_cols = spy_data.select_dtypes(include=[np.number]).columns.tolist()
            if len(num_cols) > 1:
                corr = spy_data[num_cols].corr().round(4)
                corr.to_excel(writer, sheet_name="SPY KPI Correlations")

        # Summary stats sheet
        num_data = data.select_dtypes(include=[np.number])
        if not num_data.empty:
            summary = num_data.describe().round(4)
            summary.to_excel(writer, sheet_name="Summary Statistics")

    buffer.seek(0)
    st.download_button(
        "📊 Download Excel",
        data=buffer,
        file_name=f"sp500_kpis_{start_date}_{end_date}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        help="Multi-sheet Excel workbook: KPIs + correlations + summary stats",
    )

st.divider()

# ---------------------------------------------------------------------------
# Tableau import instructions
# ---------------------------------------------------------------------------
with st.expander("📌 How to Import into Tableau"):
    st.markdown("""
    **Option A: CSV (Recommended)**
    1. Download the CSV file above
    2. In Tableau Desktop/Public: `File → Connect to Data → Text File`
    3. Select the downloaded CSV
    4. The `ticker` column enables filtering by company
    5. Use `date` as the time dimension
    6. Drag any KPI column to build your visualization

    **Option B: Excel**
    1. Download the Excel file (contains 3 sheets: KPI Data, Correlations, Summary)
    2. In Tableau: `File → Connect to Data → Microsoft Excel`
    3. Use **Data Interpreter** for best results
    4. Join sheets via the `ticker + date` key if needed

    **Suggested Tableau Charts:**
    - **Line chart:** `date` on Columns, `daily_return` or `cumulative_return` on Rows, `ticker` on Color
    - **Volume spike highlight:** `date` on Columns, `volume` on Rows, `volume_spike` on Color
    - **Volatility heatmap:** `ticker` on Rows, `date` on Columns (weekly), `annualized_volatility` on Color
    - **Scatter:** `relative_volume` on X, `annualized_volatility` on Y — reproduces the r > 0.7 finding
    """)
