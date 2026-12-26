"""Shared UI components, dark-navy theme, and cached data loader for Zippto Night Owl."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import pandas as pd
import streamlit as st

from src.data_loader import load_raw_tables, load_cost_sheet, load_processed_orders, EXPORTS_DIR, PROCESSED_DIR
from src.data_cleaning import run_and_save_cleaning
from src.feature_engineering import add_analytical_features

DARK_CSS = """
<style>
    .stApp {
        background-color: #0b1120;
        color: #e2e8f0;
        overflow-x: hidden;
    }
    header[data-testid="stHeader"] {
        background-color: rgba(11, 17, 32, 0.88) !important;
        backdrop-filter: blur(8px);
    }
    .block-container {
        padding: 4.5rem 2.25rem 2.5rem 2.25rem !important;
        max-width: 1400px;
    }
    section[data-testid="stSidebar"] {
        background-color: #0f172a;
        border-right: 1px solid #1e293b;
    }
    .brand-box {
        background: linear-gradient(135deg, #1e1b4b 0%, #0f172a 100%);
        border: 1px solid #312e81;
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 14px;
    }
    .brand-title {
        font-size: 1.02rem;
        font-weight: 800;
        letter-spacing: 0.04em;
        color: #f8fafc;
        margin: 0;
    }
    .brand-sub {
        font-size: 0.78rem;
        color: #a5b4fc;
        margin-top: 3px;
        line-height: 1.3;
    }
    .status-bar {
        background-color: #111827;
        border: 1px solid #1f2937;
        border-radius: 10px;
        padding: 10px 16px;
        margin-top: 6px;
        margin-bottom: 20px;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 10px 20px;
        font-size: 0.84rem;
        color: #cbd5e1;
    }
    .status-pill {
        color: #34d399;
        font-weight: 600;
    }
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, #111827 0%, #1e293b 100%);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 16px 18px;
        min-height: 108px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.28);
    }
    div[data-testid="stMetricLabel"] {
        color: #94a3b8 !important;
        font-size: 0.82rem !important;
        font-weight: 600 !important;
    }
    div[data-testid="stMetricValue"] {
        color: #f8fafc !important;
        font-weight: 700 !important;
        font-size: clamp(1.25rem, 2vw, 1.75rem) !important;
    }
    h1 {
        color: #f8fafc !important;
        font-size: clamp(1.4rem, 2.4vw, 2.05rem) !important;
        line-height: 1.25 !important;
        margin-bottom: 0.25rem !important;
        padding-top: 0.25rem !important;
    }
    h2, h3 {
        color: #f1f5f9 !important;
        margin-top: 1.1rem !important;
    }
    @media (max-width: 1024px) {
        .block-container {
            padding: 4.25rem 1.25rem 2rem 1.25rem !important;
        }
    }
    @media (max-width: 768px) {
        .block-container {
            padding: 4rem 0.85rem 1.75rem 0.85rem !important;
        }
        div[data-testid="stMetric"] {
            padding: 12px 14px;
            min-height: 92px;
        }
        .status-bar {
            font-size: 0.78rem;
            padding: 8px 12px;
            gap: 6px 12px;
        }
    }
</style>
"""


def inject_theme() -> None:
    st.markdown(DARK_CSS, unsafe_allow_html=True)
    with st.sidebar:
        st.markdown(
            """
            <div class="brand-box">
                <div class="brand-title">🦉 ZIPPTO NIGHT OWL</div>
                <div class="brand-sub">Late-Night Delivery Intelligence Platform</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def style_plotly(fig):
    """Apply consistent dark-navy layout, responsive margins, and clean typography."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.45)",
        margin=dict(t=48, b=36, l=36, r=16),
        font=dict(color="#e2e8f0"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def render_top_header(page_title: str, df: pd.DataFrame) -> None:
    min_d = pd.to_datetime(df["order_date"]).min().strftime("%d %b %Y") if not df.empty else "—"
    max_d = pd.to_datetime(df["order_date"]).max().strftime("%d %b %Y") if not df.empty else "—"
    refreshed = datetime.now().strftime("%Y-%m-%d %H:%M IST")
    st.title(page_title)
    st.markdown(
        f"""
        <div class="status-bar">
            <div><strong>Analysis Period:</strong> {min_d} – {max_d}</div>
            <div><strong>Dataset Status:</strong> <span class="status-pill">● Verified v1.1 Cleaned ({len(df):,} orders)</span></div>
            <div><strong>Last Refresh:</strong> {refreshed}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner="Loading cleaned Zippto Night Owl analytical data...")
def load_analytics_bundle() -> dict[str, object]:
    tables = load_raw_tables()
    cost_sheet = load_cost_sheet()
    if not (PROCESSED_DIR / "clean_delivered_orders.csv").exists():
        run_and_save_cleaning()
    delivered = load_processed_orders()
    df = add_analytical_features(delivered, tables["cost_rider_by_hour"], cost_sheet)
    df = df.merge(
        tables["experiment_assignment"][["customer_id", "experiment_group"]],
        on="customer_id",
        how="left",
    )
    audit_path = EXPORTS_DIR / "cleaning_audit.csv"
    audit_df = pd.read_csv(audit_path) if audit_path.exists() else pd.DataFrame()
    answers_path = EXPORTS_DIR / "business_answers.csv"
    answers_df = pd.read_csv(answers_path) if answers_path.exists() else pd.DataFrame()
    return {
        "df": df,
        "stores": tables["stores"],
        "customers": tables["customers"],
        "experiment": tables["experiment_assignment"],
        "cost_sheet": cost_sheet,
        "audit": audit_df,
        "answers": answers_df,
    }


def apply_sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render standard analytical filters in the sidebar and return filtered DataFrame."""
    st.sidebar.header("Analytical Filters")
    cities = sorted(df["city"].dropna().unique().tolist())
    sel_cities = st.sidebar.multiselect("City", cities, default=cities)

    min_d = pd.to_datetime(df["order_date"]).min().date()
    max_d = pd.to_datetime(df["order_date"]).max().date()
    date_range = st.sidebar.date_input("Date Range (IST)", value=(min_d, max_d), min_value=min_d, max_value=max_d)

    weeks = sorted(df["week_num"].dropna().unique().tolist())
    sel_weeks = st.sidebar.multiselect("Week", weeks, default=weeks)

    bands = sorted(df["hour_band"].dropna().unique().tolist())
    sel_bands = st.sidebar.multiselect("Hour Band (IST)", bands, default=bands)

    groups = sorted(df["experiment_group"].dropna().unique().tolist())
    sel_groups = st.sidebar.multiselect("Experiment Group", groups, default=groups)

    mask = (
        df["city"].isin(sel_cities)
        & df["week_num"].isin(sel_weeks)
        & df["hour_band"].isin(sel_bands)
        & df["experiment_group"].isin(sel_groups)
    )
    if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        start_dt = pd.Timestamp(date_range[0])
        end_dt = pd.Timestamp(date_range[1])
        mask &= (df["order_date"] >= start_dt) & (df["order_date"] <= end_dt)

    return df.loc[mask].copy()
