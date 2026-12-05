# Experiment 002.7.2 — Timestamp B-tree baseline

![B-tree versus BRIN](../assets/btree-vs-brin.svg)

## Actual learner commands and output
```sql
CREATE INDEX idx_orders_created_btree ON lab_orders USING btree(created_at);
SELECT pg_size_pretty(pg_relation_size('idx_orders_created_btree')) AS index_size;
```
```text
CREATE INDEX
 index_size
------------
 21 MB
(1 row)
```
```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM lab_orders
WHERE created_at >= TIMESTAMP '2026-12-01 00:00:00'
AND created_at < TIMESTAMP '2026-12-01 01:00:00';
```
```text
 Index Scan using idx_orders_created_btree on lab_orders  (cost=0.42..141.77 rows=3567 width=28) (actual time=0.033..0.512 rows=3600 loops=1)
   Index Cond: ((created_at >= '2026-12-01 00:00:00'::timestamp without time zone) AND (created_at < '2026-12-01 01:00:00'::timestamp without time zone))
   Buffers: shared hit=28 read=13
 Planning:
   Buffers: shared hit=8 read=1
 Planning Time: 0.333 ms
 Execution Time: 0.630 ms
```

## Interpretation
21 MB rounded main-fork index size; 3600 matching rows; 41 execution buffer accesses (28 hits, 13 reads); 0.630 ms execution time. Shared reads do not prove physical disk reads. One run is not a controlled benchmark. BRIN results pending.

## Next step
```sql
DROP INDEX idx_orders_created_btree;
CREATE INDEX idx_orders_created_brin ON lab_orders USING brin(created_at);
SELECT pg_size_pretty(pg_relation_size('idx_orders_created_brin')) AS index_size;
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM lab_orders
WHERE created_at >= TIMESTAMP '2026-12-01 00:00:00'
AND created_at < TIMESTAMP '2026-12-01 01:00:00';
```
Only remove the experimental timestamp index in the lab, not the primary key or customer index. Repeat identical range query and compare. Cache states may differ. Write maintenance differences require a separate experiment.
