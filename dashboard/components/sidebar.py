"""Shared sidebar filters used across dashboard pages."""

from datetime import date, timedelta

import streamlit as st

import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from config import TOP_TICKERS, INDEX_TICKER
from src.utils.constants import SECTOR_MAP, SECTORS


def render_date_filter(default_days: int = 365) -> tuple:
    """Render date range picker. Returns (start_date, end_date) as date objects."""
    st.sidebar.subheader("Date Range")
    end = date.today()
    start = end - timedelta(days=default_days)
    start_date = st.sidebar.date_input("Start date", value=start)
    end_date = st.sidebar.date_input("End date", value=end)
    return start_date, end_date


def render_ticker_selector(
    label: str = "Select Ticker(s)",
    multi: bool = False,
    default: str = "SPY",
    available_tickers: list = None,
) -> list:
    """Single or multi-select ticker dropdown."""
    options = available_tickers if available_tickers else [INDEX_TICKER] + TOP_TICKERS
    if multi:
        selected = st.sidebar.multiselect(label, options=options, default=[default])
        return selected
    else:
        selected = st.sidebar.selectbox(label, options=options, index=options.index(default) if default in options else 0)
        return [selected]


def render_sector_filter() -> list:
    """Multiselect for GICS sectors. Returns selected sectors."""
    return st.sidebar.multiselect(
        "Sectors",
        options=SECTORS,
        default=SECTORS,
    )


def render_ma_selector() -> list:
    """Checkboxes for which moving averages to overlay."""
    st.sidebar.subheader("Moving Averages")
    selected = []
    for window in [20, 50, 200]:
        if st.sidebar.checkbox(f"SMA {window}", value=(window in [20, 50])):
            selected.append(window)
    return selected
