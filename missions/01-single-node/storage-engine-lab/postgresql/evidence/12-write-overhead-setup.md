# Experiment 002.6 — Secondary index write overhead

## Actual learner setup
```sql
CREATE TABLE write_lab_a (
    order_id BIGINT PRIMARY KEY,
    customer_id BIGINT NOT NULL,
    amount INTEGER NOT NULL
);
CREATE TABLE write_lab_b (LIKE write_lab_a INCLUDING ALL);
CREATE INDEX idx_write_lab_b_customer ON write_lab_b(customer_id);
```
Actual output: CREATE TABLE, CREATE TABLE, CREATE INDEX.

Table A has a primary-key index; table B copies that definition and adds a customer index. Both are newly created.

## Pending measurements
```sql
EXPLAIN (ANALYZE, BUFFERS, WAL)
INSERT INTO write_lab_a SELECT i, (i % 10000) + 1, 500 FROM generate_series(1, 100000) AS i;
EXPLAIN (ANALYZE, BUFFERS, WAL)
INSERT INTO write_lab_b SELECT i, (i % 10000) + 1, 500 FROM generate_series(1, 100000) AS i;
```
Run once per empty table; EXPLAIN ANALYZE performs the insert. Compare WAL bytes, records, full-page images, buffer activity and execution time. Statement execution time does not measure full transaction commit latency. Checkpoint timing, cache state and execution order can affect results; single runs are not a controlled throughput benchmark. No results yet.
