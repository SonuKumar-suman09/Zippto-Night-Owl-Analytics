"""Automated tests for cleaning, city standardization, UTC->IST, duplicates, refunds, and test orders."""

import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data_cleaning import clean_orders_pipeline, standardize_cities, normalize_timestamps_to_ist
from src.validation import validate_clean_delivered_orders


def test_city_standardization_and_utc_to_ist():
    df = pd.DataFrame({
        "order_id": ["O1", "O2"],
        "customer_id": ["C1", "C2"],
        "store_id": ["SBEN00", "SMUM00"],
        "rider_id": ["RBEN000", "RMUM000"],
        "city": ["BLR", "Bombay"],
        "created_at": ["2026-09-27T18:30:00Z", "2026-09-28 00:00:00"],
        "source_system": ["legacy_pos", "app"],
        "status": ["DELIVERED", "DELIVERED"],
        "gmv": [500.0, 400.0],
        "discount": [0.0, 0.0],
        "delivery_fee": [15.0, 15.0],
        "promo_code": [None, None],
        "promised_minutes": [10, 10],
        "delivered_minutes": [9.0, 8.0],
        "is_test": [False, False],
    })
    df_city, corrected = standardize_cities(df)
    assert corrected == 2
    assert list(df_city["city"]) == ["Bengaluru", "Mumbai"]
    assert list(df_city["city_raw"]) == ["BLR", "Bombay"]

    df_ts, utc_cnt = normalize_timestamps_to_ist(df_city)
    assert utc_cnt == 1
    assert df_ts.loc[0, "created_at_ist"] == pd.Timestamp("2026-09-28 00:00:00")


def test_dedup_test_exclusion_and_refund_reconciliation():
    df = pd.DataFrame({
        "order_id": ["O1", "O1", "O1", "O1-R", "O2"],
        "customer_id": ["C1", "C1", "C1", "C1", "C2"],
        "store_id": ["SBEN00"] * 5,
        "rider_id": ["RBEN000"] * 5,
        "city": ["Bengaluru", "Bengaluru", "BLR", "Bengaluru", "Mumbai"],
        "created_at": [
            "2026-09-28 01:00:00",
            "2026-09-28 01:00:00",
            "2026-09-27T19:30:00Z",
            "2026-09-28 02:00:00",
            "2026-09-28 03:00:00",
        ],
        "source_system": ["app", "app", "legacy_pos", "app", "app"],
        "status": ["DELIVERED", "DELIVERED", "DELIVERED", "REFUNDED", "DELIVERED"],
        "gmv": [500.0, 500.0, 500.0, -500.0, 300.0],
        "discount": [0.0] * 5,
        "delivery_fee": [15.0, 15.0, 15.0, 0.0, 15.0],
        "promo_code": [None] * 5,
        "promised_minutes": [10] * 5,
        "delivered_minutes": [9.0, 9.0, 9.0, None, 8.0],
        "is_test": [False, False, False, False, True],
    })
    res = clean_orders_pipeline(df)
    assert res["summary"]["exact_duplicates_removed"] == 1
    assert res["summary"]["cross_system_duplicates_removed"] == 1
    assert res["summary"]["test_orders_removed"] == 1
    assert res["summary"]["delivered_orders"] == 1
    assert res["delivered"].loc[0, "refund_gmv"] == 500.0
    assert validate_clean_delivered_orders(res["delivered"]).passed
