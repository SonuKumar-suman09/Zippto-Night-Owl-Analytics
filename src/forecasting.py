"""Chronological demand forecasting for Night Owl orders."""

from __future__ import annotations

import numpy as np
import pandas as pd


def forecast_night_demand(delivered_df: pd.DataFrame, horizon_weeks: int = 4) -> dict[str, object]:
    """Fit a linear trend on post-launch weekly night orders with chronological validation and 95% PI."""
    night_sl = delivered_df.loc[delivered_df["since_launch"] & delivered_df["is_night"]]
    weekly = (
        night_sl.groupby("week_num", as_index=False)["order_id"]
        .count()
        .rename(columns={"order_id": "night_orders"})
        .sort_values("week_num")
        .reset_index(drop=True)
    )
    if len(weekly) < 4:
        return {"history": weekly, "forecast": pd.DataFrame(), "mae_val": None, "mape_val": None}

    # Chronological split: train on first N-2 weeks, validate on last 2 weeks
    train = weekly.iloc[:-2]
    val = weekly.iloc[-2:]
    slope, intercept = np.polyfit(train["week_num"], train["night_orders"], 1)
    val_pred = slope * val["week_num"] + intercept
    mae_val = float(np.mean(np.abs(val["night_orders"] - val_pred)))
    mape_val = float(np.mean(np.abs((val["night_orders"] - val_pred) / val["night_orders"])) * 100)

    # Refit on all post-launch weeks
    slope_full, intercept_full = np.polyfit(weekly["week_num"], weekly["night_orders"], 1)
    resid_std = float(np.std(weekly["night_orders"] - (slope_full * weekly["week_num"] + intercept_full), ddof=1))
    last_week = int(weekly["week_num"].max())
    future_weeks = np.arange(last_week + 1, last_week + 1 + horizon_weeks)
    preds = slope_full * future_weeks + intercept_full
    forecast_df = pd.DataFrame({
        "week_num": future_weeks,
        "forecast_night_orders": np.round(preds, 1),
        "ci_95_low": np.round(preds - 1.96 * resid_std, 1),
        "ci_95_high": np.round(preds + 1.96 * resid_std, 1),
    })
    return {
        "history": weekly,
        "forecast": forecast_df,
        "mae_val": round(mae_val, 2),
        "mape_val": round(mape_val, 2),
    }
