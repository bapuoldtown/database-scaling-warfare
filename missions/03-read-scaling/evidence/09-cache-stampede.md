# Cache stampede reproduction

## Problem
Concurrent requests for one expired cache key independently regenerate the same result, amplifying database work.

## Method
20 Python threads with independent PostgreSQL connections, synchronized by a barrier. Delete stampede:orders:50000 to simulate expiry. Each miss waits an artificial 500 ms before executing the same order-history query and populating Redis with TTL 60 seconds.

## Actual output
```text
Total requests: 20
Cache hits: 0
Database queries: 20
```

19 redundant queries relative to one regeneration. Counts are application-side; no independent server-side query counter. The artificial delay is not measured SQL latency. No database saturation or outage demonstrated.

## Next
Per-key Redis lock, double-check cache after acquisition, bounded jittered waiting, unique owner token and atomic compare-and-delete release. Target one query; not yet validated. Lease expiry or failover can permit overlapping owners, so this is load protection rather than a strict correctness guarantee.
