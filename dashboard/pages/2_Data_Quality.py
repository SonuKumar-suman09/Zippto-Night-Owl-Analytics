"""2. Data Quality & Cleaning Audit."""

import sys
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components import inject_theme, load_analytics_bundle, render_top_header
from src.validation import validate_clean_delivered_orders

inject_theme()
bundle = load_analytics_bundle()
df = bundle["df"]
audit = bundle["audit"]
render_top_header("2. Data Quality & Cleaning Audit", df)

val = validate_clean_delivered_orders(df)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Validation Status", "PASSED" if val.passed else "FAILED")
c2.metric("Duplicate Order IDs", val.duplicate_order_ids)
c3.metric("Test Orders Remaining", val.test_orders_remaining)
c4.metric("Null Delivered Minutes", val.null_delivered_minutes)

st.subheader("Cleaning Pipeline Audit Trail (340,249 Raw → 316,981 Clean Delivered)")
if not audit.empty:
    st.dataframe(audit, width="stretch")
else:
    st.info("Run cleaning pipeline to generate cleaning_audit.csv.")
