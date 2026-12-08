# Redis cache-aside validation

## Problem
Avoid repeated PostgreSQL order-history queries when cached results are acceptable.

## Implementation
Application GET orders:50000 from Redis; on miss SELECT from PostgreSQL, serialize results, SETEX with 300-second TTL, return result. On hit deserialize and return without querying PostgreSQL. Delete the test key before the first request.

## Actual evidence
Redis PING returned PONG.
```text
CACHE MISS - Querying PostgreSQL
Rows: 10
Latency: 10.434 ms

CACHE HIT
Rows: 10
Latency: 2.431 ms
```

Observed latency ratio 4.29x, reduction 76.7%. Two requests, not a controlled benchmark. Database bypass follows the implemented hit branch; no independent database query counter collected. No write invalidation, stampede protection, outage fallback or concurrent benchmark validated yet.

## Staff takeaway
Caching eliminates repeated database work; replicas distribute remaining database reads. Cache effectiveness depends on access locality and acceptable freshness. Next: compare identical workloads with and without caching.
