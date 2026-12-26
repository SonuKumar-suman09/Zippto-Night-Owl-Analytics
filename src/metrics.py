"""Core operational KPIs for Zippto Night Owl."""

from __future__ import annotations

import pandas as pd


def compute_kpis(df: pd.DataFrame) -> dict[str, float]:
    """Compute top-line operational KPIs on delivered orders."""
    n = len(df)
    if n == 0:
        return {
            "total_orders": 0,
            "gmv": 0.0,
            "net_gmv": 0.0,
            "aov": 0.0,
            "night_share_pct": 0.0,
            "on_time_pct": 0.0,
            "refund_rate_pct": 0.0,
        }
    gmv = float(df["gmv"].sum())
    net_gmv = float(df["net_gmv"].sum()) if "net_gmv" in df.columns else gmv
    refunds = float(df["refund_gmv"].sum()) if "refund_gmv" in df.columns else 0.0
    return {
        "total_orders": n,
        "gmv": round(gmv, 2),
        "net_gmv": round(net_gmv, 2),
        "aov": round(gmv / n, 2),
        "night_share_pct": round(float(df["is_night"].mean() * 100), 2) if "is_night" in df.columns else 0.0,
        "on_time_pct": round(float(df["on_time"].mean() * 100), 2) if "on_time" in df.columns else 0.0,
        "refund_rate_pct": round((refunds / gmv) * 100, 2) if gmv > 0 else 0.0,
    }


def compute_night_repeat_rate(df_since_launch: pd.DataFrame) -> dict[str, float]:
    """Compute percentage of night customers with >= 2 night orders since launch."""
    night = df_since_launch.loc[df_since_launch["is_night"]]
    counts = night.groupby("customer_id")["order_id"].count()
    n_cust = len(counts)
    n_repeat = int((counts >= 2).sum())
    return {
        "night_customers": n_cust,
        "repeat_night_customers": n_repeat,
        "night_repeat_rate_pct": round((n_repeat / n_cust) * 100, 2) if n_cust > 0 else 0.0,
    }
