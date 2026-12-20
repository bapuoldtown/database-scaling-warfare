# Strategy 10 — Kafka asynchronous write buffering

## Problem
GPS traffic bursts at 20,000 events/s while PostgreSQL sustainably processes 5,000 events/s. Protect DB without silently losing accepted events.

![Architecture](../assets/kafka-write-buffering.svg)

## Solution
Durable Kafka acceptance under configured replication/ack policy, bounded consumer concurrency, batched DB writes. Commit offsets only after DB commit; preserve contiguous completed offsets per partition. Partition by driver ID when per-driver ordering matters and preserve processing order. Atomically deduplicate event ID with business effect in PostgreSQL. API acceptance is not DB completion.

## Illustrative calculation (not measured)
10s burst produces 150,000 queued events; 30s drain if arrivals stop. Sustained excess demand grows backlog until capacity or retention limits; increase sustainable processing or reduce demand. Monitor lag age, storage, retention, DB saturation and failures. Tradeoffs: eventual consistency, replay, operational complexity. No new Kafka benchmark executed.

## Interview checkpoint
Consumer crashes after DB commit but before offset commit. User correctly chose B: replay may occur, so idempotency is necessary. Kafka does not roll back PostgreSQL. Complete at interview depth.
