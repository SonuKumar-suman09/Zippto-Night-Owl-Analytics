"""1. Executive Overview — Trends & 12 Business Answers."""

import sys
from pathlib import Path
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components import inject_theme, load_analytics_bundle, apply_sidebar_filters, render_top_header, style_plotly
from src.metrics import compute_kpis

inject_theme()
bundle = load_analytics_bundle()
df = apply_sidebar_filters(bundle["df"])
render_top_header("1. Executive Overview", df)

if df.empty:
    st.warning("No orders match the current filter selection.")
    st.stop()

kpis = compute_kpis(df)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Delivered Orders", f"{kpis['total_orders']:,}")
c2.metric("Net GMV", f"₹{kpis['net_gmv']:,.0f}")
c3.metric("On-Time Delivery", f"{kpis['on_time_pct']:.2f}%")
c4.metric("Night Order Share", f"{kpis['night_share_pct']:.2f}%")

weekly = df.groupby(["week_num", "shift"], as_index=False)["order_id"].count().rename(columns={"order_id": "orders"})
fig = px.line(
    weekly, x="week_num", y="orders", color="shift", markers=True,
    title="Weekly Delivered Orders: Night (00–04 IST) vs Day",
    labels={"week_num": "Week Number", "orders": "Delivered Orders", "shift": "Shift"},
    template="plotly_dark",
    color_discrete_map={"Night (00-04 IST)": "#a855f7", "Day (04-24 IST)": "#3b82f6"},
)
fig.update_layout(hovermode="x unified")
st.plotly_chart(style_plotly(fig), width="stretch")

hourly = df.groupby("order_hour", as_index=False)["order_id"].count().rename(columns={"order_id": "orders"})
fig2 = px.bar(
    hourly, x="order_hour", y="orders",
    title="Hourly Order Distribution (IST)",
    labels={"order_hour": "Hour of Day (IST)", "orders": "Delivered Orders"},
    template="plotly_dark",
    color_discrete_sequence=["#6366f1"],
)
st.plotly_chart(style_plotly(fig2), width="stretch")

if not bundle["answers"].empty:
    st.subheader("Official 12 Business Questions Readout")
    st.dataframe(bundle["answers"], width="stretch")
