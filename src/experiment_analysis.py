"""Free-delivery vs control experiment analysis on the full assigned-user population."""

from __future__ import annotations

import math
import pandas as pd
from scipy import stats


def build_user_experiment_frame(
    delivered_df: pd.DataFrame,
    experiment_df: pd.DataFrame,
    customers_df: pd.DataFrame,
) -> pd.DataFrame:
    """Build user-level experiment dataset including assigned users with zero orders."""
    users = experiment_df.merge(customers_df[["customer_id", "city", "signup_date"]], on="customer_id", how="left")
    sl = delivered_df.loc[delivered_df["since_launch"]].copy()
    pre = delivered_df.loc[~delivered_df["since_launch"]].copy()

    pre_agg = (
        pre.groupby("customer_id", as_index=False)
        .agg(pre_orders=("order_id", "count"), pre_gmv=("gmv", "sum"))
    )
    post_all = (
        sl.groupby("customer_id", as_index=False)
        .agg(
            total_orders=("order_id", "count"),
            total_gmv=("gmv", "sum"),
            total_refunds=("refund_gmv", "sum"),
            total_cm_before_store=("cm_before_store", "sum"),
        )
    )
    post_night = (
        sl.loc[sl["is_night"]]
        .groupby("customer_id", as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            night_gmv=("gmv", "sum"),
            night_refunds=("refund_gmv", "sum"),
            night_cm_before_store=("cm_before_store", "sum"),
        )
    )

    out = (
        users.merge(pre_agg, on="customer_id", how="left")
        .merge(post_all, on="customer_id", how="left")
        .merge(post_night, on="customer_id", how="left")
    )
    num_cols = [
        "pre_orders", "pre_gmv", "total_orders", "total_gmv", "total_refunds",
        "total_cm_before_store", "night_orders", "night_gmv", "night_refunds", "night_cm_before_store",
    ]
    for c in num_cols:
        out[c] = out[c].fillna(0.0)
    out["converted_any"] = (out["total_orders"] > 0).astype(int)
    out["converted_night"] = (out["night_orders"] > 0).astype(int)
    return out


def two_sample_metric_test(
    user_df: pd.DataFrame,
    metric_col: str,
    treatment_label: str = "free_delivery",
    control_label: str = "control",
) -> dict[str, float]:
    """Welch's t-test and 95% CI for difference in means (treatment - control) across all assigned users."""
    trt = user_df.loc[user_df["experiment_group"] == treatment_label, metric_col].astype(float)
    ctrl = user_df.loc[user_df["experiment_group"] == control_label, metric_col].astype(float)

    n1, n2 = len(ctrl), len(trt)
    m1, m2 = float(ctrl.mean()), float(trt.mean())
    diff = m2 - m1
    lift_pct = (diff / m1 * 100.0) if m1 != 0 else 0.0

    t_res = stats.ttest_ind(trt, ctrl, equal_var=False)
    se = math.sqrt(float(ctrl.var(ddof=1)) / n1 + float(trt.var(ddof=1)) / n2)
    ci_low = diff - 1.959964 * se
    ci_high = diff + 1.959964 * se

    return {
        "n_control": n1,
        "n_treatment": n2,
        "control_mean": round(m1, 6),
        "treatment_mean": round(m2, 6),
        "diff": round(diff, 6),
        "lift_pct": round(lift_pct, 2),
        "ci_95_low": round(ci_low, 6),
        "ci_95_high": round(ci_high, 6),
        "t_stat": round(float(t_res.statistic), 4),
        "p_value": float(t_res.pvalue),
    }


def weekly_night_treatment_effects(
    delivered_df: pd.DataFrame,
    experiment_df: pd.DataFrame,
) -> pd.DataFrame:
    """Compute weekly night orders per assigned user for free_delivery vs control (weeks 9-16)."""
    group_sizes = experiment_df["experiment_group"].value_counts().to_dict()
    base_night = delivered_df.loc[delivered_df["since_launch"] & delivered_df["is_night"]].drop(
        columns=["experiment_group"], errors="ignore"
    )
    night_sl = base_night.merge(
        experiment_df[["customer_id", "experiment_group"]], on="customer_id", how="inner"
    )
    weekly = (
        night_sl.groupby(["week_num", "experiment_group"], as_index=False)["order_id"]
        .count()
        .rename(columns={"order_id": "night_orders"})
    )
    piv = weekly.pivot(index="week_num", columns="experiment_group", values="night_orders").fillna(0).reset_index()
    piv["control_per_user"] = piv["control"] / group_sizes["control"]
    piv["free_delivery_per_user"] = piv["free_delivery"] / group_sizes["free_delivery"]
    piv["lift_pct"] = ((piv["free_delivery_per_user"] - piv["control_per_user"]) / piv["control_per_user"]) * 100.0
    return piv.round(4)
