"""Zippto Night Owl Analytics — Enterprise Dark-Mode Streamlit Dashboard."""

from __future__ import annotations

import sys
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.components import (
    inject_theme,
    load_analytics_bundle,
    apply_sidebar_filters,
    render_top_header,
)
from src.metrics import compute_kpis, compute_night_repeat_rate
from src.unit_economics import summarize_shift_unit_economics

st.set_page_config(
    page_title="ZIPPTO NIGHT OWL | Late-Night Delivery Intelligence",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    inject_theme()
    try:
        bundle = load_analytics_bundle()
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.stop()

    df = apply_sidebar_filters(bundle["df"])
    render_top_header("Executive Intelligence Home", df)
    if df.empty:
        st.warning("No orders match the selected filters. Adjust your sidebar selections.")
        st.stop()

    kpis = compute_kpis(df)
    sl = df.loc[df["since_launch"]]
    rep = compute_night_repeat_rate(sl) if not sl.empty else {"night_repeat_rate_pct": 0.0}
    if not sl.empty:
        ue = summarize_shift_unit_economics(sl, bundle["stores"], bundle["cost_sheet"]["night_store_cost_per_store_per_night_inr"])
        total_cm = float(ue["contribution_margin"].sum())
        cm_per_order = total_cm / max(int(ue["orders"].sum()), 1)
    else:
        total_cm, cm_per_order = 0.0, 0.0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Delivered Orders", f"{kpis['total_orders']:,}", help="Cleaned delivered orders excluding test, cancelled, and duplicate rows.")
    c2.metric("Total GMV", f"₹{kpis['gmv']:,.0f}", help="Gross Merchandise Value before refunds.")
    c3.metric("Net GMV", f"₹{kpis['net_gmv']:,.0f}", help="GMV minus reconciled -R refund rows.")
    c4.metric("Average Order Value", f"₹{kpis['aov']:,.2f}", help="Gross GMV divided by delivered orders.")

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Contribution Margin (Post-Launch)", f"₹{total_cm:,.0f}", delta=f"₹{cm_per_order:,.2f} / order", help="Net revenue minus rider, packaging, and fixed night store costs (incl. zero-order store-nights).")
    c6.metric("Night Order Share", f"{kpis['night_share_pct']:.2f}%", help="Share of orders placed between 00:00 and 04:00 IST.")
    c7.metric("Night Repeat Rate", f"{rep['night_repeat_rate_pct']:.2f}%", help="Share of post-launch night customers with 2+ night orders.")
    c8.metric("On-Time Delivery", f"{kpis['on_time_pct']:.2f}%", help="Delivered within promised_minutes.")

    st.info("Use the sidebar navigation to explore Executive Overview, Data Quality, Night vs Day, City Performance, Unit Economics, Experiment Lab, Customer Insights, and AI Data Assistant.")


if __name__ == "__main__":
    main()
