# Chapter 9 — Distributed transactions, ordering and recovery

**Core learning labs closed on 26 December 2026.** Production integration and cross-engine comparison continue in the flagship project; they are not claimed as experimentally complete.

## Start with a problem, not a protocol

| Problem | Pattern | Evidence / scope |
| --- | --- | --- |
| Debit and credit in separate databases must reach one outcome | [Two-phase commit](two-phase-commit/README.md) | Prepared transactions, commit, rollback and blocked row updates observed. Coordinator operated manually. |
| Shipping fails after inventory and payment commit | [Saga orchestration](saga-orchestration/README.md) | Success and compensation observed; test payment/shipping simulated. |
| Services communicate without a central workflow caller | [Saga choreography](saga-choreography/README.md) | One order-to-inventory handoff tested; full multi-step choreography deferred. |
| Database commits but event publishing fails | [Transactional outbox](saga-choreography/README.md) | Durable pending event, simulated publisher crash, retry observed. |
| Duplicate event is delivered | [Transactional inbox / idempotency](saga-choreography/README.md) | One processed event, duplicate ignored, stock 9, inbox 1. |
| Need causal ordering and conflict detection | [Lamport clocks and version vectors](logical-clocks/README.md) | Python experiments and independent PostgreSQL states observed. |
| Concurrent cart updates disagree | [Conflict policy and reconciliation](logical-clocks/README.md) | Manual resolution of quantities 2 and 0 to 0; vectors converge to [3,1]. |

## Architecture decision guide

- Local database transaction first whenever the invariant fits one database.
- 2PC for coordinated atomic outcomes when all participants support preparation and availability/locking costs are acceptable. Recover the durable coordinator decision; never assume timeout means rollback.
- Saga for long-running workflows that can tolerate intermediate states and have semantic compensations.
- Outbox + inbox for reliable asynchronous state transitions; delivery can be repeated even when business effects are deduplicated.
- Version-aware reconciliation for independently writable state; detect conflicts separately from choosing a domain rule.
- Strong consistency for invariants that cannot tolerate conflicting accepted decisions (for example, one seat sold twice).

## Flagship proposal — Distributed Commerce Warfare

Build an integrated commerce platform rather than another collection of isolated demonstrations.

Initial milestones:
1. Define invariants, data ownership, consistency requirements and latency goals.
2. Order/inventory/payment services with PostgreSQL, Kafka, durable workflow and idempotency.
3. Failure-injection scenarios: duplicate messages, publisher crash, payment uncertainty, failed shipment and compensation.
4. etcd coordination, leases and fencing for one exclusive reconciliation worker where appropriate.
5. Multi-region cart conflict detection, safe version-aware resolution, durable propagation and recovery.
6. Payment/provider reconciliation with audit and escalation, then database-choice experiments (MySQL and Cassandra).
7. Deploy locally on kind, observe with metrics/traces and run repeatable correctness and recovery tests.

All milestones above are proposed, not yet implemented. Keep observed evidence separate from hypotheses. Avoid inserting a distributed mechanism merely to demonstrate it: justify every dependency against a business invariant.
