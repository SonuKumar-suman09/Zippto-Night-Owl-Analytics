"""3. Night vs Day Performance."""

import sys
from pathlib import Path
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components import inject_theme, load_analytics_bundle, apply_sidebar_filters, render_top_header, style_plotly

inject_theme()
bundle = load_analytics_bundle()
df = apply_sidebar_filters(bundle["df"])
render_top_header("3. Night (00–04 IST) vs Day (04–24 IST)", df)

if df.empty:
    st.warning("No orders match the current filter selection.")
    st.stop()

summary = (
    df.groupby("shift", as_index=False)
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        aov=("gmv", "mean"),
        on_time_pct=("on_time", lambda s: s.mean() * 100),
        refund_gmv=("refund_gmv", "sum"),
    )
)
summary["refund_rate_pct"] = (summary["refund_gmv"] / summary["gmv"] * 100).round(2)
st.dataframe(summary.round(2), width="stretch")

col1, col2 = st.columns(2)
with col1:
    fig_ot = px.bar(
        summary, x="shift", y="on_time_pct", color="shift",
        title="On-Time Delivery %",
        labels={"shift": "Shift", "on_time_pct": "On-Time (%)"},
        template="plotly_dark",
        color_discrete_map={"Night (00-04 IST)": "#a855f7", "Day (04-24 IST)": "#3b82f6"},
    )
    st.plotly_chart(style_plotly(fig_ot), width="stretch")
with col2:
    fig_ref = px.bar(
        summary, x="shift", y="refund_rate_pct", color="shift",
        title="Refund Rate % (Refunded GMV / GMV)",
        labels={"shift": "Shift", "refund_rate_pct": "Refund Rate (%)"},
        template="plotly_dark",
        color_discrete_map={"Night (00-04 IST)": "#a855f7", "Day (04-24 IST)": "#3b82f6"},
    )
    st.plotly_chart(style_plotly(fig_ref), width="stretch")
