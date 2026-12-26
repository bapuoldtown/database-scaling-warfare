# Chapter 9 — Logical clocks, version vectors and conflict resolution

**Verified hands-on: 26 December 2026.** Windows PowerShell, uv, two PostgreSQL 17 Docker Compose services reused from [the 2PC lab](../two-phase-commit/README.md). Python sources are small reference reproductions of the demonstrated exercises; terminal evidence below is from the learner's actual runs.

## Problem: one cart, two regions

A customer adds one laptop in Mumbai and the update reaches Singapore. Singapore removes it, but that change does not reach Mumbai before communication stops. Mumbai independently adds another laptop. On recovery, Mumbai has two and Singapore has zero. Neither knows the other's latest operation.

![Seven steps from initial write to reconciliation](cart-conflict-timeline.svg)

## Three small Python lessons

Run from this folder with uv:

```powershell
uv run python lamport.py
uv run python version_vector.py
uv run python conflict_resolution.py
```

| Script | What it does | Limitation |
| --- | --- | --- |
| [lamport.py](lamport.py) | Increments local clocks; receiving an event advances the receiver to max(local, received)+1 | A larger scalar does not prove causal dependence; ties require a deterministic tie-breaker if total order is needed |
| [version_vector.py](version_vector.py) | Tracks each region's writes to the record and compares vectors componentwise | Assumes stable unique writers and correct causal metadata; vectors can grow with writer count |
| [conflict_resolution.py](conflict_resolution.py) | Shows explicit business choices and constructs one resolved version | Toy policies, not a general remove-wins CRDT or production resolver |

Actual Python terminal output:

```text
Mumbai adds laptop: 1
Singapore receives update: 2
Singapore removes laptop: 3
Network disconnected
Mumbai adds another laptop: 2

Final Mumbai clock: 2
Final Singapore clock: 3
```

```text
Mumbai adds: [1, 0]
Singapore receives: [1, 0]
Singapore removes: [1, 1]
Network disconnected
Mumbai adds again: [2, 0]

Mumbai: [2, 0]
Singapore: [1, 1]
CONCURRENT: CONFLICT DETECTED
```

```text
Logical timestamp wins: 0
Remove wins: 0
Mumbai wins: 2
Operation merge: 1
Manual resolution: Customer decides

Combined history: [2, 1]
Resolved version: [3, 1]
```

The original addition precedes both subsequent writes. The removal and second addition are concurrent in the causal sense despite scalar timestamps 3 and 2. Like a Git merge conflict in spirit, but Git tracks commit ancestry rather than these vectors. The vector records causal coverage, not cart quantity. Receiving a copy does not create a new record version; a local Lamport event clock can advance independently of the stored write timestamp.

## Real PostgreSQL lab: reproduce and manually reconcile

Run from `labs/distributed-transactions/two-phase-commit` in a fresh lab. The already-running services bank-a (Mumbai) and bank-b (Singapore) are independent databases, not native multi-leader replication.

### 1. Start and initialize both databases
```powershell
docker compose up -d
docker compose ps
docker compose exec -T bank-a psql -U postgres -d banking -c "CREATE TABLE cart_clock (id INT PRIMARY KEY, quantity INT, lamport INT, va INT, vb INT); INSERT INTO cart_clock VALUES (1,1,1,1,0); SELECT * FROM cart_clock;"
docker compose exec -T bank-b psql -U postgres -d banking -c "CREATE TABLE cart_clock (id INT PRIMARY KEY, quantity INT, lamport INT, va INT, vb INT); INSERT INTO cart_clock VALUES (1,1,1,1,0); SELECT * FROM cart_clock;"
```
The original run reported both services up, CREATE TABLE, INSERT 0 1, and identical rows:
```text
 id | quantity | lamport | va | vb
----+----------+---------+----+----
  1 |        1 |       1 |  1 |  0
(1 row)
```
This represents the synchronized initial state (manual initialization); rerunning CREATE on existing tables will fail.

### 2. Singapore removes; Mumbai adds without seeing the removal
```powershell
docker compose exec -T bank-b psql -U postgres -d banking -c "UPDATE cart_clock SET quantity=0, lamport=3, vb=vb+1 WHERE id=1; SELECT * FROM cart_clock;"
docker compose exec -T bank-a psql -U postgres -d banking -c "UPDATE cart_clock SET quantity=quantity+1, lamport=lamport+1, va=va+1 WHERE id=1; SELECT * FROM cart_clock;"
```
Actual Singapore result:
```text
UPDATE 1
 id | quantity | lamport | va | vb
----+----------+---------+----+----
  1 |        0 |       3 |  1 |  1
(1 row)
```
Actual Mumbai result:
```text
UPDATE 1
 id | quantity | lamport | va | vb
----+----------+---------+----+----
  1 |        2 |       2 |  2 |  0
(1 row)
```
No physical network partition was injected: we simply did not copy between independent databases. Compare [2,0] and [1,1]: one component is greater and one is smaller, so neither version dominates.

### 3. Resolve using the explicitly chosen remove-wins policy
We assume a single designated resolver in Mumbai and no intervening writes. Merge history componentwise to [2,1], increment Mumbai to [3,1], and advance Lamport to max(2,3)+1 = 4. For this specific business scenario, choose quantity 0. Other valid policies could produce 1 or 2.

```powershell
docker compose exec -T bank-a psql -U postgres -d banking -c "UPDATE cart_clock SET quantity=0, lamport=4, va=3, vb=1 WHERE id=1; SELECT * FROM cart_clock;"
docker compose exec -T bank-b psql -U postgres -d banking -c "UPDATE cart_clock SET quantity=0, lamport=4, va=3, vb=1 WHERE id=1; SELECT * FROM cart_clock;"
```

Actual result on each database:
```text
UPDATE 1
 id | quantity | lamport | va | vb
----+----------+---------+----+----
  1 |        0 |       4 |  3 |  1
(1 row)
```

**Verified:** both independent databases reached the same resolved state. **Not verified:** automatic synchronization, native database conflict resolution, physical partition recovery, competing resolvers or concurrent writes during reconciliation. These unconditional updates are deliberately unsafe for concurrent production traffic.

## Production design: proposed, not implemented in this lab

1. Read both versions and compare. If one dominates, propagate it; if concurrent, use a documented domain policy. Equal vectors with different payloads are an integrity error.
2. Designate a resolver or use a deterministic convergent algorithm. Persist using compare-and-set against the exact observed version; on a race, reread and resolve.
3. Persist the new state plus a transactional outbox event in the same local transaction.
4. Publish via Kafka; deliver at least once. Destination applies only an eligible newer version (or detects concurrency), records event identity atomically with the update and acknowledges after committing. Never blindly overwrite a concurrent or later version.
5. Retry with backoff, monitor lag and reconciliation backlog, and audit unresolved conflicts. Periodic anti-entropy/reconciliation catches missed delivery. A later local change can require another resolution.

A generic remove-wins CRDT needs carefully defined metadata, convergence and duplicate-handling rules. The rule used here is only for this known conflict. Operation merging needs deduplicated operation history and defined semantics; quantity alone is insufficient. Choose strict ownership/coordination for money or scarce inventory when independent writes would break invariants.

## Staff engineer interview checkpoint

- **Does a Lamport timestamp of 3 prove it supersedes timestamp 2?** No. Causality implies a smaller Lamport timestamp, but the converse is false.
- **What detects concurrent updates?** The incomparable vectors; neither is componentwise at least as large as the other.
- **Who chooses the resolved quantity?** The domain's conflict policy, not the vector.
- **What if one database is unavailable while applying a resolution?** Persist the decision and durable delivery obligation, retry safely with version checks and idempotency. Temporary inconsistency remains if allowed.
- **How do you avoid losing a new update?** Compare-and-set the causal version and retry reconciliation on a mismatch; don't overwrite newer or concurrent state.
- **Is this production multi-primary PostgreSQL?** No; two independent instances with explicit application metadata.

Cross-engine MySQL and Cassandra comparisons and the automated reconciliation service are deferred to the flagship project. No results are asserted for those experiments.
