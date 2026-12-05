# Experiment 002.9.1 — Covering index baseline

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT customer_id, created_at, amount FROM lab_orders WHERE customer_id = 50000 ORDER BY created_at DESC LIMIT 5;
```
Actual learner output:
```text
 Limit  (cost=0.42..22.41 rows=5 width=20) (actual time=0.082..0.133 rows=5 loops=1)
   Buffers: shared hit=8
   ->  Index Scan using idx_orders_customer_created on lab_orders  (cost=0.42..44.40 rows=10 width=20) (actual time=0.081..0.131 rows=5 loops=1)
         Index Cond: (customer_id = 50000)
         Buffers: shared hit=8
 Planning Time: 0.104 ms
 Execution Time: 0.145 ms
```
Existing composite index lacks amount, so heap access is needed. All eight execution buffer accesses were shared hits; parent and child counts overlap. Single-run timing is not a controlled benchmark.

Next: CREATE INDEX idx_orders_customer_covering ON lab_orders(customer_id, created_at DESC) INCLUDE (amount); repeat identical query and inspect Index Only Scan and Heap Fetches. Index-only scans can still access heap for MVCC visibility when visibility map bits are unset. Do not vacuum before the initial observation. Existing indexes retained initially; planner choice not guaranteed.
