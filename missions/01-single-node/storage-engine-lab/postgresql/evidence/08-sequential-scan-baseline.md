# Experiment 002.2 — Baseline without customer index

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM lab_orders WHERE customer_id = 50000;
```

## Actual learner output
```text
 Gather  (cost=1000.00..13562.33 rows=10 width=28) (actual time=3.080..29.337 rows=10 loops=1)
   Workers Planned: 2
   Workers Launched: 2
   Buffers: shared hit=7353
   ->  Parallel Seq Scan on lab_orders  (cost=0.00..12561.33 rows=4 width=28) (actual time=9.186..24.397 rows=3 loops=3)
         Filter: (customer_id = 50000)
         Rows Removed by Filter: 333330
         Buffers: shared hit=7353
 Planning:
   Buffers: shared hit=9 dirtied=1
 Planning Time: 0.124 ms
 Execution Time: 29.363 ms
```

## Interpretation
- Ten rows returned from one million orders (0.001% selectivity).
- Parallel sequential scan with two workers plus leader; per-loop row counts are rounded averages.
- 7353 shared buffer hits, no execution shared reads reported. Parent and child buffer counts overlap and must not be added.
- At 8192 bytes per page, hits represent about 57.45 MiB of page accesses, not measured physical disk traffic or exact CPU memory traffic.
- Warm-cache baseline: inefficient access paths can consume CPU even without shared buffer misses.
- One execution is not a latency distribution or controlled benchmark.

## Next experiment
```sql
CREATE INDEX idx_lab_orders_customer_id ON lab_orders(customer_id);
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM lab_orders WHERE customer_id = 50000;
```
Compare scan type, execution time and buffer accesses. Repeat measurements before generalizing.
