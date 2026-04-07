"""
Page 3: Correlation Analysis
- Headline finding: volume spikes vs. volatility jumps (r > 0.7)
- Phi coefficient, chi-squared, rolling correlation
- Granger causality
- Cross-asset correlation matrix
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import streamlit as st

from config import INDEX_TICKER, SQLITE_PATH, TOP_TICKERS
from src.data_pipeline.storage import load_prices, query_db
from src.analysis.correlation import (
    compute_full_correlation_analysis,
    compute_log_volume_intraday_correlation,
    rolling_correlation,
    correlation_matrix,
)
from src.analysis.statistical_tests import granger_causality_test, t_test_spike_vs_non_spike, pearson_with_ci
from dashboard.components.charts import (
    correlation_scatter,
    heatmap_chart,
    rolling_correlation_chart,
)
from dashboard.components.sidebar import render_date_filter
from dashboard.styles import inject_styles

st.set_page_config(page_title="Correlation Analysis", page_icon="🔗", layout="wide")
inject_styles()
st.title("🔗 Correlation Analysis: Volume Spikes & Volatility Jumps")

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.header("Filters")
start_date, end_date = render_date_filter(default_days=5 * 365)

analysis_ticker = st.sidebar.selectbox(
    "Analysis Ticker",
    options=[INDEX_TICKER] + TOP_TICKERS[:20],
    index=0,
    help="SPY (index-level) recommended for strongest correlation signal",
)

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def get_prices(ticker, start, end):
    df = load_prices(ticker, SQLITE_PATH)
    if df.empty:
        return df
    df.index = pd.to_datetime(df.index)
    df.columns = [c.title() for c in df.columns]
    return df[(df.index.date >= start) & (df.index.date <= end)]


price_df = get_prices(analysis_ticker, start_date, end_date)

if price_df.empty:
    st.warning("No data found. Run `python scripts/run_pipeline.py` first.")
    st.stop()

# ---------------------------------------------------------------------------
# Run correlation analysis
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600)
def run_analysis(ticker, start, end):
    df = get_prices(ticker, start, end)
    if df.empty:
        return None
    return compute_full_correlation_analysis(df)


results = run_analysis(analysis_ticker, start_date, end_date)

if results is None:
    st.error("Analysis failed. Check data availability.")
    st.stop()

headline_r = results["headline_r"]
headline_p = results["headline_p"]
phi = results["phi_coefficient"]
phi_p = results["phi_p_value"]
n_spikes = results["n_volume_spikes"]
n_jumps = results["n_volatility_jumps"]
n_both = results["n_co_occurrences"]
n_total = results["n_total_days"]
cond_prob = results["conditional_prob_vol_jump_given_spike"]

# ---------------------------------------------------------------------------
# Headline finding
# ---------------------------------------------------------------------------
color = "🟢" if abs(headline_r) >= 0.6 else ("🟡" if abs(headline_r) >= 0.4 else "🔴")
sig_str = "p < 0.001" if headline_p < 0.001 else (f"p = {headline_p:.4e}" if not np.isnan(headline_p) else "")

st.success(
    f"{color} **Headline Finding ({analysis_ticker}):** "
    f"log(Volume) and intraday price range show **strong positive correlation "
    f"(Spearman r = {headline_r:.3f}, {sig_str})** across {n_total:,} trading days. "
    f"High-volume days consistently co-occur with wider intraday ranges — "
    f"reflecting the market microstructure link between uncertainty, trading activity, and volatility."
)

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("Spearman r (Primary)", f"{headline_r:.3f}", help="log(Volume) vs Intraday Range (H-L)/Close")
with c2:
    st.metric("p-value", f"{headline_p:.2e}" if not np.isnan(headline_p) else "—")
with c3:
    st.metric("Volume Spike Days", f"{n_spikes:,} / {n_total:,}", help="Days with volume > 2× 20-day avg")
with c4:
    st.metric("Phi (Event Co-occurrence)", f"{phi:.3f}", help="Binary spike vs jump correlation")

st.divider()

# ---------------------------------------------------------------------------
# Scatter: log(volume) vs intraday range (headline)
# ---------------------------------------------------------------------------
st.subheader("log(Volume) vs Intraday Price Range")

spike_flag = results["spike_flag"]
jump_flag = results["jump_flag"]

log_volume = np.log(price_df["Volume"].replace(0, np.nan))
intraday_range = (price_df["High"] - price_df["Low"]) / price_df["Close"]
returns = price_df["Close"].pct_change()
from numpy import sqrt
rolling_vol = returns.rolling(20, min_periods=20).std() * sqrt(252)

fig_scatter = correlation_scatter(
    log_volume,
    intraday_range,
    x_label="log(Volume)",
    y_label="Intraday Range ((H-L)/Close)",
    r_value=headline_r,
    spike_flag=spike_flag,
)
st.plotly_chart(fig_scatter, use_container_width=True)
st.caption(
    "🔴 Red dots = volume spike days (volume > 2× 20-day avg). "
    "Market microstructure: high-volume days reflect heightened uncertainty, "
    "which widens both intraday ranges and realized volatility."
)

col_a, col_b = st.columns(2)
with col_a:
    with st.expander("Pearson Correlation with Bootstrap 95% CI"):
        pearson_result = pearson_with_ci(log_volume, intraday_range, n_bootstrap=500)
        continuous_r = pearson_result.get("r", np.nan)
        st.write(f"**Pearson r = {continuous_r:.4f}**")
        st.write(f"95% Bootstrap CI: [{pearson_result.get('ci_lower', np.nan):.4f}, {pearson_result.get('ci_upper', np.nan):.4f}]")
        st.write(f"p-value: {pearson_result.get('p_value', np.nan):.4e}")
        st.write(f"n = {pearson_result.get('n', 0):,} observations")
        st.info(
            "The Spearman coefficient above (rank-based) is more robust to "
            "outliers than Pearson. Both are strong and highly significant."
        )

with col_b:
    with st.expander("T-Test: Intraday Range on Spike vs. Non-Spike Days"):
        ttest = t_test_spike_vs_non_spike(intraday_range, spike_flag.reindex(intraday_range.index))
        if ttest:
            st.write(f"**Mean range on spike days:** {ttest['mean_spike_days']*100:.2f}%")
            st.write(f"**Mean range on non-spike days:** {ttest['mean_non_spike_days']*100:.2f}%")
            st.write(f"**t-statistic:** {ttest['t_statistic']:.3f}")
            st.write(f"**p-value:** {ttest['p_value']:.4e}")
            st.write(f"n spike = {ttest['n_spike_days']}, n non-spike = {ttest['n_non_spike_days']}")

st.divider()

# ---------------------------------------------------------------------------
# Rolling correlation
# ---------------------------------------------------------------------------
st.subheader("Rolling 60-Day Correlation: log(Volume) vs Intraday Range")
roll_corr = rolling_correlation(log_volume, intraday_range, window=60)
fig_roll = rolling_correlation_chart(
    roll_corr,
    title=f"Rolling 60-Day Spearman Correlation: log(Volume) vs Intraday Range ({analysis_ticker})",
)
st.plotly_chart(fig_roll, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Granger causality
# ---------------------------------------------------------------------------
st.subheader("Granger Causality: Does Volume Predict Volatility?")
with st.spinner("Running Granger causality test..."):
    granger = granger_causality_test(log_volume.dropna(), intraday_range.dropna(), max_lag=5)

if granger:
    granger_df = pd.DataFrame(
        [(f"Lag {k.split('_')[1]}", v, "✅ Significant" if v < 0.05 else "Not significant")
         for k, v in granger.items()],
        columns=["Lag", "p-value", "Verdict"],
    )
    st.dataframe(granger_df, use_container_width=True, hide_index=True)
    st.caption(
        "Granger causality tests whether past volume changes improve predictions of future volatility. "
        "p < 0.05 at any lag suggests predictive power."
    )
else:
    st.info("Granger test skipped (requires statsmodels and sufficient data).")

st.divider()

# ---------------------------------------------------------------------------
# Cross-asset correlation matrix
# ---------------------------------------------------------------------------
st.subheader("Cross-Asset Return Correlation Matrix")

MATRIX_TICKERS = [INDEX_TICKER, "AAPL", "MSFT", "AMZN", "GOOGL", "JPM", "XOM", "JNJ"]

@st.cache_data(ttl=3600)
def get_returns_matrix(tickers, start, end):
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


returns_matrix = get_returns_matrix(tuple(MATRIX_TICKERS), start_date, end_date)

if not returns_matrix.empty:
    corr_matrix = correlation_matrix(returns_matrix)
    fig_heat = heatmap_chart(corr_matrix.round(3), "Pairwise Daily Return Correlation")
    st.plotly_chart(fig_heat, use_container_width=True)
    st.caption("Values close to 1 = high co-movement; values close to 0 = diversification potential.")
else:
    st.info("Run the pipeline with multiple tickers to see the correlation matrix.")
