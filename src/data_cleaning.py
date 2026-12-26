"""Complete data cleaning pipeline and audit generator for Zippto Night Owl v1.1."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from src.data_loader import PROCESSED_DIR, EXPORTS_DIR, load_raw_tables

CITY_MAPPING: dict[str, str] = {
    "Bengaluru": "Bengaluru",
    "bengaluru": "Bengaluru",
    "Bangalore": "Bengaluru",
    "BLR": "Bengaluru",
    "Mumbai": "Mumbai",
    "mumbai": "Mumbai",
    "Bombay": "Mumbai",
    "Gurugram": "Gurugram",
    "gurugram": "Gurugram",
    "Gurgaon": "Gurugram",
    "Hyderabad": "Hyderabad",
    "hyderabad": "Hyderabad",
    "Hyd": "Hyderabad",
}


def standardize_cities(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Preserve city_raw and map city spellings to 4 canonical cities."""
    out = df.copy()
    out["city_raw"] = out["city"].astype(str)
    mapped = out["city_raw"].str.strip().map(CITY_MAPPING)
    unmapped = out.loc[mapped.isna(), "city_raw"].unique().tolist()
    if unmapped:
        raise ValueError(f"Unmapped city values encountered: {unmapped}")
    corrected = int((out["city_raw"] != mapped).sum())
    out["city"] = mapped
    return out, corrected


def normalize_timestamps_to_ist(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Convert legacy_pos UTC timestamps and app naive IST timestamps to Asia/Kolkata."""
    out = df.copy()
    utc_mask = (out["source_system"] == "legacy_pos") | out["created_at"].astype(str).str.endswith("Z")
    utc_count = int(utc_mask.sum())
    out["is_utc_raw"] = utc_mask

    ist_series = pd.Series(pd.NaT, index=out.index, dtype="datetime64[ns]")
    if utc_mask.any():
        utc_dt = pd.to_datetime(out.loc[utc_mask, "created_at"], utc=True, errors="raise")
        ist_series.loc[utc_mask] = utc_dt.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)

    app_mask = ~utc_mask
    if app_mask.any():
        app_dt = pd.to_datetime(out.loc[app_mask, "created_at"], errors="raise")
        ist_series.loc[app_mask] = app_dt

    out["created_at_ist"] = ist_series
    return out, utc_count


def clean_orders_pipeline(raw_orders: pd.DataFrame) -> dict[str, object]:
    """Execute the full, auditable cleaning pipeline on raw orders.csv."""
    audit_rows: list[dict[str, object]] = []
    n_raw = len(raw_orders)

    # 1. Exact duplicate rows
    df1 = raw_orders.drop_duplicates(keep="first").copy()
    exact_dups_removed = n_raw - len(df1)
    audit_rows.append({
        "issue_name": "Exact duplicate rows",
        "affected_rows": exact_dups_removed,
        "original_values": "Identical full rows across all 15 columns",
        "cleaning_rule": "Drop exact duplicates keeping first occurrence",
        "rows_removed": exact_dups_removed,
        "rows_corrected": 0,
        "before_count": n_raw,
        "after_count": len(df1),
    })

    # 2. City standardization (before cross-system dedup so city variations don't mask dupes)
    df2, city_corrected = standardize_cities(df1)
    audit_rows.append({
        "issue_name": "Inconsistent city spellings",
        "affected_rows": city_corrected,
        "original_values": "bengaluru, Bangalore, BLR, mumbai, Bombay, gurugram, Gurgaon, hyderabad, Hyd",
        "cleaning_rule": "Map 13 raw spellings to 4 canonical cities while preserving city_raw",
        "rows_removed": 0,
        "rows_corrected": city_corrected,
        "before_count": len(df1),
        "after_count": len(df2),
    })

    # 3. UTC vs IST timestamp normalization
    df3, utc_rows_raw = normalize_timestamps_to_ist(df2)
    utc_rows_total_raw = int(((raw_orders["source_system"] == "legacy_pos") | raw_orders["created_at"].astype(str).str.endswith("Z")).sum())
    audit_rows.append({
        "issue_name": "Mixed UTC and IST timestamps",
        "affected_rows": utc_rows_total_raw,
        "original_values": "legacy_pos timestamps in UTC (...Z); app timestamps in naive IST",
        "cleaning_rule": "Convert UTC timestamps to Asia/Kolkata (+05:30) and normalize all to naive IST",
        "rows_removed": 0,
        "rows_corrected": utc_rows_raw,
        "before_count": len(df2),
        "after_count": len(df3),
    })

    # 4. Cross-system duplicate order_ids (prefer app over legacy_pos)
    df3 = df3.sort_values(["order_id", "source_system"], ascending=[True, True])
    before_oid = len(df3)
    df4 = df3.drop_duplicates(subset=["order_id"], keep="first").copy()
    oid_dups_removed = before_oid - len(df4)
    total_dups_removed = exact_dups_removed + oid_dups_removed
    audit_rows.append({
        "issue_name": "Cross-system duplicate order_id",
        "affected_rows": oid_dups_removed,
        "original_values": "Same order_id logged by both app (IST) and legacy_pos (UTC)",
        "cleaning_rule": "Deduplicate on order_id after IST & city normalization (keep app record)",
        "rows_removed": oid_dups_removed,
        "rows_corrected": 0,
        "before_count": before_oid,
        "after_count": len(df4),
    })

    # 5. Exclude verified test orders
    before_test = len(df4)
    test_removed = int(df4["is_test"].sum())
    df5 = df4.loc[~df4["is_test"]].copy()
    audit_rows.append({
        "issue_name": "Test orders (is_test=True)",
        "affected_rows": test_removed,
        "original_values": "is_test == True",
        "cleaning_rule": "Exclude verified internal test orders from business analysis",
        "rows_removed": test_removed,
        "rows_corrected": 0,
        "before_count": before_test,
        "after_count": len(df5),
    })

    # 6. Separate cancelled & refunded rows from delivered orders, and reconcile refunds
    cancelled_df = df5.loc[df5["status"] == "CANCELLED"].copy()
    refunds_df = df5.loc[df5["status"] == "REFUNDED"].copy()
    refunds_df["base_order_id"] = refunds_df["order_id"].str.replace(r"-R$", "", regex=True)

    refund_agg = (
        refunds_df.groupby("base_order_id", as_index=False)["gmv"]
        .sum()
        .rename(columns={"base_order_id": "order_id", "gmv": "refund_gmv_signed"})
    )
    refund_agg["refund_gmv"] = refund_agg["refund_gmv_signed"].abs()

    delivered_df = df5.loc[df5["status"] == "DELIVERED"].copy()
    delivered_df = delivered_df.merge(refund_agg[["order_id", "refund_gmv"]], on="order_id", how="left")
    delivered_df["refund_gmv"] = delivered_df["refund_gmv"].fillna(0.0)
    delivered_df["is_refunded"] = delivered_df["refund_gmv"] > 0

    audit_rows.append({
        "issue_name": "Cancelled orders excluded from delivered",
        "affected_rows": len(cancelled_df),
        "original_values": "status == CANCELLED (delivered_minutes is NaN)",
        "cleaning_rule": "Move to clean_cancelled_orders; exclude from delivered orders",
        "rows_removed": len(cancelled_df),
        "rows_corrected": 0,
        "before_count": len(df5),
        "after_count": len(df5) - len(cancelled_df),
    })

    audit_rows.append({
        "issue_name": "Refund rows reconciled to delivered orders",
        "affected_rows": len(refunds_df),
        "original_values": "status == REFUNDED, negative gmv, order_id suffixed with -R",
        "cleaning_rule": "Strip -R suffix, aggregate refund_gmv, join to delivered orders without double-counting",
        "rows_removed": len(refunds_df),
        "rows_corrected": int(delivered_df["is_refunded"].sum()),
        "before_count": len(df5) - len(cancelled_df),
        "after_count": len(delivered_df),
    })

    audit_df = pd.DataFrame(audit_rows)
    return {
        "delivered": delivered_df.reset_index(drop=True),
        "refunds": refunds_df.reset_index(drop=True),
        "cancelled": cancelled_df.reset_index(drop=True),
        "all_valid": df5.reset_index(drop=True),
        "audit": audit_df,
        "summary": {
            "raw_rows": n_raw,
            "exact_duplicates_removed": exact_dups_removed,
            "cross_system_duplicates_removed": oid_dups_removed,
            "total_duplicates_removed": total_dups_removed,
            "utc_raw_rows": utc_rows_total_raw,
            "test_orders_removed": test_removed,
            "cancelled_orders": len(cancelled_df),
            "refund_rows": len(refunds_df),
            "delivered_orders": len(delivered_df),
        },
    }


def run_and_save_cleaning(
    processed_dir: Path | None = None,
    exports_dir: Path | None = None,
) -> dict[str, object]:
    """Run cleaning on raw_orders and save cleaned CSVs and cleaning_audit.csv."""
    p_dir = processed_dir or PROCESSED_DIR
    e_dir = exports_dir or EXPORTS_DIR
    p_dir.mkdir(parents=True, exist_ok=True)
    e_dir.mkdir(parents=True, exist_ok=True)

    tables = load_raw_tables()
    res = clean_orders_pipeline(tables["orders"])
    res["delivered"].to_csv(p_dir / "clean_delivered_orders.csv", index=False)
    res["refunds"].to_csv(p_dir / "clean_refunds.csv", index=False)
    res["cancelled"].to_csv(p_dir / "clean_cancelled_orders.csv", index=False)
    res["all_valid"].to_csv(p_dir / "clean_all_orders.csv", index=False)
    res["audit"].to_csv(e_dir / "cleaning_audit.csv", index=False)
    return res
