# Concurrency architecture: ticket booking

## Problem
1000 concurrent customers compete for the last ticket through stateless API replicas. Never oversell, never allow negative inventory, and persist reservation atomically with inventory. Duplicate requests require a unique idempotency key and transactional handling.

![Three concurrency strategies](assets/locking-strategies.svg)

## Disposable lab setup
```sql
CREATE TABLE ticket_inventory(event_id bigint PRIMARY KEY, available int NOT NULL CHECK(available >= 0), version bigint NOT NULL DEFAULT 42);
INSERT INTO ticket_inventory VALUES (101,1,42);
```
Reset to available=1, version=42 between experiments after ending all transactions.

## Optimistic
Both sessions read available and version. A executes and commits:
```sql
UPDATE ticket_inventory SET available=available-1, version=version+1
WHERE event_id=101 AND version=42 AND available>0 RETURNING available,version;
```
B executes same stale version update: expected zero rows. Reread; sold out means stop, otherwise recalculate and retry within deadline and bounded jittered retry budget. UPDATE still takes locks. Explicit version is portable business metadata; PostgreSQL xmin is a transaction ID, not a durable monotonic business version. All writers must maintain version when using CAS.

## Pessimistic
A BEGIN; SELECT available FROM ticket_inventory WHERE event_id=101 FOR UPDATE; B executes same in its own transaction and waits. A validates availability, decrements and commits. B resumes, sees zero under READ COMMITTED, and commits without decrementing. Keep locks short; acquire multiple resources in consistent order. See [validated bank transfer lab](deadlock-guide.md).

## Atomic conditional update
```sql
UPDATE ticket_inventory SET available=available-1
WHERE event_id=101 AND available>0 RETURNING available;
```
Under READ COMMITTED, competing updates serialize and recheck the condition. One succeeds, others return zero rows. Use this as a starting point for simple inventory decrement. These are alternative designs; if mixing with version-based writers, maintain version in every mutation. Persist reservation and idempotency record in the same transaction in a complete system.

## Tradeoffs
Optimistic: rare conflicts, long calculations outside locks, stale-write detection; high contention can amplify retries.
Pessimistic: coordinated multi-row decisions; lock queues, connection occupancy, deadlocks and timeouts.
Atomic SQL: simple invariants, fewer round trips; still hot-row contention and limited expressiveness.
For flash sales, use bounded admission, backpressure, per-key serialization or reservations while retaining database correctness. Kafka ordering is per partition, and consumer retries still require idempotency.

## Queue mental model
1000 requests each holding one exclusive lock for 10ms imply roughly 9.99s last-request wait in an ideal serialized queue. A pool of 100 connections can be occupied by one holder and 99 waiters, starving unrelated requests. PostgreSQL internal lock waiters are not a durable external workload queue and strict FIFO is not guaranteed. Optimistic synchronized retries can similarly amplify database work; never retry sold-out outcomes.

## Interview decision map
Profile editing: optimistic. Simple account debit: conditional SQL. Multi-account transfer: ordered pessimistic locks. Cross-row invariant: serializable or explicit coordination. Flash sale: admission control and hot-key management.
Retry whole aborted transaction on deadlock, with bounded backoff and jitter. Distinguish known abort from ambiguous commit; external effects require idempotency/outbox.

## Evidence and limitations
Pessimistic ordered locking was validated in the bank transfer lab (9500/10500, both committed). Ticket booking and optimistic retry comparisons are conceptual, not executed benchmarks. Automated Python retry and xmin/explicit version experiments were skipped for interview-focused progression; no claim of hands-on validation. See [monitoring evidence](evidence/12-deadlock-monitoring.md).
