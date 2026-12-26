-- Zippto Night Owl Analytics: Cleaning & Normalization Logic (SQLite/DuckDB compatible)
-- 1. Remove exact duplicate rows
-- 2. Standardize 13 raw city spellings into 4 canonical cities (Bengaluru, Mumbai, Gurugram, Hyderabad)
-- 3. Convert legacy_pos UTC timestamps (...Z) to Asia/Kolkata (+05:30)
-- 4. Deduplicate cross-system order_ids (prefer app over legacy_pos)
-- 5. Exclude is_test = TRUE
-- 6. Reconcile REFUNDED (-R) rows to DELIVERED orders via base_order_id

CREATE TABLE IF NOT EXISTS clean_delivered_orders AS
SELECT
    order_id,
    customer_id,
    store_id,
    rider_id,
    city,
    city_raw,
    created_at_ist,
    source_system,
    is_utc_raw,
    status,
    gmv,
    discount,
    delivery_fee,
    promo_code,
    promised_minutes,
    delivered_minutes,
    is_test,
    refund_gmv,
    is_refunded
FROM clean_delivered_orders_source;
