# Warm-buffer query validation

## Problem
Can repeated order-history queries reuse PostgreSQL shared buffers before introducing external caching?

## Reproduce
Run twice:
```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT customer_id, created_at, amount FROM lab_orders
WHERE customer_id = 50000 ORDER BY created_at DESC LIMIT 10;
```

## Actual evidence (2026-12-08)
| Metric | First | Second |
|---|---:|---:|
| Execution ms | 12.911 | 0.133 |
| Planning ms | 46.701 | 0.147 |
| Execution shared hits | 3 | 4 |
| Execution shared reads | 4 | 0 |
| Heap fetches | 0 | 0 |
| Rows | 10 | 10 |

Both plans: Limit over Index Only Scan using idx_orders_customer_covering, Index Cond customer_id = 50000. First planning buffers: hit=134 read=20. Parent and child buffer counts are inclusive, not additive.

## Mental model
First execution: shared-buffer hits plus misses; misses can be served by OS cache or storage. Second execution: all observed execution buffer accesses hit shared buffers. Counters count accesses, not necessarily distinct pages; first and second totals differ and the exact cause was not investigated. Zero heap fetches confirms no heap tuple visibility fetches in these executions.

## Tradeoffs and limitations
Observed execution-time ratio 97.1x from two samples, not a controlled benchmark or guaranteed improvement. Planning overhead is separate. No physical disk I/O measurement, no concurrent load, no proof of a fully cold cache. Warm buffers do not eliminate CPU, connection or concurrency bottlenecks.

## Interview checkpoint
Why can a database with a high buffer hit ratio still saturate? CPU, concurrency, connection overhead and other resource limits remain. Next: measure concurrent throughput and latency.
