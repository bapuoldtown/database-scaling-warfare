# Strategy 9 — Hot-row contention and striped counters

Dedicated to Baba Khatushyam and accessible engineering education.

## Problem
Concurrent updates to one row serialize on conflicting row locks. Distribute independent additive counters across rows to reduce contention; read with SUM. Not sufficient to enforce bounded inventory or balance invariants.

## Reproduction
Proposed setup: hot_counter(id INT PRIMARY KEY,counter BIGINT NOT NULL) and striped_counter with identical schema, both fillfactor 70; initialize one row and 20 rows respectively to zero. DDL output not supplied. Observed scripts:
```sql
UPDATE hot_counter SET counter = counter + 1 WHERE id = 1;
```
```sql
\set bucket random(1, 20)
UPDATE striped_counter SET counter = counter + 1 WHERE id = :bucket;
```
Run each using `docker exec mbr-pg-durable pgbench -U postgres -d database_warfare -c 50 -j 1 -T 10 -n -f /tmp/hot_counter.sql` (second run /tmp/striped_counter.sql). PostgreSQL pgbench 17.11, simple mode, max tries 1.

| Metric | Single row | Striped |
|---|---:|---:|
| Successful transactions | 3520 | 32583 |
| Failed | 0 | 0 |
| TPS excluding initial connection | 356.891990 | 3332.999859 |
| Average latency ms | 140.098 | 15.002 |
| Initial connection ms | 265.828 | 271.927 |

Observed 9.34x TPS and 89.29% lower average latency. Consistent with reduced row contention, not directly measured lock waits. Short sequential closed-loop runs, one generator thread, no repeats, p99 or resource metrics. Counter totals not yet supplied; pgbench success alone does not prove rows were updated. Validate `SELECT counter FROM hot_counter; SELECT SUM(counter) FROM striped_counter;` expecting 3520 and 32583 if initialized at zero with no other writers. Bucket count 20 illustrative, not optimized. Reads require aggregation; skew, shared heap pages and WAL remain bottlenecks. For exact bounded inventory use allocated per-bucket quotas with atomic conditional decrement and safe rebalancing.

## Final correctness validation
Observed SELECT counter FROM hot_counter: 3520 (3.314 ms). Observed SELECT SUM(counter) FROM striped_counter: 32583 (3.403 ms). Both match corresponding successful transaction counts exactly. Aggregate correctness validated for this run; no crash/retry or per-request idempotency validation. Strategy complete at interview depth.

## Visual explanation

![Hot row versus striped counters](../assets/striped-counters.svg)

The 20 buckets are PostgreSQL rows, not database shards. The pgbench random variable implements request routing; in production a backend service or database function can select a bucket. Atomic UPDATE increments the selected row, and SUM reads the aggregate in one statement snapshot. Random selection reduces but does not eliminate collisions.
