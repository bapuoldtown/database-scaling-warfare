# Experiment 002.8.1 — Composite index baseline

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM lab_orders WHERE customer_id = 50000 ORDER BY created_at DESC LIMIT 5;
```
Actual learner output:
```text
 Limit  (cost=43.69..43.70 rows=5 width=28) (actual time=0.356..0.358 rows=5 loops=1)
   Buffers: shared hit=13
   ->  Sort  (cost=43.69..43.71 rows=10 width=28) (actual time=0.355..0.356 rows=5 loops=1)
         Sort Key: created_at DESC
         Sort Method: quicksort  Memory: 25kB
         Buffers: shared hit=13
         ->  Bitmap Heap Scan on lab_orders  (cost=4.50..43.52 rows=10 width=28) (actual time=0.241..0.283 rows=10 loops=1)
               Recheck Cond: (customer_id = 50000)
               Heap Blocks: exact=10
               Buffers: shared hit=13
               ->  Bitmap Index Scan on idx_lab_orders_customer_id  (cost=0.00..4.50 rows=10 width=0) (actual time=0.217..0.218 rows=10 loops=1)
                     Index Cond: (customer_id = 50000)
                     Buffers: shared hit=3
 Planning:
   Buffers: shared hit=16 read=1
 Planning Time: 0.328 ms
 Execution Time: 0.374 ms
```

## Mental model
```mermaid
flowchart TD
 A[Customer index lookup] --> B[Fetch 10 heap tuples]
 B --> C[Sort by timestamp]
 C --> D[Return 5 rows]
```
A composite B-tree on (customer_id, created_at DESC) may satisfy equality filtering and ordering and stop early. This baseline is already fast and sorts only ten rows; benefit under larger customer histories remains unmeasured. Parent/child buffer counts overlap. Single-run latency is not a controlled benchmark.

## Next
```sql
CREATE INDEX idx_orders_customer_created ON lab_orders(customer_id, created_at DESC);
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM lab_orders WHERE customer_id = 50000 ORDER BY created_at DESC LIMIT 5;
```
Keep existing indexes initially and observe the optimizer's choice. Compare sort elimination, rows fetched and buffer activity.
