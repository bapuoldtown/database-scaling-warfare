# Replication lag and stale reads

## Problem
An application updates a product price and immediately reads from an asynchronous replica. The replica may not yet have applied the transaction.

## Reproduction and actual evidence
1. On pg-lab-standby execute SELECT pg_wal_replay_pause(); then SELECT pg_get_wal_replay_pause_state(); returned paused.
2. On pg-lab-primary execute UPDATE read_scaling_products SET price=800 WHERE product_id=1; returned UPDATE 1.
3. SELECT * FROM read_scaling_products on primary returned product_id=1, price=800.
4. Same SELECT on standby returned product_id=1, price=1000.

## Recovery
Execute SELECT pg_wal_replay_resume(); on standby and verify price becomes 800. Recovery output pending.

## Staff-level solutions
Primary routing for critical reads; LSN-aware routing with bounded waiting and timeline-aware failover handling; synchronous remote_apply for required acknowledging standbys, at cost of write latency and potential blocking. Fixed sleep is not a guarantee.

## Limitations
Artificial replay pause, not measured natural replication lag. No measured duration, throughput or recovery verification yet. Consistency routing solutions discussed conceptually, not implemented in this experiment.
