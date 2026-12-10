# Single-node write scaling — Staff Engineer field guide

## Mental model
Incoming requests → admission/pool → SQL execution/locks/indexes → WAL generation and sync → background page writeback → storage. Diagnose the bottleneck before choosing a solution.

| Strategy | Benefit | Tradeoff |
|---|---|---|
| WAL (built in) | Sequential recovery log; removes synchronous data-page persistence from commit path | Extra log writes, storage and recovery; required WAL must be durable before corresponding page writeback |
| Group commit | Independent transactions share WAL sync | Depends on overlap; deliberate commit delay adds latency |
| Transaction batching | Fewer commits and transaction overhead | Collection delay, larger rollback scope, longer transactions |
| Multi-row INSERT / COPY | Less SQL/protocol overhead | Larger retry scope; COPY has different per-row handling |
| Connection pooling / bounded concurrency | Reuse connections, protect CPU and memory | Queue latency, pool exhaustion; does not remove hot-row contention |
| Index optimization | Less index maintenance and WAL | Read performance and constraints must be preserved |
| HOT updates / fillfactor | Can avoid new index entries for eligible updates | Extra free space, larger heap; eligibility depends on indexed columns and page space |
| Short transactions / atomic updates | Reduce lock holding and lost-update risk | Hot row remains serialized; retries and invariants required |
| Partitioning within node | Pruning, retention and maintenance; sometimes less index contention | Routing/DDL overhead; same node CPU and storage ceiling |
| Durable queue + batch consumers | Absorb bursts, smooth DB load | Eventual visibility, duplicates, lag, finite backlog; sustained overload requires admission control or capacity |
| Checkpoint / WAL tuning | Smooth writeback and reduce avoidable checkpoint pressure | More WAL space and potentially longer recovery; measure first |
| Vertical scaling | More CPU, RAM, IOPS or bandwidth | Cost, finite ceiling, same failure domain |
| Async commit (optional) | Removes local WAL sync wait from acknowledgment path | Recent acknowledged transactions can be lost on crash; unsuitable for strict durable acknowledgment. Do not disable fsync as a normal optimization |

## Decision order
Measure throughput, p99, CPU, WAL bytes/sec, WAL sync latency, lock waits, pool waits, storage latency and checkpoint activity. Reduce unnecessary work; batch and bound concurrency; handle hot rows; buffer bursts where semantics allow; tune measured bottlenecks; scale hardware; shard only when justified.

## Illustrative workload
100,000 drivers reporting every 5 seconds = 20,000 events/sec. Full batches of 100 imply 200 transactions/sec; batches of 1,000 imply 20. Record count unchanged. These are arithmetic examples, not benchmark results.

## Evidence status
Earlier labs observed WAL recovery, index maintenance overhead and row lock waits. This guide is a conceptual synthesis; the new individual vs batch vs COPY benchmark is pending. Keep fsync and synchronous_commit on for that comparison.
