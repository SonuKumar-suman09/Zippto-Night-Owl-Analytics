"""5. Unit Economics & Financial Reconciliation."""

import sys
from pathlib import Path
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components import inject_theme, load_analytics_bundle, apply_sidebar_filters, render_top_header, style_plotly
from src.unit_economics import summarize_shift_unit_economics, summarize_city_night_unit_economics

inject_theme()
bundle = load_analytics_bundle()
df = apply_sidebar_filters(bundle["df"])
render_top_header("5. Unit Economics & Contribution Margin", df)

sl = df.loc[df["since_launch"]]
if sl.empty:
    st.warning("No post-launch orders match the current filters.")
    st.stop()

store_cost_inr = bundle["cost_sheet"]["night_store_cost_per_store_per_night_inr"]
shift_ue = summarize_shift_unit_economics(sl, bundle["stores"], store_cost_inr)
st.subheader("Night vs Day Unit Economics (Post-Launch, Incl. Zero-Order Store-Nights)")
st.dataframe(shift_ue, width="stretch")

fig_cm = px.bar(
    shift_ue, x="shift", y="cm_per_order", color="shift",
    title="Contribution Margin per Order (INR)",
    labels={"shift": "Shift", "cm_per_order": "CM / Order (₹)"},
    template="plotly_dark",
    color_discrete_map={"Night (00-04 IST)": "#a855f7", "Day (04-24 IST)": "#3b82f6"},
)
st.plotly_chart(style_plotly(fig_cm), width="stretch")

st.subheader("Hourly Contribution Margin Before Fixed Store Cost")
hourly_ue = (
    sl.groupby("order_hour", as_index=False)
    .agg(orders=("order_id", "count"), net_revenue=("net_revenue", "sum"), rider_cost=("rider_cost", "sum"), packaging_cost=("packaging_cost", "sum"))
)
hourly_ue["cm_before_store_per_order"] = ((hourly_ue["net_revenue"] - hourly_ue["rider_cost"] - hourly_ue["packaging_cost"]) / hourly_ue["orders"]).round(2)
fig_hr = px.bar(
    hourly_ue, x="order_hour", y="cm_before_store_per_order",
    title="Hourly Variable CM per Order (INR, Before Store Cost)",
    labels={"order_hour": "Hour of Day (IST)", "cm_before_store_per_order": "Variable CM / Order (₹)"},
    template="plotly_dark",
    color_discrete_sequence=["#8b5cf6"],
)
st.plotly_chart(style_plotly(fig_hr), width="stretch")

st.subheader("City-Level Night Unit Economics")
st.dataframe(summarize_city_night_unit_economics(sl, bundle["stores"], store_cost_inr).round(2), width="stretch")
