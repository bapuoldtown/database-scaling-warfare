# Experiment 002.4 — Warm cache validation

## Actual learner output
```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM lab_orders WHERE customer_id = 50000;
```
```text
 Bitmap Heap Scan on lab_orders  (cost=4.50..43.52 rows=10 width=28) (actual time=0.041..0.080 rows=10 loops=1)
   Recheck Cond: (customer_id = 50000)
   Heap Blocks: exact=10
   Buffers: shared hit=13
   ->  Bitmap Index Scan on idx_lab_orders_customer_id  (cost=0.00..4.50 rows=10 width=0) (actual time=0.016..0.017 rows=10 loops=1)
         Index Cond: (customer_id = 50000)
         Buffers: shared hit=3
 Planning Time: 0.052 ms
 Execution Time: 0.093 ms
```

| Metric | First indexed execution | Repeat |
|---|---:|---:|
| Shared hits | 10 | 13 |
| Shared reads | 3 | 0 |
| Execution buffer hit ratio | 76.92% | 100% |
| Execution time (ms) | 0.087 | 0.093 |

## Mental model
PostgreSQL caches heap and index pages. The repeated query reused all 13 execution page accesses from shared buffers. Parent and child buffer counts overlap. Shared reads do not prove physical disk reads. The first query was not a fully cold-cache test. Slightly higher repeat latency is consistent with measurement variability; these two executions cannot establish a causal latency difference. No eviction or sustained workload benchmark has been performed.

## Next experiment
```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM lab_orders WHERE customer_id <= 90000;
```
Investigate whether PostgreSQL prefers a sequential scan when approximately 90% of rows qualify, despite the existing B-tree index.
