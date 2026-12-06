# Query plan baseline

Problem: establish individual query efficiency before concurrent load.

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT customer_id, created_at, amount FROM lab_orders
WHERE customer_id = 50000 ORDER BY created_at DESC LIMIT 10;
```

Actual user output: Limit actual time 1.097..1.100 ms, rows 10, loops 1; Index Only Scan using idx_orders_customer_covering, actual time 1.096..1.097 ms, rows 10, loops 1; Index Cond customer_id = 50000; Heap Fetches 0; shared hit=1 read=3 (same counters at parent and child, not additive); planning shared hit=10; planning time 0.163 ms; execution time 1.145 ms.

The covering index provides requested columns and ordering. Zero heap fetches in this execution means visibility checks did not require heap tuple visits. Shared read means pages loaded into PostgreSQL shared buffers, possibly from OS cache, not necessarily physical disk. A single execution does not establish API latency, throughput or saturation. Next: repeat identical query to observe buffer reuse.