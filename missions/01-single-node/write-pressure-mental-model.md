# Heavy write traffic — mental model

## Objective
Understand why a single PostgreSQL node struggles under concurrent writes before introducing distributed architecture.

| Bottleneck | Mitigation | Tradeoff |
|---|---|---|
| Too many connections | Pooling, bounded concurrency, backpressure | Requests may wait or be rejected |
| CPU saturation | Optimize queries, scale CPU | Cost and finite node capacity |
| Dirty-page pressure | Tune checkpoints, improve storage throughput | Recovery time and storage cost |
| WAL generation pressure | Batch transactions, improve storage; tune WAL buffers only if evidence supports it | Batch latency and larger transactions |
| WAL flush latency | Faster durable storage, group commit, batching | Cost or batching delay |
| Hot row contention | Short transactions, redesign hot keys where invariants permit | More complex correctness |
| Index maintenance | Remove unnecessary indexes | Some reads may slow down |
| Dead tuples | Tune autovacuum, avoid long transactions | Maintenance consumes resources |

## Scaling order
Measure bottleneck -> optimize single node -> bound concurrency -> batch or queue eligible work -> shard independent writes when sustained capacity is exhausted.

Read replicas do not distribute primary write execution. Queues absorb bursts but do not increase sustained database capacity. Partitioning on one node is not horizontal write scaling.

## Evidence status
Conceptual notes only. Heavy write benchmarks are pending. Use pgbench to compare independent-row updates with hot-row contention, measure TPS and latency, and inspect PostgreSQL wait events and WAL statistics. Preserve durability settings.
