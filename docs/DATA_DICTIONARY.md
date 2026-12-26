# Data Dictionary — Zippto Night Owl Analytics

## 1. `orders.csv` (Fact Table)

| Column | Raw Type | Nullable | Description & Notes |
| :--- | :--- | :--- | :--- |
| `order_id` | string | No | Unique order identifier (`O0000001`). Refund rows carry `-R` suffix (`O0000001-R`). |
| `customer_id` | string | No | Foreign key to `customers.customer_id` and `experiment_assignment.customer_id`. |
| `store_id` | string | No | Foreign key to `stores.store_id`. |
| `rider_id` | string | No | Foreign key to `riders.rider_id`. |
| `city` | string | No | City name (13 raw variants standardized to `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`). |
| `created_at` | string | No | Order creation timestamp. UTC (`...Z`) when `source_system='legacy_pos'`; naive IST when `source_system='app'`. |
| `source_system` | string | No | Ingestion source: `app` (238,025 raw rows) or `legacy_pos` (102,224 raw rows). |
| `status` | string | No | Order status: `DELIVERED`, `REFUNDED`, or `CANCELLED`. |
| `gmv` | float64 | No | Gross Merchandise Value in INR (positive for `DELIVERED`/`CANCELLED`, negative for `REFUNDED`). |
| `discount` | float64 | No | Promotional discount in INR (`>= 0`). |
| `delivery_fee` | float64 | No | Delivery fee charged to customer in INR (`0.0`, `15.0`, or `25.0`). |
| `promo_code` | string | Yes | Applied promo code (`SAVE15`, `NIGHT15`, or null). |
| `promised_minutes` | int64 | No | Promised delivery SLA in minutes (`10` or `15`). |
| `delivered_minutes` | float64 | Yes | Actual delivery time in minutes (non-null for all `DELIVERED`; null for `CANCELLED` and `REFUNDED`). |
| `is_test` | bool | No | `True` for internal test orders (excluded from business analysis). |

## 2. `customers.csv` (Dimension)

| Column | Raw Type | Description |
| :--- | :--- | :--- |
| `customer_id` | string (PK) | Unique customer ID (`C000000`–`C041999`). |
| `city` | string | Customer's canonical city. |
| `signup_date` | date string | Account registration date (`YYYY-MM-DD`). |

## 3. `stores.csv` (Dimension)

| Column | Raw Type | Description |
| :--- | :--- | :--- |
| `store_id` | string (PK) | Unique store ID (28 stores total). |
| `city` | string | Canonical city. |
| `night_enabled` | bool | `True` for the 16 stores operating during Night Owl hours (00:00–04:00 IST). |

## 4. `riders.csv` (Dimension)

| Column | Raw Type | Description |
| :--- | :--- | :--- |
| `rider_id` | string (PK) | Unique rider ID (240 riders total). |
| `city` | string | Canonical city. |

## 5. `experiment_assignment.csv` (Experiment Dimension)

| Column | Raw Type | Description |
| :--- | :--- | :--- |
| `customer_id` | string (PK/FK) | Customer ID (1:1 with `customers.csv`). |
| `experiment_group` | string | `free_delivery` (21,098 users) or `control` (20,902 users). |
| `assigned_at` | date string | Experiment assignment date (`2026-09-28`). |

## 6. Cost Parameters (`cost_sheet.json` & `cost_rider_by_hour.csv`)

- `gross_margin_on_goods`: `0.22` (Net revenue = `0.22 * (GMV - discount) + delivery_fee`)
- `packaging_cost_per_order`: `7.0` INR per order
- `night_store_cost_per_store_per_night_inr`: `2300.0` INR per night-enabled store per night (00:00–04:00 IST) since launch (`2026-09-28`), including store-nights with zero orders.
- `rider_cost_per_order`: Lookup by IST `order_hour` (`0–3`: 58 INR, `4–5` & `22–23`: 42 INR, `6–21`: 34 INR).
