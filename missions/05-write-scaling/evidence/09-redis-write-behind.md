# Strategy 11 — Redis write-behind

## Problem
100,000 view increments for one video need not produce 100,000 PostgreSQL updates when only aggregate counts are required.

![Redis write-behind](../assets/redis-write-behind.svg)

## Solution
Use Redis INCR video:101:pending_views; periodically aggregate into PostgreSQL UPDATE videos SET views = views + :delta WHERE id = 101. Illustrative 100,000 increments consolidated into one update, not a measured benchmark. Use atomic handoff to a pending batch with stable ID, retain until DB commit, deduplicate batch ID atomically with DB effect, then acknowledge/remove. Simple GET then DEL races with increments. Crash/retry can duplicate or lose increments without safe handoff and durability. Redis persistence and replication guarantees depend on configuration. Kafka retains individual events for replay within retention; a simple Redis counter does not.

## Tradeoffs
Eventual consistency, loss risk, hot keys, flush recovery, operational complexity. Monitor pending age, flush errors and memory. Suitable for aggregatable metrics with appropriate loss tolerance. Not a substitute for a durable financial ledger.

## Checkpoint
User correctly chose B: do not approve simple Redis balance aggregation for financial transfers; preserve durable records, atomicity, idempotency and financial invariants. No new Redis benchmark performed. Complete at interview depth.
