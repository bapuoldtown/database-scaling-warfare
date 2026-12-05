# Experiment 002.3 — Indexed query comparison

## Actual learner output
```text
CREATE INDEX idx_lab_orders_customer_id ON lab_orders(customer_id);
CREATE INDEX
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM lab_orders WHERE customer_id = 50000;
 Bitmap Heap Scan on lab_orders  (cost=4.50..43.52 rows=10 width=28) (actual time=0.051..0.069 rows=10 loops=1)
   Recheck Cond: (customer_id = 50000)
   Heap Blocks: exact=10
   Buffers: shared hit=10 read=3
   ->  Bitmap Index Scan on idx_lab_orders_customer_id  (cost=0.00..4.50 rows=10 width=0) (actual time=0.043..0.044 rows=10 loops=1)
         Index Cond: (customer_id = 50000)
         Buffers: shared read=3
 Planning:
   Buffers: shared hit=15 read=1
 Planning Time: 0.191 ms
 Execution Time: 0.087 ms
```

## Comparison
| Metric | Baseline | Indexed |
|---|---:|---:|
| Execution time (ms) | 29.363 | 0.087 |
| Execution shared hits | 7353 | 10 |
| Execution shared reads | 0 | 3 |
| Total execution buffer accesses | 7353 | 13 |
| Returned rows | 10 | 10 |

Observed speedup approximately 337.5x; buffer accesses reduced by 99.82%. Parent and child counts overlap; planning counts excluded. Shared reads do not prove physical disk reads. Single executions under different cache states are not a controlled benchmark or throughput measurement.

## Mental model
Bitmap index scan collects matching tuple locations; bitmap heap scan visits relevant heap pages. Optimize access paths before scaling infrastructure. Indexes incur storage and write maintenance costs, and broad queries may favor sequential scans.

## Next experiment
Repeat the identical EXPLAIN (ANALYZE, BUFFERS) query twice to observe warm index access. Then investigate low-selectivity queries and index write overhead.
