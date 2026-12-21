# Strategy 12 — Expanded production overload patterns

## Problem
A multi-tenant application must protect finite downstream resources and fairness while handling bursts. Connection pooling alone cannot bound waiting requests.

## Bounded concurrency
![Patterns](../assets/bounded-concurrency-patterns.svg)
Semaphore (asyncio.Semaphore), fixed workers with asyncio.Queue(maxsize=N), bulkheads with separate budgets, adaptive limits based on latency/errors. Semaphore alone does not bound waiters; bulkheads do not eliminate shared downstream contention; adaptive control can oscillate.

## Admission control
![Patterns](../assets/admission-control-patterns.svg)
Token bucket permits bursts; queue-based leaky bucket smooths output; fixed windows are simple but allow boundary bursts; sliding windows reduce boundary effects. Capacity-based acceptance checks execution/queue slots. Tenant quotas and priority protect fairness and critical work; prevent starvation.

## Backpressure
![Patterns](../assets/backpressure-patterns.svg)
HTTP 429/503 with Retry-After when appropriate; bounded retries, exponential backoff and jitter. Blocking bounded queue slows producer if upstream waiting is controlled. Kafka pull consumption with pause/resume and required polling protects DB but lag can grow. TCP/HTTP2/gRPC flow control protects transport, not application admission.

## Combined architecture
![Architecture](../assets/overload-protection-architecture.svg)
Gateway rate limits → application admission and bounded queue → worker concurrency and bulkheads → DB pool and global budget. Downstream feedback upstream; circuit breakers, deadlines and retry budgets complement these patterns. Monitor queue age, rejections, saturation, fairness and latency.

## Interview checkpoint
User chose B correctly: per-tenant rate limits, bounded GPU concurrency, workload isolation, bounded queues and upstream backpressure for a noisy-neighbor AI platform. Conceptual illustrations only; no new load tests. Complete at interview depth.
