"""Feature engineering for Zippto Night Owl Analytics (IST & launch definitions)."""

from __future__ import annotations

import numpy as np
import pandas as pd

LAUNCH_TIMESTAMP_IST = pd.Timestamp("2026-09-28 00:00:00")
DATASET_START_IST = pd.Timestamp("2026-08-03 00:00:00")


def assign_hour_band(hour: pd.Series) -> pd.Series:
    """Group IST hour into readable operational hour bands."""
    conditions = [
        (hour >= 0) & (hour < 4),
        (hour >= 4) & (hour < 8),
        (hour >= 8) & (hour < 12),
        (hour >= 12) & (hour < 17),
        (hour >= 17) & (hour < 22),
        (hour >= 22) & (hour <= 23),
    ]
    labels = [
        "00-04 Night Owl",
        "04-08 Early Morning",
        "08-12 Morning",
        "12-17 Afternoon",
        "17-22 Evening Peak",
        "22-24 Late Evening",
    ]
    return pd.Series(np.select(conditions, labels, default="Other"), index=hour.index)


def add_analytical_features(
    df: pd.DataFrame,
    cost_rider_by_hour: pd.DataFrame | None = None,
    cost_sheet: dict | None = None,
) -> pd.DataFrame:
    """Add IST time features, night/day shift, launch flag, on-time SLA, and unit economics columns."""
    out = df.copy()
    ts = pd.to_datetime(out["created_at_ist"])
    out["created_at_ist"] = ts
    out["order_hour"] = ts.dt.hour
    out["order_date"] = ts.dt.floor("D")
    out["week_num"] = ((out["order_date"] - DATASET_START_IST).dt.days // 7) + 1
    out["is_night"] = (out["order_hour"] >= 0) & (out["order_hour"] < 4)
    out["shift"] = np.where(out["is_night"], "Night (00-04 IST)", "Day (04-24 IST)")
    out["hour_band"] = assign_hour_band(out["order_hour"])
    out["since_launch"] = ts >= LAUNCH_TIMESTAMP_IST

    if "delivered_minutes" in out.columns and "promised_minutes" in out.columns:
        out["on_time"] = out["delivered_minutes"] <= out["promised_minutes"]

    refund_gmv = out["refund_gmv"] if "refund_gmv" in out.columns else 0.0
    out["net_gmv"] = out["gmv"] - refund_gmv

    if cost_rider_by_hour is not None:
        rider_map = dict(zip(cost_rider_by_hour["hour"], cost_rider_by_hour["rider_cost_per_order"]))
        out["rider_cost"] = out["order_hour"].map(rider_map).astype(float)

    if cost_sheet is not None:
        gm_rate = float(cost_sheet["gross_margin_on_goods"])
        pkg_cost = float(cost_sheet["packaging_cost_per_order"])
        # Net revenue = 22% of (GMV - discount) + delivery_fee - refunds
        # Note: if an order is refunded, refund_gmv offsets GMV; let's keep gross_net_revenue and post-refund net_revenue explicit
        out["net_revenue_before_refund"] = gm_rate * (out["gmv"] - out["discount"]) + out["delivery_fee"]
        out["net_revenue"] = gm_rate * (out["net_gmv"] - out["discount"]) + out["delivery_fee"]
        out["packaging_cost"] = pkg_cost
        if "rider_cost" in out.columns:
            out["cm_before_store"] = out["net_revenue"] - out["rider_cost"] - out["packaging_cost"]

    return out
