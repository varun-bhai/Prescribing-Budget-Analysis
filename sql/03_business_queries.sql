-- Identify the largest observed chemical-level cost changes. No patient/case-mix adjustment.
WITH annual AS (
 SELECT chemical,
 CASE WHEN month BETWEEN :base_start AND :base_end THEN 'base' ELSE 'current' END AS period,
 SUM(nic) AS nic, SUM(actual_cost) AS actual_cost, SUM(items) AS items
 FROM product_month
 WHERE month BETWEEN :base_start AND :current_end
 GROUP BY chemical, period
), compared AS (
 SELECT chemical,
 SUM(CASE WHEN period='base' THEN nic ELSE 0 END) AS base_nic,
 SUM(CASE WHEN period='current' THEN nic ELSE 0 END) AS current_nic,
 SUM(CASE WHEN period='base' THEN actual_cost ELSE 0 END) AS base_actual_cost,
 SUM(CASE WHEN period='current' THEN actual_cost ELSE 0 END) AS current_actual_cost
 FROM annual GROUP BY chemical
)
SELECT *, current_actual_cost-base_actual_cost AS adjusted_cost_change,
 RANK() OVER(ORDER BY current_actual_cost-base_actual_cost DESC) AS change_rank
FROM compared ORDER BY change_rank;
