-- Zippto Night Owl: All 12 Business Questions (SQLite / Standard SQL)
-- Definitions:
--   Night = order_hour >= 0 AND order_hour < 4 (00:00 to 04:00 IST)
--   Since launch = created_at_ist >= '2026-09-28 00:00:00'

-- Q1: Total delivered orders after cleaning (all 16 weeks)
SELECT COUNT(*) AS total_delivered_orders
FROM clean_delivered_orders;

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked
SELECT
    city,
    ROUND(SUM(gmv - refund_gmv), 2) AS net_gmv
FROM clean_delivered_orders
WHERE created_at_ist >= '2026-09-28 00:00:00'
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3: Night order share since launch (%)
SELECT
    ROUND(100.0 * AVG(CASE WHEN CAST(strftime('%H', created_at_ist) AS INTEGER) < 4 THEN 1.0 ELSE 0.0 END), 2) AS night_order_share_pct
FROM clean_delivered_orders
WHERE created_at_ist >= '2026-09-28 00:00:00';

-- Q4: Average order value (GMV) of night and day orders since launch
SELECT
    CASE WHEN CAST(strftime('%H', created_at_ist) AS INTEGER) < 4 THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS shift,
    ROUND(AVG(gmv), 2) AS avg_gmv
FROM clean_delivered_orders
WHERE created_at_ist >= '2026-09-28 00:00:00'
GROUP BY shift
ORDER BY shift DESC;

-- Q5: On-time % (delivered_minutes <= promised_minutes) for night and day since launch
SELECT
    CASE WHEN CAST(strftime('%H', created_at_ist) AS INTEGER) < 4 THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS shift,
    ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
FROM clean_delivered_orders
WHERE created_at_ist >= '2026-09-28 00:00:00'
GROUP BY shift
ORDER BY shift DESC;

-- Q6: Contribution margin per order for night and day since launch (including zero-order store-nights)
WITH launch_dates AS (
    SELECT DISTINCT DATE(created_at_ist) AS order_date
    FROM clean_delivered_orders
    WHERE created_at_ist >= '2026-09-28 00:00:00'
),
night_store_cost_total AS (
    SELECT COUNT(*) * 2300.0 AS total_store_cost
    FROM stores s
    CROSS JOIN launch_dates d
    WHERE s.night_enabled = 1
),
shift_totals AS (
    SELECT
        CASE WHEN CAST(strftime('%H', o.created_at_ist) AS INTEGER) < 4 THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS shift,
        COUNT(*) AS orders,
        SUM(0.22 * ((o.gmv - o.refund_gmv) - o.discount) + o.delivery_fee) AS net_revenue,
        SUM(r.rider_cost_per_order) AS rider_cost,
        COUNT(*) * 7.0 AS packaging_cost
    FROM clean_delivered_orders o
    JOIN cost_rider_by_hour r
      ON CAST(strftime('%H', o.created_at_ist) AS INTEGER) = r.hour
    WHERE o.created_at_ist >= '2026-09-28 00:00:00'
    GROUP BY shift
)
SELECT
    st.shift,
    st.orders,
    ROUND((st.net_revenue - st.rider_cost - st.packaging_cost - CASE WHEN st.shift = 'Night (00-04 IST)' THEN nsc.total_store_cost ELSE 0.0 END) / st.orders, 2) AS cm_per_order
FROM shift_totals st
CROSS JOIN night_store_cost_total nsc
ORDER BY st.shift DESC;

-- Q7: City with the most negative contribution margin per night order
WITH launch_dates AS (
    SELECT DISTINCT DATE(created_at_ist) AS order_date
    FROM clean_delivered_orders
    WHERE created_at_ist >= '2026-09-28 00:00:00'
),
city_store_cost AS (
    SELECT s.city, COUNT(*) * 2300.0 AS store_cost
    FROM stores s
    CROSS JOIN launch_dates d
    WHERE s.night_enabled = 1
    GROUP BY s.city
),
city_night_orders AS (
    SELECT
        o.city,
        COUNT(*) AS orders,
        SUM(0.22 * ((o.gmv - o.refund_gmv) - o.discount) + o.delivery_fee) AS net_revenue,
        SUM(r.rider_cost_per_order) AS rider_cost,
        COUNT(*) * 7.0 AS packaging_cost
    FROM clean_delivered_orders o
    JOIN cost_rider_by_hour r
      ON CAST(strftime('%H', o.created_at_ist) AS INTEGER) = r.hour
    WHERE o.created_at_ist >= '2026-09-28 00:00:00'
      AND CAST(strftime('%H', o.created_at_ist) AS INTEGER) < 4
    GROUP BY o.city
)
SELECT
    cno.city,
    ROUND((cno.net_revenue - cno.rider_cost - cno.packaging_cost - csc.store_cost) / cno.orders, 2) AS cm_per_night_order
FROM city_night_orders cno
JOIN city_store_cost csc ON cno.city = csc.city
ORDER BY cm_per_night_order ASC;

-- Q8: Night repeat rate (% of night customers since launch with >= 2 night orders)
WITH cust_night AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM clean_delivered_orders
    WHERE created_at_ist >= '2026-09-28 00:00:00'
      AND CAST(strftime('%H', created_at_ist) AS INTEGER) < 4
    GROUP BY customer_id
)
SELECT
    ROUND(100.0 * AVG(CASE WHEN night_orders >= 2 THEN 1.0 ELSE 0.0 END), 2) AS night_repeat_rate_pct
FROM cust_night;

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day since launch
SELECT
    CASE WHEN CAST(strftime('%H', created_at_ist) AS INTEGER) < 4 THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS shift,
    ROUND(100.0 * SUM(refund_gmv) / SUM(gmv), 2) AS refund_rate_pct
FROM clean_delivered_orders
WHERE created_at_ist >= '2026-09-28 00:00:00'
GROUP BY shift
ORDER BY shift DESC;

-- Q10: Number of duplicate order rows removed (exact + cross-system)
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed
FROM raw_orders;

-- Q11: Number of raw rows with timestamps stamped in UTC
SELECT COUNT(*) AS utc_raw_rows
FROM raw_orders
WHERE source_system = 'legacy_pos' OR created_at LIKE '%Z';

-- Q12: Experiment night orders per assigned user (free_delivery vs control) and % lift
WITH user_night AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(o.order_id) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN clean_delivered_orders o
      ON e.customer_id = o.customer_id
     AND o.created_at_ist >= '2026-09-28 00:00:00'
     AND CAST(strftime('%H', o.created_at_ist) AS INTEGER) < 4
    GROUP BY e.customer_id, e.experiment_group
),
grp AS (
    SELECT
        experiment_group,
        AVG(night_orders) AS night_orders_per_user
    FROM user_night
    GROUP BY experiment_group
)
SELECT
    ROUND(MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_orders_per_user END), 4) AS free_delivery_per_user,
    ROUND(MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_user END), 4) AS control_per_user,
    ROUND(100.0 * (MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_orders_per_user END) - MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_user END)) / MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_user END), 2) AS lift_pct
FROM grp;
