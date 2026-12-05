# Experiment 002.8.2 — Composite index validation

```sql
CREATE INDEX idx_orders_customer_created ON lab_orders(customer_id, created_at DESC);
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM lab_orders WHERE customer_id = 50000 ORDER BY created_at DESC LIMIT 5;
```
Actual learner output, first run:
```text
 Limit  (cost=0.42..22.41 rows=5 width=28) (actual time=0.023..0.028 rows=5 loops=1)
   Buffers: shared hit=5 read=3
   ->  Index Scan using idx_orders_customer_created on lab_orders  (cost=0.42..44.40 rows=10 width=28) (actual time=0.022..0.026 rows=5 loops=1)
         Index Cond: (customer_id = 50000)
         Buffers: shared hit=5 read=3
 Planning:
   Buffers: shared hit=19 read=1
 Planning Time: 0.201 ms
 Execution Time: 0.041 ms
```
Repeat run:
```text
 Limit  (cost=0.42..22.41 rows=5 width=28) (actual time=0.019..0.024 rows=5 loops=1)
   Buffers: shared hit=8
   ->  Index Scan using idx_orders_customer_created on lab_orders  (cost=0.42..44.40 rows=10 width=28) (actual time=0.018..0.023 rows=5 loops=1)
         Index Cond: (customer_id = 50000)
         Buffers: shared hit=8
 Planning Time: 0.076 ms
 Execution Time: 0.035 ms
```

| Metric | Baseline | First run | Repeat |
|---|---:|---:|---:|
| Execution ms | 0.374 | 0.041 | 0.035 |
| Execution buffer accesses | 13 | 8 | 8 |
| Scan output rows | 10 | 5 | 5 |
| Separate sort | yes | no | no |

```mermaid
flowchart TD
 A[Single-column index] --> B[Fetch 10 rows] --> C[Sort] --> D[Limit 5]
 E[Composite ordered index scan] --> F[Limit 5]
```

Checkpoint B correct: customer equality first, timestamp ordering within customer. Repeat execution was 10.69x faster than baseline; buffer accesses decreased 38.46%. These are individual runs, not a controlled benchmark. Buffer reads do not necessarily mean physical disk reads; parent and child buffer counts overlap. Scan output does not prove exact internal tuple visits. Composite index size and write overhead not measured here. Next: covering index and visibility map, with narrow projection.
