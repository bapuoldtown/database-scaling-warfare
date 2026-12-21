# Strategy 12 — Admission control and backpressure

## Problem
A database pool of 10 connections does not protect an application accepting one million waiting requests. Unbounded waiting can exhaust application memory and amplify retries/timeouts.

![Admission control](../assets/admission-control.svg)

## Solution
Bound active concurrency and queue capacity; reject excess work before expensive allocation. Example: 100 simultaneous arrivals, 10 active, 20 queued, 70 rejected before completions. Admission control decides acceptance; load shedding rejects work; backpressure signals upstream to slow down. HTTP 429 for rate limits or 503 for overload, Retry-After when appropriate, bounded exponential backoff and jitter. Rate limiting controls arrival rate, not concurrency. Pooling reuses/limits connections; it does not automatically bound all upstream waiting. Enforce global DB concurrency budget across replicas; avoid HPA amplifying DB saturation.

## Tradeoffs
Rejections and delay versus stability; tune budgets using measured capacity, latency SLOs, fairness and deadlines. Monitor queue depth/age, rejection rate, DB saturation and retries. Example is conceptual, no new load test.

## Checkpoint
User correctly chose B: one million requests waiting on ten connections can exhaust application memory. Complete at interview depth.
