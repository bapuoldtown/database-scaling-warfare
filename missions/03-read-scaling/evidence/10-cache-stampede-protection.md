# Cache stampede protection

## Problem
20 concurrent requests previously caused 20 duplicate database queries for a missing cache entry.

## Solution
Per-key SET NX PX lease (5000 ms), UUID owner token, double-check cache after acquisition, query PostgreSQL only on winning branch, SETEX 60 seconds, atomic Lua compare-and-delete release, jittered polling and 8-second retry-loop deadline. Database connections opened only by regeneration workers.

## Actual output
```text
Total requests: 20
Cache hits: 19
Database queries: 1
Timeouts: 0
```
95% fewer database queries than the reproduced unprotected burst. Application-side counts, artificial 500 ms regeneration delay, single run. No independent database counter or response-content validation. Connection placement also changed, so not a controlled latency comparison.

## Tradeoffs
Lease expiry permits overlapping owners; safe release prevents deleting a successor's lock but does not prevent stale writes. Redis failover may violate exclusivity. Retry-loop deadline is not a hard end-to-end deadline because blocking operations can exceed it. Polling adds Redis traffic. Use this for best-effort load protection, not authoritative financial correctness. Fencing requires enforcement by the protected resource. Next: ownership expiry race and cache invalidation.
