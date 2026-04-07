"""
Generate Tableau-ready CSV exports.

Usage:
    python scripts/export_for_tableau.py
"""

import logging
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd

from config import TOP_TICKERS, INDEX_TICKER, SQLITE_PATH, EXPORTS_DIR
from src.data_pipeline.storage import load_all_kpis, query_db
from src.kpi.portfolio import simulate_portfolio, compute_portfolio_summary, build_returns_matrix
from config import DEFAULT_PORTFOLIO

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("export")

os.makedirs(EXPORTS_DIR, exist_ok=True)


def export_long_format(db_path: str = SQLITE_PATH, output_dir: str = EXPORTS_DIR):
    """
    Long-format: one row per (date, ticker, kpi).
    Best for Tableau parameter-driven dashboards and pivoting.
    """
    df = load_all_kpis(db_path)
    if df.empty:
        logger.warning("No KPI data in DB. Run run_pipeline.py first.")
        return
    path = os.path.join(output_dir, "sp500_kpis_long.csv")
    df.to_csv(path, index=False)
    logger.info(f"Long format export: {len(df):,} rows → {path}")


def export_wide_format(db_path: str = SQLITE_PATH, output_dir: str = EXPORTS_DIR):
    """
    Wide format: one CSV per ticker with all KPIs as columns.
    Best for per-ticker Tableau workbooks.
    """
    df = load_all_kpis(db_path)
    if df.empty:
        logger.warning("No KPI data in DB. Run run_pipeline.py first.")
        return
    for ticker, group in df.groupby("ticker"):
        fname = f"{ticker.replace('-', '_')}_kpis.csv"
        path = os.path.join(output_dir, fname)
        group.drop(columns=["ticker"]).to_csv(path, index=False)
    logger.info(f"Wide format export: {df['ticker'].nunique()} ticker CSVs → {output_dir}")


def export_correlation_summary(db_path: str = SQLITE_PATH, output_dir: str = EXPORTS_DIR):
    """Pairwise correlation matrix for Tableau matrix chart."""
    df = load_all_kpis(db_path)
    if df.empty:
        return
    returns = df.pivot(index="date", columns="ticker", values="daily_return")
    corr = returns.corr(method="pearson").round(4)
    # Melt to long form for Tableau
    corr_long = corr.reset_index().melt(id_vars="ticker", var_name="ticker_b", value_name="correlation")
    path = os.path.join(output_dir, "sp500_correlation_matrix.csv")
    corr_long.to_csv(path, index=False)
    logger.info(f"Correlation matrix export: {len(corr_long):,} rows → {path}")


def export_portfolio_results(db_path: str = SQLITE_PATH, output_dir: str = EXPORTS_DIR):
    """Portfolio simulation time series for Tableau line chart."""
    all_kpis = load_all_kpis(db_path)
    if all_kpis.empty:
        return
    returns = all_kpis.pivot(index="date", columns="ticker", values="daily_return")
    available = {t: w for t, w in DEFAULT_PORTFOLIO.items() if t in returns.columns}
    if not available:
        logger.warning("Default portfolio tickers not in DB")
        return
    port_df = simulate_portfolio(returns, available)
    path = os.path.join(output_dir, "portfolio_simulation.csv")
    port_df.to_csv(path)
    logger.info(f"Portfolio export: {len(port_df):,} rows → {path}")

    summary = compute_portfolio_summary(port_df)
    summary_df = pd.DataFrame([summary])
    summary_path = os.path.join(output_dir, "portfolio_summary.csv")
    summary_df.to_csv(summary_path, index=False)
    logger.info(f"Portfolio summary → {summary_path}")


if __name__ == "__main__":
    logger.info("Generating Tableau exports...")
    export_long_format()
    export_wide_format()
    export_correlation_summary()
    export_portfolio_results()
    logger.info(f"All exports written to {EXPORTS_DIR}/")
