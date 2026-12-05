# Experiment 002.7.1 — Physical data correlation

```sql
SELECT attname, correlation FROM pg_stats WHERE tablename = 'lab_orders' AND attname IN ('order_id', 'customer_id', 'created_at');
```
Actual learner output:
```text
   attname   | correlation
-------------+-------------
 order_id    |           1
 customer_id |   0.0998107
 created_at  |          -1
(3 rows)
```
Strong positive or negative correlation between physical row order and column value order makes conventional min/max BRIN a promising candidate. Weak correlation may reduce range elimination; correlation alone does not prove performance. See [visual guide](../index-selection-visual-guide.md).

Next: create a B-tree on created_at and measure its size and a fixed timestamp range query. Then replace only that experimental timestamp index with BRIN and repeat the identical query. No BRIN performance results yet.
