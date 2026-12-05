# Experiment 002.7.3 — BRIN comparison

![B-tree versus BRIN](../assets/btree-vs-brin.svg)

```sql
DROP INDEX idx_orders_created_btree;
CREATE INDEX idx_orders_created_brin ON lab_orders USING brin(created_at);
SELECT pg_size_pretty(pg_relation_size('idx_orders_created_brin')) AS index_size;
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM lab_orders WHERE created_at >= TIMESTAMP '2026-12-01 00:00:00' AND created_at < TIMESTAMP '2026-12-01 01:00:00';
```
Actual learner output:
```text
DROP INDEX
CREATE INDEX
 index_size
------------
 24 kB
(1 row)
 Bitmap Heap Scan on lab_orders  (cost=12.92..7624.54 rows=3567 width=28) (actual time=1.989..4.597 rows=3600 loops=1)
   Recheck Cond: ((created_at >= '2026-12-01 00:00:00'::timestamp without time zone) AND (created_at < '2026-12-01 01:00:00'::timestamp without time zone))
   Rows Removed by Index Recheck: 31216
   Heap Blocks: lossy=256
   Buffers: shared hit=261
   ->  Bitmap Index Scan on idx_orders_created_brin  (cost=0.00..12.03 rows=17241 width=0) (actual time=0.026..0.026 rows=2560 loops=1)
         Index Cond: ((created_at >= '2026-12-01 00:00:00'::timestamp without time zone) AND (created_at < '2026-12-01 01:00:00'::timestamp without time zone))
         Buffers: shared hit=5
 Planning:
   Buffers: shared hit=10
 Planning Time: 0.154 ms
 Execution Time: 4.799 ms
```

| Metric | B-tree | BRIN |
|---|---:|---:|
| Reported size | 21 MB | 24 kB |
| Execution time (ms) | 0.630 | 4.799 |
| Execution buffer accesses | 41 | 261 |
| Matching rows | 3600 | 3600 |

Approximate size ratio 896:1 using rounded PostgreSQL binary units. BRIN execution took 7.62 times as long in these individual runs. BRIN visited 256 lossy heap blocks and rejected 31216 rows on recheck. Parent and child buffer counts overlap. The bitmap index scan row count is not the number of matching tuples. Cache states differed; no controlled latency benchmark or BRIN write overhead measurement has been performed. BRIN summarizes block ranges and trades precision for compactness; strong physical correlation helps. Next: composite index for customer order history ordered by created_at.
