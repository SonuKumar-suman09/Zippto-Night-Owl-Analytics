# Dataset Inventory — Zippto Night Owl (v1.1)

**Source Archive:** `data/raw/zippto_night_owl_v1.1.zip`  
**Extracted Directory:** `data/raw/extracted/` (preserved unmodified)

## Source Files

| File | Format | Rows | Columns | Primary Key | Description |
| :--- | :--- | ---: | ---: | :--- | :--- |
| `orders.csv` | CSV | 340,249 | 15 | `order_id` (after dedup) | Raw order, cancellation, and refund (`-R`) transactions across 16 weeks (from 2026-08-03 IST). |
| `customers.csv` | CSV | 42,000 | 3 | `customer_id` | Customer dimension with home city and signup date. |
| `stores.csv` | CSV | 28 | 3 | `store_id` | Dark-store dimension (7 stores per city; 4 `night_enabled=True` per city = 16 total night stores). |
| `riders.csv` | CSV | 240 | 2 | `rider_id` | Rider dimension (60 riders per city). |
| `experiment_assignment.csv` | CSV | 42,000 | 3 | `customer_id` | Customer-level A/B assignment (`free_delivery`: 21,098; `control`: 20,902) on `2026-09-28`. |
| `cost_rider_by_hour.csv` | CSV | 24 | 2 | `hour` | Hourly rider payout per order (INR 58 for hours 0–3, INR 42 for hours 4–5 & 22–23, INR 34 for hours 6–21). |
| `cost_sheet.json` | JSON | — | 4 keys | — | Unit economics parameters: `gross_margin_on_goods=0.22`, `packaging_cost_per_order=7.0`, `night_store_cost_per_store_per_night_inr=2300.0`. |
| `questions.md` | Markdown | — | — | — | Official definitions and 12 business questions for the assessment. |
| `README.md` | Markdown | — | — | — | Dataset v1.1 release notes. |

## Observed Data Quality Issues in `orders.csv`

1. **Exact Duplicate Rows:** 1,133 exact duplicate rows (`keep='first'`).
2. **Cross-System Duplicate `order_id`s:** After exact deduplication, 2,569 `order_id`s (5,138 rows) still appear twice (`DELIVERED`: 2,424, `REFUNDED`: 81, `CANCELLED`: 64) because the same order was logged by both `app` (IST) and `legacy_pos` (UTC), often with differing `city` spelling. Total duplicate rows to remove = **3,702** (340,249 raw rows -> 336,547 unique `order_id`s).
3. **Inconsistent City Spellings:** 13 raw `city` values mapping to 4 canonical cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`).
4. **Mixed Timezones:** 102,224 rows from `legacy_pos` are UTC (`YYYY-MM-DDTHH:MM:SSZ`); 238,025 rows from `app` are naive IST (`YYYY-MM-DD HH:MM:SS`).
5. **Test Orders:** 917 rows have `is_test=True` (886 `DELIVERED`, 31 `CANCELLED`, 0 `REFUNDED`).
6. **Refund Rows:** 10,128 raw rows (10,005 unique after dedup) have `status='REFUNDED'`, negative `gmv`, `delivered_minutes=NaN`, and `order_id` suffixed with `-R` linking to the original `DELIVERED` order.
7. **Cancelled Orders:** 8,793 raw rows have `status='CANCELLED'` and `delivered_minutes=NaN`.
