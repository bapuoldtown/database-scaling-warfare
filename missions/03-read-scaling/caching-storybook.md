# Caching from first principles: one product, evolving architecture

All numerical examples below are illustrative unless explicitly marked as lab evidence.

## 1. Why caching?
Product 101 costs Rs 25,000. 10,000 reads/sec for the same value cause repeated SQL work. Cache-aside: GET Redis, on miss SELECT DB, SET with TTL, return. On hit return directly.

![Cache aside](assets/01-cache-aside.svg)

## 2. From stampede to hot key
![Four stages](assets/02-stampede-to-hot-key.svg)

A shared regeneration lock protects DB, not Redis. Waiting callers can create a second burst. Singleflight shares one in-flight result per process; L1 caches subsequent reads. For sustained hot traffic, explicitly place copies on different Redis nodes and route among them. Normal cluster sharding does not split one key. Copies introduce invalidation and freshness costs. Stale-while-revalidate serves bounded stale data during refresh where acceptable. Use bounded waits, jitter, token-safe lock release; expired leases may overlap.

## 3. Read-through and write patterns
![Write patterns](assets/03-write-patterns.svg)

Read-through differs from cache-aside by ownership of loading. Write-through waits for required writes; failure between DB and cache needs repair. Write-behind acknowledges acceptance before DB completion; require suitable durability, ordering, idempotency and reconciliation. Write-around commits DB and invalidates, avoiding unnecessary population.

## 4. Failure scenarios
![Failures](assets/04-failure-scenarios.svg)

Invalidation race: reader misses and reads version 1; writer commits version 2 and deletes cache; delayed reader sets version 1. Preserve version watermark and atomically reject older fills. CDC/outbox improves eventual invalidation but alone does not prevent stale fills. Negative caching uses short TTL; Bloom filter negatives only safe when filter is complete. During outage bound fallback by DB capacity and shed excess traffic.

## 5. Actual evidence
[Cache aside](evidence/07-redis-cache-aside.md), [workload benchmark](evidence/08-redis-workload-benchmark.md), [stampede](evidence/09-cache-stampede.md), [stampede protection](evidence/10-cache-stampede-protection.md). Actual 20 concurrent requests: 20 SQL queries without protection, one with lock. Combined architecture and numerical story examples are conceptual. Static SVGs prepared for later Vercel integration, not rendered or deployed here.
