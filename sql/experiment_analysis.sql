-- Zippto Night Owl: Experiment Assignment & User-Level Readout

SELECT
    e.experiment_group,
    COUNT(DISTINCT e.customer_id) AS assigned_users,
    COUNT(DISTINCT CASE WHEN o.order_id IS NOT NULL THEN e.customer_id END) AS converted_any_users,
    COUNT(DISTINCT CASE WHEN CAST(strftime('%H', o.created_at_ist) AS INTEGER) < 4 THEN e.customer_id END) AS converted_night_users,
    COUNT(o.order_id) AS total_orders,
    SUM(CASE WHEN CAST(strftime('%H', o.created_at_ist) AS INTEGER) < 4 THEN 1 ELSE 0 END) AS night_orders
FROM experiment_assignment e
LEFT JOIN clean_delivered_orders o
  ON e.customer_id = o.customer_id
 AND o.created_at_ist >= '2026-09-28 00:00:00'
GROUP BY e.experiment_group;
