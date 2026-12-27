# Answer table

## Q1. Delivered orders after cleaning
**Answer:** 316981
```sql
SELECT count(*) FROM orders;
```

## Q2. Net GMV by city since launch
**Answer:** Bengaluru 32123771.74; Mumbai 29164027.49; Gurugram 17017372.66; Hyderabad 16815852.52
```sql
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
```

## Q3. Night share of orders %
**Answer:** 16.89
```sql
SELECT round(100*avg(night::INT),2) FROM orders WHERE since_launch;
```

## Q4. AOV night / day (INR)
**Answer:** night 475.08; day 575.3
```sql
SELECT CASE WHEN night THEN 'night' ELSE 'day' END p, round(avg(gmv),2) FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q5. On-time % night / day
**Answer:** night 80.31; day 66.58
```sql
SELECT CASE WHEN night THEN 'night' ELSE 'day' END p, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q6. Contribution margin per order night / day (INR)
**Answer:** night -21.52; day 97.17
```sql
SELECT CASE WHEN night THEN 'night' ELSE 'day' END p,
 round((sum(net_revenue-rider_cost-7) - CASE WHEN night THEN (SELECT sum(cost) FROM night_cost) ELSE 0 END)/count(*),2)
FROM orders WHERE since_launch GROUP BY night ORDER BY 1 DESC;
```

## Q7. City with most negative margin per night order
**Answer:** Hyderabad -52.14; Gurugram -50.65; Mumbai -9.41; Bengaluru -1.77
```sql
WITH n AS (SELECT city, sum(net_revenue-rider_cost-7) m, count(*) k FROM orders WHERE since_launch AND night GROUP BY 1),
 c AS (SELECT city, sum(cost) c FROM night_cost GROUP BY 1)
SELECT city, round((m-c)/k,2) margin_per_night_order FROM n JOIN c USING(city) ORDER BY 2;
```

## Q8. Night repeat rate %
**Answer:** 85.72
```sql
SELECT round(100*avg((k>=2)::INT),2) FROM (SELECT customer_id,count(*) k FROM orders WHERE since_launch AND night GROUP BY 1);
```

## Q9. Refund rate % night / day
**Answer:** night 2.719; day 1.81
```sql
SELECT CASE WHEN night THEN 'night' ELSE 'day' END p, round(100*sum(refund)/sum(gmv),3) FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q10. Duplicate rows removed
**Answer:** 3702
```sql
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup);
```

## Q11. Raw rows stamped UTC
**Answer:** 102224
```sql
SELECT count(*) FROM raw WHERE created_at LIKE '%Z';
```

## Q12. Night orders per assigned user: control / free / lift %
**Answer:** 0.6501 0.7467 14.85
```sql
WITH u AS (SELECT experiment_group g, count(*) users FROM exp GROUP BY 1),
 n AS (SELECT grp g, count(*) k FROM orders WHERE since_launch AND night GROUP BY 1),
 x AS (SELECT g, k::DOUBLE/users r FROM u JOIN n USING(g))
SELECT round(max(r) FILTER (g='control'),4), round(max(r) FILTER (g='free_delivery'),4),
 round(100*(max(r) FILTER (g='free_delivery')/max(r) FILTER (g='control')-1),2) FROM x;
```

