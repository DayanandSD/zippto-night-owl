-- DuckDB. Raw CSVs in data/. 1) normalise time + city, 2) dedupe, 3) drop test, 4) split orders/refunds
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', header=true,
  types={'created_at':'VARCHAR','promo_code':'VARCHAR'});
CREATE OR REPLACE TABLE std AS SELECT * REPLACE (
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'blr' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city),
  CASE WHEN created_at LIKE '%Z'
    THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
    ELSE CAST(created_at AS TIMESTAMP) END AS ist
FROM raw;
CREATE OR REPLACE TABLE dedup AS SELECT * FROM std
  QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system)=1;
CREATE OR REPLACE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund
  FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;
CREATE OR REPLACE TABLE stores AS SELECT * FROM 'data/stores.csv';
CREATE OR REPLACE TABLE exp AS SELECT * FROM 'data/experiment_assignment.csv';
CREATE OR REPLACE TABLE rider AS SELECT * FROM 'data/cost_rider_by_hour.csv';
CREATE OR REPLACE TABLE orders AS
SELECT d.order_id,d.customer_id,d.store_id,d.city,d.ist,d.gmv,d.discount,d.delivery_fee,
  d.promised_minutes,d.delivered_minutes, coalesce(f.refund,0) AS refund, e.experiment_group AS grp,
  hour(d.ist)<4 AS night, d.ist>=TIMESTAMP '2026-09-28' AS since_launch,
  r.rider_cost_per_order AS rider_cost,
  0.22*(d.gmv-d.discount)+d.delivery_fee AS net_revenue
FROM dedup d LEFT JOIN refunds f USING(order_id) JOIN rider r ON r.hour=hour(d.ist)
LEFT JOIN exp e USING(customer_id)
WHERE d.status='DELIVERED' AND NOT d.is_test;
-- night store cost: every night-enabled store x every night since launch (incl. empty store-nights)
CREATE OR REPLACE TABLE night_cost AS
SELECT city, CAST(n AS DATE) AS night_date, (count(*)*2300)::DOUBLE AS cost
FROM stores, generate_series(TIMESTAMP '2026-09-28', TIMESTAMP '2026-11-22', INTERVAL 1 DAY) t(n)
WHERE night_enabled GROUP BY 1,2;
