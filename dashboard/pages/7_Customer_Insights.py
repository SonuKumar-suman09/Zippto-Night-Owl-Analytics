"""7. Customer Insights & Demand Forecast."""

import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components import inject_theme, load_analytics_bundle, apply_sidebar_filters, render_top_header, style_plotly
from src.metrics import compute_night_repeat_rate
from src.forecasting import forecast_night_demand

inject_theme()
bundle = load_analytics_bundle()
df = apply_sidebar_filters(bundle["df"])
render_top_header("7. Customer Insights & Night Demand Forecast", df)

sl = df.loc[df["since_launch"]]
if sl.empty:
    st.warning("No post-launch orders match the current filters.")
    st.stop()

rep = compute_night_repeat_rate(sl)
c1, c2, c3 = st.columns(3)
c1.metric("Night Customers (Post-Launch)", f"{rep['night_customers']:,}")
c2.metric("Repeat Night Customers (2+)", f"{rep['repeat_night_customers']:,}")
c3.metric("Night Repeat Rate", f"{rep['night_repeat_rate_pct']:.2f}%")

st.subheader("4-Week Night Demand Forecast (Chronological Validation)")
fc = forecast_night_demand(df, horizon_weeks=4)
if not fc["forecast"].empty:
    st.caption(f"Validation MAE: {fc['mae_val']} orders | MAPE: {fc['mape_val']}%")
    st.dataframe(fc["forecast"], width="stretch")
    hist = fc["history"].rename(columns={"night_orders": "orders"}).assign(series="Actual")
    fut = fc["forecast"].rename(columns={"forecast_night_orders": "orders"})[["week_num", "orders"]].assign(series="Forecast")
    combined = pd.concat([hist, fut], ignore_index=True)
    fig_fc = px.line(
        combined, x="week_num", y="orders", color="series", markers=True,
        title="Weekly Night Orders: Actuals & 4-Week Linear Trend Forecast",
        labels={"week_num": "Week Number", "orders": "Night Orders", "series": "Series"},
        template="plotly_dark",
    )
    st.plotly_chart(style_plotly(fig_fc), width="stretch")
