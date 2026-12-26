"""Automated tests for night/day classification, launch filter, repeat rate, and zero-order store-night costs."""

import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.feature_engineering import add_analytical_features
from src.metrics import compute_night_repeat_rate
from src.unit_economics import build_store_night_grid


def test_night_classification_launch_filter_and_repeat_rate():
    df = pd.DataFrame({
        "order_id": ["O1", "O2", "O3", "O4"],
        "customer_id": ["C1", "C1", "C2", "C3"],
        "store_id": ["SBEN00", "SBEN00", "SBEN00", "SBEN00"],
        "city": ["Bengaluru"] * 4,
        "created_at_ist": [
            "2026-09-27 23:59:59",  # pre-launch
            "2026-09-28 00:00:00",  # post-launch night
            "2026-09-28 03:59:59",  # post-launch night
            "2026-09-28 04:00:00",  # post-launch day
        ],
        "gmv": [400.0, 500.0, 500.0, 600.0],
        "discount": [0.0] * 4,
        "delivery_fee": [15.0] * 4,
        "promised_minutes": [10] * 4,
        "delivered_minutes": [9.0] * 4,
        "refund_gmv": [0.0] * 4,
    })
    rider_costs = pd.DataFrame({"hour": list(range(24)), "rider_cost_per_order": [58.0 if h < 4 else 34.0 for h in range(24)]})
    cost_sheet = {"gross_margin_on_goods": 0.22, "packaging_cost_per_order": 7.0}
    feat = add_analytical_features(df, rider_costs, cost_sheet)

    assert list(feat["since_launch"]) == [False, True, True, True]
    assert list(feat["is_night"]) == [False, True, True, False]

    # Repeat rate on post-launch night orders: C1 has 1, C2 has 1 -> 0%
    rep = compute_night_repeat_rate(feat.loc[feat["since_launch"]])
    assert rep["night_customers"] == 2
    assert rep["night_repeat_rate_pct"] == 0.0


def test_zero_order_store_night_cost_allocation():
    stores = pd.DataFrame({
        "store_id": ["SBEN00", "SBEN01"],
        "city": ["Bengaluru", "Bengaluru"],
        "night_enabled": [True, True],
    })
    delivered = pd.DataFrame({
        "order_id": ["O1"],
        "store_id": ["SBEN00"],
        "order_date": [pd.Timestamp("2026-09-28")],
        "since_launch": [True],
        "is_night": [True],
        "gmv": [500.0],
        "refund_gmv": [0.0],
        "discount": [0.0],
        "net_revenue": [125.0],
        "rider_cost": [58.0],
        "packaging_cost": [7.0],
    })
    grid = build_store_night_grid(delivered, stores, night_store_cost_inr=2300.0)
    assert len(grid) == 2
    assert grid["night_store_cost"].sum() == 4600.0
    assert (grid["night_orders"] == 0).sum() == 1
