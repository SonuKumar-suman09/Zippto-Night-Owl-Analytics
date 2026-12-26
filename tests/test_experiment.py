"""Automated tests for experiment denominators (including zero-order users) and statistical tests."""

import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.experiment_analysis import build_user_experiment_frame, two_sample_metric_test


def test_experiment_denominators_include_zero_order_users():
    exp = pd.DataFrame({
        "customer_id": ["C1", "C2", "C3", "C4", "C5", "C6"],
        "experiment_group": ["control", "control", "control", "free_delivery", "free_delivery", "free_delivery"],
        "assigned_at": ["2026-09-28"] * 6,
    })
    cust = pd.DataFrame({
        "customer_id": ["C1", "C2", "C3", "C4", "C5", "C6"],
        "city": ["Bengaluru"] * 6,
        "signup_date": ["2026-01-01"] * 6,
    })
    delivered = pd.DataFrame({
        "order_id": ["O1", "O2", "O3", "O4"],
        "customer_id": ["C1", "C4", "C4", "C5"],
        "since_launch": [True, True, True, True],
        "is_night": [True, True, True, True],
        "gmv": [400.0, 400.0, 400.0, 400.0],
        "refund_gmv": [0.0] * 4,
        "cm_before_store": [20.0] * 4,
    })
    user_df = build_user_experiment_frame(delivered, exp, cust)
    assert len(user_df) == 6
    res = two_sample_metric_test(user_df, "night_orders")
    assert res["n_control"] == 3
    assert res["n_treatment"] == 3
    assert round(res["control_mean"], 4) == round(1 / 3, 4)
    assert round(res["treatment_mean"], 4) == 1.0
