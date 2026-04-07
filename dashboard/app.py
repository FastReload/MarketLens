"""
MarketLens — S&P 500 Financial KPI Dashboard
Run: streamlit run dashboard/app.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import streamlit as st

from config import INDEX_TICKER, SQLITE_PATH
from src.data_pipeline.storage import load_kpis
from dashboard.styles import inject_styles, badge

st.set_page_config(
    page_title="MarketLens",
    page_icon="🔭",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_styles()

# ---------------------------------------------------------------------------
# Sidebar branding
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        """
        <div style="padding: 0.5rem 0 1rem 0;">
            <div style="font-size:1.1rem;font-weight:800;color:#E2E8F0;letter-spacing:-0.02em">
                🔭 MarketLens
            </div>
            <div style="font-size:0.72rem;color:#64748B;margin-top:0.2rem">
                S&P 500 KPI Analytics Platform
            </div>
        </div>
        <hr style="border-color:#2D3148;margin:0 0 1rem 0">
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div style="font-size:0.72rem;color:#64748B;padding:0.5rem 0">
        NAVIGATION
        </div>
        """,
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Load SPY summary
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def load_index_summary():
    try:
        df = load_kpis(INDEX_TICKER, SQLITE_PATH)
        return df if not df.empty else None
    except Exception:
        return None

spy = load_index_summary()

# ---------------------------------------------------------------------------
# Hero banner
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
        <div style="display:flex;align-items:center;gap:0.75rem;margin-bottom:0.5rem">
            <span style="font-size:2rem">📊</span>
            <div>
                <div style="font-size:1.6rem;font-weight:800;color:#F1F5F9;letter-spacing:-0.03em;line-height:1.1">
                    MarketLens
                </div>
                <div style="font-size:0.85rem;color:#94A3B8;margin-top:0.3rem">
                    10 KPIs · 50 Equities · 5 Years of Data · Real-time Analysis
                </div>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Top KPI row
# ---------------------------------------------------------------------------
c1, c2, c3, c4, c5 = st.columns(5)

if spy is not None and not spy.empty:
    idx = spy.index if hasattr(spy.index, 'year') else pd.to_datetime(spy.index)
    spy.index = idx
    latest = spy.iloc[-1]

    ytd_mask = spy.index.year == spy.index[-1].year
    ytd_ret = (
        float(spy["cumulative_return"].iloc[-1] - spy.loc[ytd_mask, "cumulative_return"].iloc[0])
        if "cumulative_return" in spy.columns and ytd_mask.any() else None
    )
    cur_vol = float(latest.get("annualized_volatility", np.nan))
    total_ret = float(spy["cumulative_return"].iloc[-1]) if "cumulative_return" in spy.columns else None
    spikes = int(spy["volume_spike"].sum()) if "volume_spike" in spy.columns else 0

    with c1:
        st.metric("SPY YTD Return", f"{ytd_ret*100:.2f}%" if ytd_ret is not None else "—",
                  delta=f"{ytd_ret*100:.2f}%" if ytd_ret is not None else None)
    with c2:
        st.metric("Annualized Volatility", f"{cur_vol*100:.1f}%" if not np.isnan(cur_vol) else "—")
    with c3:
        st.metric("5-Year Total Return", f"{total_ret*100:.1f}%" if total_ret else "—")
    with c4:
        st.metric("Volume Spike Days (5Y)", f"{spikes:,}")
    with c5:
        vix_df = load_kpis("^VIX", SQLITE_PATH)
        if not vix_df.empty:
            vix_val = float(vix_df["close"].iloc[-1]) if "close" in vix_df.columns else None
            st.metric("VIX (Latest)", f"{vix_val:.1f}" if vix_val else "—",
                      help="CBOE 30-day implied volatility index")
        else:
            st.metric("VIX (Latest)", "—")
else:
    for col in [c1, c2, c3, c4, c5]:
        with col:
            st.metric("—", "Run pipeline →")

st.divider()

# ---------------------------------------------------------------------------
# Two-column: nav guide + key finding
# ---------------------------------------------------------------------------
left, right = st.columns([1.1, 0.9])

with left:
    st.subheader("Dashboard Pages")
    pages = [
        ("📈", "Market Overview", "SPY price with SMA overlays, volume spikes, sector heatmap"),
        ("🔍", "KPI Explorer", "Compare 10 KPIs across any S&P 500 ticker with CSV export"),
        ("🔗", "Correlation Analysis", "Volume–volatility correlation with Granger causality"),
        ("💼", "Portfolio Simulator", "Build custom portfolios with Sharpe, Sortino, drawdown"),
        ("📥", "Data Export", "Tableau-ready CSV + Excel with multi-sheet workbook"),
        ("📐", "Options Analytics", "IV Rank, Vol Cone, Black-Scholes pricer, Greeks"),
    ]
    for icon, title, desc in pages:
        st.markdown(
            f"""
            <div style="display:flex;align-items:flex-start;gap:0.75rem;padding:0.65rem 0.85rem;
                        background:#1A1D27;border:1px solid #2D3148;border-radius:8px;margin-bottom:0.4rem;
                        transition:border-color 0.2s">
                <span style="font-size:1.1rem;margin-top:0.05rem">{icon}</span>
                <div>
                    <div style="font-weight:600;color:#E2E8F0;font-size:0.9rem">{title}</div>
                    <div style="color:#64748B;font-size:0.77rem;margin-top:0.1rem">{desc}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

with right:
    st.subheader("Key Findings")
    findings = [
        ("🔗", "Strong Volume–Volatility Correlation",
         "Spearman r = 0.66 (p < 1e-150) between log(Volume) and intraday range on SPY 5Y data. "
         "High-volume days consistently co-occur with elevated realized volatility."),
        ("📐", "IV Premium is Systematic",
         "VIX exceeds 20-day realized volatility >70% of the time on SPY — "
         "the documented seller's edge in options markets."),
        ("💼", "Portfolio Risk Attribution",
         "Sharpe, Sortino, CAGR, and max drawdown tracked continuously vs. SPY benchmark "
         "across any custom weight allocation."),
    ]
    for icon, title, desc in findings:
        st.markdown(
            f"""
            <div style="background:linear-gradient(135deg,#1A1D27,#1E2235);
                        border:1px solid #2D3148;border-left:3px solid #3B82F6;
                        border-radius:8px;padding:0.8rem 1rem;margin-bottom:0.5rem">
                <div style="font-weight:600;color:#E2E8F0;font-size:0.88rem;margin-bottom:0.2rem">
                    {icon} {title}
                </div>
                <div style="color:#94A3B8;font-size:0.78rem;line-height:1.5">{desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("Quick Start")
    st.code(
        "# 1. Fetch data + compute KPIs\npython scripts/run_pipeline.py\n\n"
        "# 2. Launch dashboard\nstreamlit run dashboard/app.py\n\n"
        "# 3. Export for Tableau\npython scripts/export_for_tableau.py",
        language="bash",
    )

st.divider()

# ---------------------------------------------------------------------------
# Tech stack row
# ---------------------------------------------------------------------------
st.subheader("Tech Stack")
stack = [
    ("🐍", "Python 3.11+", "Core language"),
    ("🗄", "SQLite + CSV", "Dual storage"),
    ("📡", "yfinance", "Market data"),
    ("📊", "Streamlit", "Dashboard"),
    ("📉", "Plotly", "Charts"),
    ("📐", "scipy / statsmodels", "Statistics"),
    ("📋", "Tableau", "BI export"),
]
tcols = st.columns(len(stack))
for col, (icon, name, desc) in zip(tcols, stack):
    with col:
        st.markdown(
            f"""
            <div style="text-align:center;padding:0.75rem 0.5rem;
                        background:#1A1D27;border:1px solid #2D3148;border-radius:8px">
                <div style="font-size:1.4rem">{icon}</div>
                <div style="font-size:0.82rem;font-weight:600;color:#E2E8F0;margin-top:0.3rem">{name}</div>
                <div style="font-size:0.7rem;color:#64748B">{desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div style="margin-top:2rem;padding-top:1rem;border-top:1px solid #2D3148;
                text-align:center;color:#334155;font-size:0.72rem">
        MarketLens · S&P 500 Financial KPI Dashboard · Built with Python, Streamlit & Plotly ·
        Data via Yahoo Finance (yfinance)
    </div>
    """,
    unsafe_allow_html=True,
)
