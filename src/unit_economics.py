"""Unit economics and contribution margin reconciliation (including zero-order store-nights)."""

from __future__ import annotations

import pandas as pd
from src.feature_engineering import LAUNCH_TIMESTAMP_IST


def build_store_night_grid(
    delivered_df: pd.DataFrame,
    stores_df: pd.DataFrame,
    night_store_cost_inr: float = 2300.0,
) -> pd.DataFrame:
    """Create complete (store_id, order_date) grid for all night-enabled stores since launch, including zero-order nights."""
    since_launch_df = delivered_df.loc[delivered_df["since_launch"]].copy()
    max_date = pd.to_datetime(since_launch_df["order_date"]).max()
    all_dates = pd.date_range(LAUNCH_TIMESTAMP_IST.floor("D"), max_date, freq="D")

    night_stores = stores_df.loc[stores_df["night_enabled"], ["store_id", "city"]].copy()
    grid = night_stores.assign(_k=1).merge(pd.DataFrame({"order_date": all_dates, "_k": 1}), on="_k").drop(columns="_k")
    grid["night_store_cost"] = float(night_store_cost_inr)

    night_orders = since_launch_df.loc[since_launch_df["is_night"]].copy()
    store_night_orders = (
        night_orders.groupby(["store_id", "order_date"], as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            refunds=("refund_gmv", "sum"),
            discounts=("discount", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost", "sum"),
            packaging_cost=("packaging_cost", "sum"),
        )
    )

    merged = grid.merge(store_night_orders, on=["store_id", "order_date"], how="left")
    for col in ["night_orders", "gmv", "refunds", "discounts", "net_revenue", "rider_cost", "packaging_cost"]:
        merged[col] = merged[col].fillna(0.0)
    merged["night_orders"] = merged["night_orders"].astype(int)
    merged["contribution_margin"] = (
        merged["net_revenue"] - merged["rider_cost"] - merged["packaging_cost"] - merged["night_store_cost"]
    )
    return merged


def summarize_shift_unit_economics(
    delivered_df: pd.DataFrame,
    stores_df: pd.DataFrame,
    night_store_cost_inr: float = 2300.0,
) -> pd.DataFrame:
    """Compute Night vs Day unit economics since launch, including zero-order store-nights in Night store cost."""
    sl = delivered_df.loc[delivered_df["since_launch"]].copy()
    store_night_grid = build_store_night_grid(sl, stores_df, night_store_cost_inr)
    total_night_store_cost = float(store_night_grid["night_store_cost"].sum())

    rows = []
    for shift_label, is_night_flag in [("Night (00-04 IST)", True), ("Day (04-24 IST)", False)]:
        sub = sl.loc[sl["is_night"] == is_night_flag]
        orders = len(sub)
        gmv = float(sub["gmv"].sum())
        refunds = float(sub["refund_gmv"].sum())
        discounts = float(sub["discount"].sum())
        net_rev = float(sub["net_revenue"].sum())
        rider_cost = float(sub["rider_cost"].sum())
        pkg_cost = float(sub["packaging_cost"].sum())
        store_cost = total_night_store_cost if is_night_flag else 0.0
        cm = net_rev - rider_cost - pkg_cost - store_cost
        rows.append({
            "shift": shift_label,
            "orders": orders,
            "gmv": round(gmv, 2),
            "refunds": round(refunds, 2),
            "discounts": round(discounts, 2),
            "net_revenue": round(net_rev, 2),
            "rider_cost": round(rider_cost, 2),
            "packaging_cost": round(pkg_cost, 2),
            "store_cost": round(store_cost, 2),
            "contribution_margin": round(cm, 2),
            "cm_per_order": round(cm / orders, 2) if orders else 0.0,
        })
    return pd.DataFrame(rows)


def summarize_city_night_unit_economics(
    delivered_df: pd.DataFrame,
    stores_df: pd.DataFrame,
    night_store_cost_inr: float = 2300.0,
) -> pd.DataFrame:
    """Compute city-level Night Owl unit economics since launch, including zero-order store-nights."""
    grid = build_store_night_grid(delivered_df, stores_df, night_store_cost_inr)
    city_df = (
        grid.groupby("city", as_index=False)
        .agg(
            store_nights=("order_date", "count"),
            zero_order_store_nights=("night_orders", lambda s: int((s == 0).sum())),
            orders=("night_orders", "sum"),
            gmv=("gmv", "sum"),
            refunds=("refunds", "sum"),
            discounts=("discounts", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            store_cost=("night_store_cost", "sum"),
            contribution_margin=("contribution_margin", "sum"),
        )
    )
    city_df["cm_per_order"] = (city_df["contribution_margin"] / city_df["orders"].replace(0, pd.NA)).round(2)
    return city_df.sort_values("cm_per_order", ascending=True).reset_index(drop=True)
