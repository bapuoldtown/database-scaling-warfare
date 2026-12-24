# Cassandra consistency and repair lab — Chapter 7 supplement

## Problem statement

A geographically distributed service needs writes and reads to continue despite replica failures. Unlike our PostgreSQL primary/standby lab, Cassandra distributes coordination and stores copies of each key on multiple peer nodes. Can we choose per-operation consistency, recover missed writes, and explain conflict resolution?

## Solution and topology

Three disposable Cassandra 5.0 nodes, one DC (dc1), RF=3. Every key has three intended replicas. A CQL coordinator sends the operation to the replica set; ONE needs one response, QUORUM two, ALL three. These values are request-level settings, not cluster-wide guarantees.

```text
          CQL client
              |
          cass-a (coordinator for this request)
            / | \
       cass-a cass-b cass-c
        RF=3 replicas: W=1/2/3
```

No host ports exposed. Each node has an independent named volume. The heap setting is 768 MiB per node for this small learning workload, not a production recommendation; allow additional memory for the JVM/native storage, Docker and cqlsh. If RAM is constrained, stop unrelated workloads with explicit approval. This simulates process outages on one laptop, not independent machine/AZ failures.

## 1. Start the cluster (PowerShell)

From this directory run:

```powershell
docker compose config
docker compose up -d cass-a
docker compose exec -T cass-a cqlsh -e "SELECT cluster_name, data_center, release_version FROM system.local;"
```

Repeat the readiness query until it succeeds (initial bootstrap may take minutes). Then start B:

```powershell
docker compose up -d cass-b
docker compose exec -T cass-a nodetool status
```

Wait for two UN (Up/Normal) rows before starting C:

```powershell
docker compose up -d cass-c
docker compose exec -T cass-a nodetool status
```

Wait for three UN rows in dc1. Check `docker compose logs --tail=50 cass-a` (or the affected service) if startup fails. Record exact Cassandra version and status.

## 2. Baseline: all replicas healthy

```powershell
docker compose exec -T cass-a cqlsh -e "CREATE KEYSPACE IF NOT EXISTS warfare WITH replication = {'class':'NetworkTopologyStrategy','dc1':3};"
docker compose exec -T cass-a cqlsh -e "CREATE TABLE IF NOT EXISTS warfare.customer_profile (id int PRIMARY KEY, city text) WITH read_repair = 'BLOCKING';"
docker compose exec -T cass-a cqlsh -e "CONSISTENCY ALL; INSERT INTO warfare.customer_profile (id,city) VALUES (1,'Delhi'); SELECT * FROM warfare.customer_profile WHERE id=1;"
docker compose exec -T cass-a nodetool getendpoints warfare customer_profile 1
```

Expect three endpoints and Delhi. If schema agreement is delayed, wait and retry.

## 3. Failure experiment: tunable consistency and hinted handoff

Stop C; wait for DN (Down/Normal) in A's status. Keep A and B up.

```powershell
docker compose stop cass-c
docker compose exec -T cass-a nodetool status
docker compose exec -T cass-a nodetool statushandoff
docker compose exec -T cass-a cqlsh -e "CONSISTENCY QUORUM; UPDATE warfare.customer_profile SET city='Bengaluru' WHERE id=1;"
docker compose exec -T cass-a cqlsh -e "CONSISTENCY ALL; SELECT * FROM warfare.customer_profile WHERE id=1;"
docker compose exec -T cass-a nodetool listpendinghints
```

Expected: QUORUM update succeeds (two available); ALL read fails; pending hints may appear after the hint buffer flush interval (repeat after 15 seconds while C is down). Hint status is best effort and should be recorded, not inferred.

Stop B as well, wait for two DN rows. QUORUM read should fail; ONE read should succeed with A available. Use reads for the failed quorum tests so ambiguous partial writes do not confuse the experiment.

```powershell
docker compose stop cass-b
docker compose exec -T cass-a nodetool status
docker compose exec -T cass-a cqlsh -e "CONSISTENCY QUORUM; SELECT * FROM warfare.customer_profile WHERE id=1;"
docker compose exec -T cass-a cqlsh -e "CONSISTENCY ONE; SELECT * FROM warfare.customer_profile WHERE id=1;"
docker compose start cass-b cass-c
```

Wait for three UN rows and check pending hints repeatedly. Record hint disappearance, if observed, before a verification read. An ALL read can itself repair discrepancies, so do not claim that this read alone proves hinted delivery.

```powershell
docker compose exec -T cass-a nodetool listpendinghints
docker compose exec -T cass-a cqlsh -e "CONSISTENCY ALL; SELECT * FROM warfare.customer_profile WHERE id=1;"
```

## 4. Read repair versus anti-entropy

Use separate keys to distinguish the mechanisms. Disable hints only on the coordinator in this isolated lab, then use A as the coordinator for all writes while C is down.

```powershell
docker compose exec -T cass-a cqlsh -e "CONSISTENCY ALL; INSERT INTO warfare.customer_profile (id,city) VALUES (2,'Delhi'); INSERT INTO warfare.customer_profile (id,city) VALUES (3,'Delhi');"
docker compose exec -T cass-a nodetool disablehandoff
docker compose stop cass-c
docker compose exec -T cass-a nodetool status
```

Wait for C to be DN, then:

```powershell
docker compose exec -T cass-a cqlsh -e "CONSISTENCY QUORUM; UPDATE warfare.customer_profile SET city='Bengaluru' WHERE id=2; UPDATE warfare.customer_profile SET city='Mumbai' WHERE id=3;"
docker compose start cass-c
```

Wait for three UN rows. Re-enable hints even if the exercise fails:

```powershell
docker compose exec -T cass-a nodetool enablehandoff
docker compose exec -T cass-a nodetool netstats
docker compose exec -T cass-a cqlsh -e "CONSISTENCY ALL; TRACING ON; SELECT * FROM warfare.customer_profile WHERE id=2;"
docker compose exec -T cass-a nodetool netstats
```

Record the trace and any repair counters. ALL forces participation of all three replicas; the trace/counters are evidence, not simply the returned value. Key 3 has not been read since the outage. Repair its table from recovered C before reading key 3:

```powershell
docker compose exec -T cass-c nodetool repair -full warfare customer_profile
docker compose exec -T cass-a cqlsh -e "CONSISTENCY ALL; SELECT * FROM warfare.customer_profile WHERE id=3;"
```

Record completed repair sessions and streaming/repair observations. This small experiment covers C's replicated ranges (RF=3 on three nodes); production repair scheduling must cover all relevant token ranges. Full repair compares replica data using Merkle trees and streams discrepancies. A post-repair ALL read verifies readable data, not by itself proof of a specific repair mechanism.

## 5. Timestamp conflict experiment

Demonstrate Cassandra LWW with deliberately fixed illustrative timestamps on a new key, no dependency on wall-clock ordering. First write timestamp 200, then deliver an older-timestamp update through a different coordinator.

```powershell
docker compose exec -T cass-a cqlsh -e "CONSISTENCY ALL; INSERT INTO warfare.customer_profile (id,city) VALUES (4,'Bengaluru') USING TIMESTAMP 200;"
docker compose exec -T cass-b cqlsh -e "CONSISTENCY ALL; UPDATE warfare.customer_profile USING TIMESTAMP 100 SET city='Delhi' WHERE id=4;"
docker compose exec -T cass-c cqlsh -e "CONSISTENCY ALL; SELECT city, writetime(city) FROM warfare.customer_profile WHERE id=4;"
```

Expected Bengaluru, timestamp 200, even though Delhi was submitted later. These are synthetic microsecond timestamps; use a fresh key on rerun. This simulates reordered conflicting versions, not concurrent network traffic. Whole-cart LWW can discard updates; CRDT/application merge needs explicit semantics.

## Trade-offs and interview takeaways

- Higher consistency level means fewer failure combinations can be tolerated, and potentially higher latency.
- Cassandra's ordinary QUORUM does not count hints; original Dynamo-style sloppy quorum is not the same behavior.
- Hints bridge transient unavailability but may expire or be unavailable. Read repair is driven by reads. Anti-entropy repair covers unread keys too and costs disk/network work.
- Cassandra uses timestamp reconciliation for ordinary writes; quorum alone is not equivalent to linearizability. Conditional lightweight transactions are a separate mechanism (later consensus lesson).
- The test is not a throughput benchmark or a real multi-AZ deployment.

## Cleanup

```powershell
docker compose exec -T cass-a nodetool enablehandoff
docker compose down
```

Retains named volumes. Only if you explicitly want to delete this lab's data, use `docker compose down -v`. Do not use global Docker cleanup.

## Evidence status

**Executed 24 December 2026:** [actual terminal evidence and results](evidence-2026-12-24.md). Three-node RF=3, QUORUM availability, ALL failure with one node down, blocking read mismatch and successful full repair observed. Hinted delivery, two-down ONE/QUORUM and LWW timestamp experiment remain unverified/deferred. Chapter supplement closed for interview scope.

## References

- https://hub.docker.com/_/cassandra
- https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html
- https://cassandra.apache.org/doc/latest/cassandra/managing/operating/hints.html
- https://cassandra.apache.org/doc/latest/cassandra/managing/operating/read_repair.html
- https://cassandra.apache.org/doc/stable/cassandra/managing/operating/repair.html
