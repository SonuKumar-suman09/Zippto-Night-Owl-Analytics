"""6. Experiment Lab — Free Delivery vs Control."""

import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components import inject_theme, load_analytics_bundle, render_top_header, style_plotly
from src.experiment_analysis import build_user_experiment_frame, two_sample_metric_test, weekly_night_treatment_effects

inject_theme()
bundle = load_analytics_bundle()
render_top_header("6. Experiment Lab: Free Delivery vs Control", bundle["df"])


@st.cache_data(show_spinner=False)
def _compute_experiment_views(_df, _exp, _cust):
    user_exp = build_user_experiment_frame(_df, _exp, _cust)
    res_night = two_sample_metric_test(user_exp, "night_orders")
    res_conv = two_sample_metric_test(user_exp, "converted_night")
    res_total = two_sample_metric_test(user_exp, "total_orders")
    res_cm = two_sample_metric_test(user_exp, "night_cm_before_store")
    weekly_fx = weekly_night_treatment_effects(_df, _exp)
    return res_night, res_conv, res_total, res_cm, weekly_fx


res_night, res_conv, res_total, res_cm, weekly_fx = _compute_experiment_views(
    bundle["df"], bundle["experiment"], bundle["customers"]
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Control Night Orders/User", f"{res_night['control_mean']:.4f}")
c2.metric("Free Delivery Night Orders/User", f"{res_night['treatment_mean']:.4f}")
c3.metric("Night Orders Lift", f"{res_night['lift_pct']:+.2f}%", delta=f"p={res_night['p_value']:.2e}")
c4.metric("Night CM/User Lift", f"{res_cm['lift_pct']:+.2f}%", delta=f"diff=₹{res_cm['diff']:.2f}")

st.subheader("Weekly Night Treatment Effects (Novelty Decay)")
st.dataframe(weekly_fx, width="stretch")

fig_fx = px.line(
    weekly_fx, x="week_num", y="lift_pct", markers=True,
    title="Weekly Night Orders Lift % (Free Delivery vs Control)",
    labels={"week_num": "Week Number", "lift_pct": "Lift (%)"},
    template="plotly_dark",
    color_discrete_sequence=["#a855f7"],
)
st.plotly_chart(style_plotly(fig_fx), width="stretch")

st.subheader("Statistical Summary (Full Assigned Population, N = 42,000)")
summary_rows = [
    {"Outcome": "Night Orders / Assigned User", **res_night},
    {"Outcome": "Night Conversion Rate", **res_conv},
    {"Outcome": "Total Orders / Assigned User", **res_total},
    {"Outcome": "Night Variable CM / Assigned User (₹)", **res_cm},
]
summary_df = pd.DataFrame(summary_rows)[
    ["Outcome", "n_control", "n_treatment", "control_mean", "treatment_mean", "diff", "lift_pct", "ci_95_low", "ci_95_high", "p_value"]
]
st.dataframe(summary_df, width="stretch")
