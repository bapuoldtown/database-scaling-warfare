# Experiment 002.1 — Orders dataset

## Reproduction SQL
```sql
CREATE TABLE lab_orders (
    order_id BIGINT PRIMARY KEY,
    customer_id BIGINT NOT NULL,
    amount INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL
);
INSERT INTO lab_orders
SELECT i, (i % 100000) + 1, (random() * 10000)::int,
       NOW() - i * INTERVAL '1 second'
FROM generate_series(1, 1000000) AS i;
ANALYZE lab_orders;
SELECT COUNT(*), pg_size_pretty(pg_relation_size('lab_orders')) AS table_size FROM lab_orders;
```

## Actual learner output
```text
CREATE TABLE
INSERT 0 1000000
ANALYZE
  count  | table_size
---------+------------
 1000000 | 57 MB
(1 row)
```

## Interpretation
One million orders and a 57 MB reported heap main-fork size. By construction there are 100,000 customer IDs with ten orders each. The primary key indexes order_id, not customer_id. Amounts are randomized and timestamps depend on execution time. No query performance or index benefit has yet been measured.

## Next step
```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM lab_orders WHERE customer_id = 50000;
```
Record the baseline before creating a customer_id index. Shared buffer reads do not necessarily imply physical disk reads because the OS cache may satisfy them.
