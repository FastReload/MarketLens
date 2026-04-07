"""Reusable KPI metric card components for Streamlit."""

import streamlit as st


def render_kpi_card(label: str, value: str, delta: str = None, delta_color: str = "normal"):
    st.metric(label=label, value=value, delta=delta, delta_color=delta_color)


def render_kpi_row(kpis: list):
    """
    Render a row of KPI cards.
    kpis: list of dicts with keys: label, value, delta (optional), delta_color (optional)
    """
    cols = st.columns(len(kpis))
    for col, kpi in zip(cols, kpis):
        with col:
            render_kpi_card(
                label=kpi["label"],
                value=kpi["value"],
                delta=kpi.get("delta"),
                delta_color=kpi.get("delta_color", "normal"),
            )


def format_pct(val, decimals=2):
    if val is None:
        return "N/A"
    try:
        return f"{float(val)*100:.{decimals}f}%"
    except Exception:
        return "N/A"


def format_dollar(val):
    if val is None:
        return "N/A"
    try:
        v = float(val)
        if abs(v) >= 1_000_000:
            return f"${v/1_000_000:.2f}M"
        if abs(v) >= 1_000:
            return f"${v/1_000:.1f}K"
        return f"${v:.2f}"
    except Exception:
        return "N/A"


def format_ratio(val, decimals=2):
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.{decimals}f}x"
    except Exception:
        return "N/A"
