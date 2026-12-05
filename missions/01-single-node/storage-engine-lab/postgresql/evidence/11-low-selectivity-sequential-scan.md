# Experiment 002.5 — Broad query with an available index

## Actual learner output
```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM lab_orders WHERE customer_id <= 90000;
```
```text
 Seq Scan on lab_orders  (cost=0.00..19853.00 rows=900353 width=28) (actual time=0.010..84.669 rows=900000 loops=1)
   Filter: (customer_id <= 90000)
   Rows Removed by Filter: 100000
   Buffers: shared hit=7353
 Planning:
   Buffers: shared hit=3
 Planning Time: 0.086 ms
 Execution Time: 113.611 ms
```

## Interpretation
The existing customer_id B-tree index was not chosen for a query matching 90% of rows. The optimizer estimated 900353 rows versus 900000 actual. All 7353 execution buffer accesses were shared hits. An index offers an alternative access path, not a guarantee of use. There is no universal selectivity threshold. This validates the optimizer's choice, not that a forced index plan would necessarily be slower; that comparison was not performed. The broad query returns far more rows than the earlier point lookup, so their execution times are not an apples-to-apples index benchmark.

## Next experiment
Compare identical insert workloads on two separate tables, one with only a primary key and the other with an additional customer_id index. Use EXPLAIN (ANALYZE, BUFFERS, WAL), compare WAL bytes, execution time and index sizes, and distinguish single-run evidence from sustained throughput benchmarks.
