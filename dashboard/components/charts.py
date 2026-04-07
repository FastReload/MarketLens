"""Reusable Plotly chart builder functions."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# Design tokens aligned with styles.py
BG_DARK  = "#0F1117"
BG_CARD  = "#141720"
BG_PANEL = "#1A1D27"
BORDER   = "#2D3148"
GRID     = "#1E2235"

COLORS = {
    "primary":   "#3B82F6",
    "secondary": "#F59E0B",
    "success":   "#10B981",
    "danger":    "#EF4444",
    "purple":    "#8B5CF6",
    "spike":     "#EF4444",
    "sma_20": "#F59E0B",
    "sma_50": "#8B5CF6",
    "sma_200": "#10B981",
}

BASE_LAYOUT = dict(
    paper_bgcolor=BG_CARD,
    plot_bgcolor=BG_CARD,
    font=dict(family="Inter, system-ui, sans-serif", color="#CBD5E1", size=12),
    xaxis=dict(
        gridcolor=GRID, zeroline=False,
        showline=True, linecolor=BORDER,
        tickfont=dict(color="#64748B", size=11),
    ),
    yaxis=dict(
        gridcolor=GRID, zeroline=False,
        showline=True, linecolor=BORDER,
        tickfont=dict(color="#64748B", size=11),
    ),
    margin=dict(l=52, r=20, t=52, b=44),
    hoverlabel=dict(bgcolor="#1E2235", bordercolor="#3B82F6", font_size=12, font_color="#E2E8F0"),
    legend=dict(
        bgcolor="rgba(0,0,0,0)", bordercolor=BORDER,
        font=dict(color="#94A3B8", size=11),
        orientation="h", y=1.04, x=0,
    ),
)

def _apply_base(fig: go.Figure, title: str = "") -> go.Figure:
    layout = dict(BASE_LAYOUT)
    if title:
        layout["title"] = dict(text=title, font=dict(size=14, color="#E2E8F0", weight=700), x=0, pad=dict(l=0))
    fig.update_layout(**layout)
    return fig


def price_with_sma_chart(
    df: pd.DataFrame,
    ticker: str,
    sma_windows: list = None,
) -> go.Figure:
    """Price candlestick or close line with SMA overlays."""
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        row_heights=[0.7, 0.3],
        subplot_titles=[f"{ticker} Price", "Volume"],
    )

    # Price line
    fig.add_trace(
        go.Scatter(
            x=df.index, y=df["Close"],
            name="Close",
            line=dict(color=COLORS["primary"], width=1.5),
        ),
        row=1, col=1,
    )

    # SMA overlays
    sma_colors = {"SMA_20": COLORS["sma_20"], "SMA_50": COLORS["sma_50"], "SMA_200": COLORS["sma_200"]}
    for window in (sma_windows or []):
        col_name = f"SMA_{window}"
        if col_name in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df.index, y=df[col_name],
                    name=col_name,
                    line=dict(color=sma_colors.get(col_name, "#888"), width=1, dash="dot"),
                    opacity=0.8,
                ),
                row=1, col=1,
            )

    # Volume bars, highlight spikes
    spike_col = "Volume_Spike" if "Volume_Spike" in df.columns else None
    if spike_col:
        bar_colors = [COLORS["spike"] if v else "#334155" for v in df[spike_col]]
    else:
        bar_colors = "#334155"

    fig.add_trace(
        go.Bar(x=df.index, y=df["Volume"], name="Volume", marker_color=bar_colors, opacity=0.85),
        row=2, col=1,
    )

    _apply_base(fig, f"{ticker} — Price & Volume")
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(rangeslider_visible=False)
    fig.update_xaxes(gridcolor=GRID, linecolor=BORDER)
    fig.update_yaxes(gridcolor=GRID, linecolor=BORDER)
    return fig


def volume_chart(df: pd.DataFrame, ticker: str, highlight_spikes: bool = True) -> go.Figure:
    """Volume bar chart with optional spike highlights and 20-day average overlay."""
    fig = go.Figure()

    if highlight_spikes and "Volume_Spike" in df.columns:
        bar_colors = [COLORS["spike"] if v else "#334155" for v in df["Volume_Spike"]]
    else:
        bar_colors = "#334155"

    fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="Volume", marker_color=bar_colors, opacity=0.85))

    if "Volume_SMA_20" in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["Volume_SMA_20"],
            name="20-Day Avg", line=dict(color=COLORS["secondary"], width=1.5),
        ))

    _apply_base(fig, f"{ticker} — Volume (🔴 = spike)")
    fig.update_layout(hovermode="x unified")
    return fig


def cumulative_returns_chart(returns_dict: dict, title: str = "Cumulative Returns") -> go.Figure:
    """
    Line chart of cumulative returns for multiple tickers.
    returns_dict: {ticker: pd.Series of cumulative returns}
    """
    PALETTE = ["#3B82F6", "#F59E0B", "#10B981", "#EF4444", "#8B5CF6",
               "#EC4899", "#06B6D4", "#84CC16", "#F97316", "#6366F1"]
    fig = go.Figure()
    for i, (ticker, series) in enumerate(returns_dict.items()):
        fig.add_trace(go.Scatter(
            x=series.index,
            y=series * 100,
            name=ticker,
            line=dict(color=PALETTE[i % len(PALETTE)], width=1.8),
        ))
    _apply_base(fig, title)
    fig.update_layout(yaxis_title="Cumulative Return (%)", hovermode="x unified")
    return fig


def correlation_scatter(
    x: pd.Series,
    y: pd.Series,
    x_label: str,
    y_label: str,
    r_value: float = None,
    spike_flag: pd.Series = None,
) -> go.Figure:
    """Scatter plot with regression line. Optionally color spike days."""
    common = x.index.intersection(y.index)
    xv = x.reindex(common).dropna()
    yv = y.reindex(common).dropna()
    common2 = xv.index.intersection(yv.index)
    xv, yv = xv.reindex(common2), yv.reindex(common2)

    if spike_flag is not None:
        sf = spike_flag.reindex(common2).fillna(False)
        colors = [COLORS["spike"] if v else COLORS["primary"] for v in sf]
    else:
        colors = COLORS["primary"]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=xv, y=yv,
        mode="markers",
        marker=dict(color=colors, size=4, opacity=0.6),
        name="Daily observations",
    ))

    # Regression line
    try:
        m, b = np.polyfit(xv.values, yv.values, 1)
        x_range = np.linspace(xv.min(), xv.max(), 100)
        fig.add_trace(go.Scatter(
            x=x_range, y=m * x_range + b,
            mode="lines",
            line=dict(color=COLORS["secondary"], width=2, dash="dash"),
            name=f"Trend (r={r_value:.3f})" if r_value is not None else "Trend",
        ))
    except Exception:
        pass

    chart_title = f"{x_label} vs {y_label}"
    if r_value is not None:
        chart_title += f"  ·  Spearman r = {r_value:.3f}"
    _apply_base(fig, chart_title)
    fig.update_layout(xaxis_title=x_label, yaxis_title=y_label)
    return fig


def heatmap_chart(matrix_df: pd.DataFrame, title: str = "Correlation Matrix") -> go.Figure:
    """Interactive correlation heatmap."""
    fig = go.Figure(data=go.Heatmap(
        z=matrix_df.values,
        x=matrix_df.columns.tolist(),
        y=matrix_df.index.tolist(),
        colorscale=[
            [0.0, "#EF4444"], [0.25, "#F97316"], [0.5, "#1E2235"],
            [0.75, "#3B82F6"], [1.0, "#06B6D4"]
        ],
        zmid=0, zmin=-1, zmax=1,
        text=matrix_df.round(2).values,
        texttemplate="%{text}",
        hoverongaps=False,
        colorbar=dict(
            tickfont=dict(color="#94A3B8"),
            outlinecolor=BORDER,
            bgcolor=BG_PANEL,
        ),
    ))
    _apply_base(fig, title)
    fig.update_layout(height=max(400, 44 * len(matrix_df)))
    return fig


def portfolio_value_chart(
    portfolio_df: pd.DataFrame,
    benchmark_df: pd.DataFrame = None,
    initial_capital: float = 100_000,
) -> go.Figure:
    """Portfolio value over time with optional SPY benchmark."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=portfolio_df.index,
        y=portfolio_df["Portfolio_Value"],
        name="Portfolio",
        line=dict(color=COLORS["primary"], width=2),
        fill="tozeroy",
        fillcolor="rgba(59,130,246,0.08)",
    ))
    if benchmark_df is not None and "Cumulative_Return" in benchmark_df.columns:
        bench_val = initial_capital * (1 + benchmark_df["Cumulative_Return"])
        fig.add_trace(go.Scatter(
            x=bench_val.index, y=bench_val,
            name="SPY Benchmark",
            line=dict(color=COLORS["secondary"], width=1.5, dash="dot"),
        ))
    fig.add_hline(
        y=initial_capital, line_dash="dash",
        line_color="#475569",
        annotation_text="Initial Capital",
        annotation_font_color="#64748B",
    )
    _apply_base(fig, "Portfolio Value Over Time")
    fig.update_layout(yaxis_title="Value ($)", hovermode="x unified")
    return fig


def drawdown_chart(drawdown_series: pd.Series, label: str = "Portfolio") -> go.Figure:
    """Drawdown chart (area below zero)."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=drawdown_series.index,
        y=drawdown_series * 100,
        name=f"{label} Drawdown",
        fill="tozeroy",
        fillcolor="rgba(239,68,68,0.15)",
        line=dict(color=COLORS["danger"], width=1.2),
    ))
    _apply_base(fig, f"{label} — Drawdown (%)")
    fig.update_layout(yaxis_title="Drawdown (%)", hovermode="x unified")
    return fig


def rolling_correlation_chart(rolling_corr: pd.Series, title: str = "Rolling 60-Day Correlation") -> go.Figure:
    """Line chart of rolling correlation over time."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=rolling_corr.index,
        y=rolling_corr,
        name="Rolling Correlation",
        line=dict(color=COLORS["primary"], width=1.5),
        fill="tozeroy",
        fillcolor="rgba(31,119,180,0.2)",
    ))
    fig.add_hline(y=0, line_dash="dash", line_color="#475569")
    fig.add_hline(
        y=0.65, line_dash="dot", line_color=COLORS["success"],
        annotation_text="r = 0.65", annotation_font_color="#10B981",
    )
    _apply_base(fig, title)
    fig.update_layout(
        yaxis_title="Spearman r",
        yaxis=dict(range=[-1, 1]),
        hovermode="x unified",
    )
    return fig


def sector_heatmap(sector_returns: pd.DataFrame) -> go.Figure:
    """
    Heatmap of average daily returns by sector and week.
    sector_returns: DataFrame with Date index, sector columns, return values.
    """
    fig = go.Figure(data=go.Heatmap(
        z=sector_returns.values * 100,
        x=sector_returns.columns.tolist(),
        y=[str(d.date()) for d in sector_returns.index],
        colorscale=[
            [0.0, "#EF4444"], [0.35, "#7F1D1D"], [0.5, "#1E2235"],
            [0.65, "#064E3B"], [1.0, "#10B981"]
        ],
        zmid=0,
        colorbar=dict(
            title=dict(text="Return (%)", font=dict(color="#94A3B8")),
            tickfont=dict(color="#94A3B8"),
            outlinecolor=BORDER,
            bgcolor=BG_PANEL,
        ),
    ))
    _apply_base(fig, "Sector Returns Heatmap (Weekly Avg)")
    fig.update_layout(height=520, margin=dict(l=120, r=20, t=52, b=44))
    return fig
