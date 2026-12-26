"""4. City Performance."""

import sys
from pathlib import Path
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components import inject_theme, load_analytics_bundle, apply_sidebar_filters, render_top_header, style_plotly
from src.unit_economics import summarize_city_night_unit_economics

inject_theme()
bundle = load_analytics_bundle()
df = apply_sidebar_filters(bundle["df"])
render_top_header("4. City Performance", df)

if df.empty:
    st.warning("No orders match the current filter selection.")
    st.stop()

city_tbl = (
    df.groupby("city", as_index=False)
    .agg(orders=("order_id", "count"), gmv=("gmv", "sum"), net_gmv=("net_gmv", "sum"), aov=("gmv", "mean"))
    .sort_values("net_gmv", ascending=False)
    .round(2)
)
st.dataframe(city_tbl, width="stretch")

fig_gmv = px.bar(
    city_tbl, x="city", y="net_gmv", color="city",
    title="Net GMV by City (INR)",
    labels={"city": "City", "net_gmv": "Net GMV (₹)"},
    template="plotly_dark",
)
st.plotly_chart(style_plotly(fig_gmv), width="stretch")

st.subheader("Post-Launch Night Contribution Margin by City (Incl. Zero-Order Store-Nights)")
sl = df.loc[df["since_launch"]]
if not sl.empty:
    city_ue = summarize_city_night_unit_economics(sl, bundle["stores"], bundle["cost_sheet"]["night_store_cost_per_store_per_night_inr"])
    st.dataframe(city_ue.round(2), width="stretch")
    fig_cm = px.bar(
        city_ue, x="city", y="cm_per_order", color="city",
        title="Night Contribution Margin per Order (INR)",
        labels={"city": "City", "cm_per_order": "CM / Order (₹)"},
        template="plotly_dark",
    )
    st.plotly_chart(style_plotly(fig_cm), width="stretch")
