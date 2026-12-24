# Chapter 7 — Distributed Replication and Consistency

Dedicated to Baba Khatu Shyam 🙏

## Why this chapter exists
Sharding distributes ownership; replication provides redundant copies. Multiple copies can disagree temporarily, and a commitment to replicated durability can increase latency or reduce write availability. Choose guarantees per business operation.

## Revision map

| Concept | Problem solved | Tradeoff or limitation |
|---|---|---|
| Leader-follower replication | Maintain redundant copies and scale eligible reads | Single writer per shard, lag |
| Multi-leader | Accept overlapping writes in multiple locations | Conflict detection, resolution |
| Leaderless | Coordinate operations across replicas | Version resolution and quorum design |
| Async replication | Acknowledge without waiting for standby | Potential staleness and failover loss |
| Sync replication | Wait for required standby WAL processing | Higher latency or waiting during outage |
| Quorum N/R/W | Tune required replica participation | R+W>N guarantees overlap for fixed replica sets, not automatic linearizability |
| CAP | Network partition: linearizability vs availability | Cannot guarantee both for all non-failing nodes |
| PACELC | During partition consider A/C; else L/C | Even healthy networks introduce coordination latency |
| Linearizability | Operations appear atomic in an order respecting real time | Cross-node coordination may be expensive |
| Sequential consistency | One compatible global order preserving each client's program order | No requirement to preserve cross-client real-time order |
| Causal consistency | A reply cannot be visible before its causally preceding message | Concurrent independent events need not be globally ordered |
| Eventual consistency | Converge if updates stop and communication recovers | No automatic time bound |
| Read-your-writes | A session sees its own completed writes or later versions | Session-aware routing or stronger replication |
| Monotonic reads | A session does not move backward to an older observed version | Track an appropriate observed-version watermark |

## Supplement: leaderless replication and repair

- [Leaderless quorum, hinted handoff, repair, conflict resolution and session guarantees](supplement-leaderless-repair-conflicts.md) — conceptual examples and interview checkpoints; no new observed benchmark.

- [Cassandra quorum and replica repair lab](../../labs/distributed-consistency/cassandra-quorum/README.md) — three-node exercise executed; [actual evidence](../../labs/distributed-consistency/cassandra-quorum/evidence-2026-12-24.md) shows quorum availability, ALL rejection, blocking read mismatch and full repair completion.

## Actual experiments

- [Sync vs async acknowledgement and standby outage](evidence/01-sync-async-replication.md): synchronous INSERT waited while standby was unavailable and succeeded after restoration, per learner report. Async insertion output and SyncRep wait-event output were not supplied.
- [Stale read and convergence](evidence/02-stale-reads-wal-replay.md): primary Bengaluru, paused standby Delhi, resumed standby Bengaluru.
- [LSN-aware routing](evidence/03-lsn-routing-run.md): replay watermark 120 bytes behind caused primary fallback; after catch-up, replica served Bengaluru. Both paths passed verification.
- [Source code and reproduction instructions](../../labs/distributed-consistency/lsn-routing/README.md).

![LSN-aware routing](assets/lsn-routing-flow.svg)

## Production decisions
Do not send every read to a replica. Classify business freshness requirements, monitor replay and connection status, use primary routing for critical post-write reads by default, and consider LSN-aware routing when primary read load requires it. A replicated WAL record is not necessarily visible to a standby query. Monitor application latency, waiting writers and replay backlog; distinguish missing metrics from zero lag.

## Scope
Three-node PostgreSQL quorum remains deferred. Cassandra RF=3 QUORUM/ALL and repair experiments were performed; hinted delivery, two-down ONE/QUORUM and timestamp-conflict hands-on remain deferred. Consensus quorum is the next chapter. Grafana live table was configured; no time-series latency benchmark was recorded. Distributed consistency models beyond the demonstrated read-your-writes/eventual convergence were covered conceptually. Real systems also need correct failover/fencing, topology-aware routing, idempotency and observability.
