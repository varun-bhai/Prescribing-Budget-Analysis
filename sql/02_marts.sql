DROP VIEW IF EXISTS product_month;
CREATE VIEW product_month AS
SELECT source_month AS month, product_key, chemical,
 SUM(items) AS items, SUM(total_quantity) AS total_quantity,
 SUM(nic) AS nic, SUM(actual_cost) AS actual_cost, COUNT(*) AS source_rows
FROM prescribing_raw GROUP BY source_month, product_key, chemical;

DROP VIEW IF EXISTS practice_month;
CREATE VIEW practice_month AS
SELECT source_month AS month, practice_code, chemical,
 SUM(items) AS items, SUM(total_quantity) AS total_quantity,
 SUM(nic) AS nic, SUM(actual_cost) AS actual_cost
FROM prescribing_raw GROUP BY source_month, practice_code, chemical;

DROP VIEW IF EXISTS monthly_budget;
CREATE VIEW monthly_budget AS
SELECT month, SUM(items) AS items, SUM(nic) AS nic,
 SUM(actual_cost) AS actual_cost, COUNT(DISTINCT product_key) AS presentations
FROM product_month GROUP BY month;
