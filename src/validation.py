"""Schema and data-quality validation checks for Zippto Night Owl."""

from __future__ import annotations

from dataclasses import dataclass
import pandas as pd

REQUIRED_CLEAN_COLUMNS = [
    "order_id",
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at_ist",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
]

CANONICAL_CITIES = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}


@dataclass
class ValidationResult:
    passed: bool
    missing_columns: list[str]
    duplicate_order_ids: int
    invalid_cities: int
    test_orders_remaining: int
    negative_gmv_rows: int
    null_delivered_minutes: int


def validate_clean_delivered_orders(df: pd.DataFrame) -> ValidationResult:
    """Validate that cleaned delivered orders satisfy all quality invariants."""
    missing = [c for c in REQUIRED_CLEAN_COLUMNS if c not in df.columns]
    dup_ids = int(df["order_id"].duplicated().sum()) if "order_id" in df.columns else 0
    invalid_cities = int((~df["city"].isin(CANONICAL_CITIES)).sum()) if "city" in df.columns else 0
    test_rem = int(df["is_test"].sum()) if "is_test" in df.columns else 0
    neg_gmv = int((df["gmv"] <= 0).sum()) if "gmv" in df.columns else 0
    null_deliv = int(df["delivered_minutes"].isna().sum()) if "delivered_minutes" in df.columns else 0

    passed = (
        not missing
        and dup_ids == 0
        and invalid_cities == 0
        and test_rem == 0
        and neg_gmv == 0
        and null_deliv == 0
    )
    return ValidationResult(
        passed=passed,
        missing_columns=missing,
        duplicate_order_ids=dup_ids,
        invalid_cities=invalid_cities,
        test_orders_remaining=test_rem,
        negative_gmv_rows=neg_gmv,
        null_delivered_minutes=null_deliv,
    )
