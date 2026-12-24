# Mission 8.4 — Cassandra Paxos: conditional booking

## Problem
Two customers want the same seat. Ordinary Cassandra upserts can both succeed, with conflicting values reconciled later. For a booking, one successful reservation is required; timestamp reconciliation alone cannot protect external confirmations.

## Solution
Use Cassandra's Paxos-backed lightweight transaction (LWT) on a single partition: INSERT IF NOT EXISTS. This is comparable in business purpose to a conditional transaction on PostgreSQL, but distributed coordination is different. All writers to this booking invariant must follow the conditional path; ordinary upserts could bypass it.

Reuse the [three-node Cassandra RF=3 lab](../../distributed-consistency/cassandra-quorum/README.md). Run PowerShell in that folder.

```powershell
docker compose exec -T cass-a cqlsh -e "CREATE TABLE IF NOT EXISTS warfare.seat_booking (seat_id int PRIMARY KEY, customer text);"
$seat = Get-Random -Minimum 100000 -Maximum 2000000000
docker compose exec -T cass-a cqlsh -e "CONSISTENCY QUORUM; SERIAL CONSISTENCY SERIAL; INSERT INTO warfare.seat_booking (seat_id, customer) VALUES ($seat, 'Customer A') IF NOT EXISTS;"
docker compose exec -T cass-b cqlsh -e "CONSISTENCY QUORUM; SERIAL CONSISTENCY SERIAL; INSERT INTO warfare.seat_booking (seat_id, customer) VALUES ($seat, 'Customer B') IF NOT EXISTS;"
```

SERIAL governs the Paxos serial phase; QUORUM governs the normal learn/write phase. In our single DC with three intended replicas a majority is two.

## Actual learner output, 24 December 2026

Initial seat 101 already existed. Both conditional requests returned False, showing existing Customer A; a QUORUM SELECT through C returned Customer A.

Fresh random seat 1119431294:

```text
Coordinator cass-a
Consistency level set to QUORUM.
Serial consistency level set to SERIAL.

 [applied]
-----------
      True

Coordinator cass-b
Consistency level set to QUORUM.
Serial consistency level set to SERIAL.

 [applied] | seat_id    | customer
-----------+------------+------------
     False | 1119431294 | Customer A
```

The second result returned the stored customer, so the first claim was accepted and the later competing claim was rejected. The random ID was recovered from the actual second response. Requests were sequential, not concurrent; no Paxos packet trace, latency measurement or fresh-seat SELECT was supplied. The earlier seat 101 SELECT is separate evidence.

## Visual flow

```text
Customer A -> coordinator cass-a -> IF NOT EXISTS -> True
                                      |
                              seat belongs to A
                                      |
Customer B -> coordinator cass-b -> IF NOT EXISTS -> False (Customer A)
```

## Staff backend takeaway
- Use a conditional write when a business invariant requires one successful claim (booking, unique claim, idempotency reservation).
- LWT introduces coordination latency and potential contention. Keep the operation scoped to a partition, rather than expecting arbitrary multi-partition transactions.
- A timeout is ambiguous; check authoritative state/idempotency key before retrying or dispatching external side effects.
- Do not treat this sequential evidence as a concurrency load test.
- Basic Paxos uses numbered attempts (ballots), majority promises/acceptance and preservation of previously chosen values. Detailed implementation is optional for typical Staff backend interviews.
- Raft and Paxos both solve consensus; etcd provides a consensus-backed replicated log, while Cassandra LWT applies consensus to conditional operations.

Reference: [Cassandra guarantees](https://cassandra.apache.org/doc/stable/cassandra/architecture/guarantees.html), [cqlsh serial consistency](https://cassandra.apache.org/doc/stable/cassandra/managing/tools/cqlsh.html).
