# Redis workload benchmark

## Problem
Determine when caching repeated order-history reads helps and when it adds overhead.

## Method
Five concurrent clients, 10 seconds per run, 100 PostgreSQL warmup queries per client, fresh Redis namespace per run, TTL 300 seconds. Uniform customer IDs 1–100000; hot workload selects IDs 1–100 for 90% of requests, otherwise uniform. Both paths serialize and deserialize JSON on DB reads. Closed-loop workload.

## Actual results
| Workload | Redis | Requests | req/s | p99 ms | Hits | Hit ratio | DB queries | DB queries/s |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Uniform | Off | 18799 | 1879.13 | 8.770 | 0 | 0% | 18799 | 1879.13 |
| Uniform | On | 5050 | 504.60 | 35.560 | 117 | 2.32% | 4933 | 492.91 |
| Hot | Off | 11468 | 1143.75 | 21.504 | 0 | 0% | 11468 | 1143.75 |
| Hot | On | 11185 | 1117.79 | 19.653 | 9992 | 89.33% | 1193 | 119.22 |

## Interpretation
Uniform throughput fell 73.1%; p99 increased 4.05x. Most requests incurred GET, DB query and SETEX. Lower DB QPS mostly reflects lower application throughput, not effective caching. Hot throughput fell 2.3%, p99 improved 8.6%, DB query rate fell 89.6% (9.59x fewer queries/sec). Cache eliminates repeated database work rather than guaranteeing faster application throughput.

## Limitations
Single short run per configuration, cold Redis, sequential order, shared local resources, no independent server-side query counter, no explicit error-rate or response correctness check. Closed-loop offered load changes with latency. No CPU/network profiling, so precise overhead cause not established. Uniform workload may achieve more reuse over longer periods. No production capacity or write throughput claim.

## Next
Caching strategies, stampede, invalidation race and outage protection; then read replicas.
