# Single-client read benchmark

## Problem
Establish a baseline before increasing concurrent database clients.

## Workload
Python psycopg, persistent autocommit connection to localhost:5544, random uniform customer IDs 1–100000, 100 warm-up queries, 10-second closed-loop measurement. Query: SELECT customer_id, created_at, amount FROM lab_orders WHERE customer_id = %s ORDER BY created_at DESC LIMIT 10. Client latency includes execute and fetchall.

## Actual output
```text
Duration   : 10.00 seconds
Queries    : 1877
Throughput : 187.67 queries/sec
p50        : 2.754 ms
p95        : 17.980 ms
p99        : 31.574 ms
Max        : 48.602 ms
```

## Interpretation
p99 is about 11.5x median. This is a single-client baseline, not database capacity. Prior fixed-key EXPLAIN execution time is not directly comparable. No CPU, I/O or wait-state measurements yet; cause of tail latency unknown. No error counter or row-count validation in benchmark; successful completion observed. Single short run, closed-loop workload, not production API latency. Next: concurrent clients and resource observation.
