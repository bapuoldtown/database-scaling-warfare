# Mission 9.2 — Saga orchestration and compensation

**Hands-on completed 25 December 2026.** Python orchestrator and independent PostgreSQL instances. Shipping and payment provider are simulated; no actual money moves.

## Problem

A customer order requires inventory reservation, payment and shipment. If shipment cannot proceed, prior local commits cannot be undone by a normal database rollback; compensating business transactions release the reservation and refund the payment.

```text
Orchestrator
  --> Inventory: reserve (local COMMIT)
  --> Payment: charge (local COMMIT)
  --> Shipping: simulated failure
  <-- Payment: refund (new local COMMIT)
  <-- Inventory: release (new local COMMIT)
  --> CANCELLED (printed workflow outcome)
```

## Run

Set up the Compose file using [2PC lab instructions](../two-phase-commit/README.md). Keep the two folders as siblings. Start both database services. From this folder run:

```powershell
Test-Path .\saga.py
Test-Path ..\two-phase-commit\compose.yaml
uv run python saga.py
uv run python saga.py --fail
```

Both path checks returned True. Earlier the learner had placed the folder under distributed-consistency; moving it to distributed-transactions resolved the incorrect Compose path.

## Code walkthrough

- execute: invoke psql via Docker Compose, each call uses a separate session.
- setup: create lab tables and seed stock of 10 only if not already initialized.
- reserve_inventory: one atomic SQL statement checks availability, decrements stock, records the reservation.
- charge_payment: insert a simulated payment row into the other database.
- refund_payment: change CHARGED to REFUNDED, guarded by current state.
- release_inventory: update reservation and increment stock atomically, only if the reservation was RESERVED.
- orchestrate: drive sequential steps and compensate in reverse order on a known simulated shipping failure.
- show_state: query actual final database values.

## Observed learner terminal output

```text
ORDER: fc6b273951b341d4a23dd0bf2d404d4f
1. Inventory reserved and committed
2. Payment charged and committed
3. Shipping succeeded

ORDER CONFIRMED
Available stock: 9
Reservation: RESERVED
Payment: CHARGED
```

```text
ORDER: 29a7f62f258f40029e9c2fe05e4f8eb8
1. Inventory reserved and committed
2. Payment charged and committed
3. Shipping failed

STARTING COMPENSATION
4. Payment refunded
5. Inventory released

ORDER CANCELLED
Available stock: 9
Reservation: RELEASED
Payment: REFUNDED
```

| Stage | Successful order | Failed order |
|---|---|---|
| Inventory | RESERVED | RELEASED |
| Payment | CHARGED | REFUNDED |
| Available stock after operation | 9 | 9 |
| Printed order outcome | CONFIRMED | CANCELLED |

The first order reduces stock from 10 to 9. The second order reserves another unit, then compensation restores availability to 9. Re-runs retain existing data.

## Staff-level tradeoffs and limits

- Saga commits local operations independently and releases their locks; compensation is a new business transaction, not an ACID rollback.
- No global atomicity or isolation: intermediate states can be visible.
- Compensations are guarded against repeated state changes, but duplicate/replay behavior was not empirically tested in this lab.
- This sample has no durable saga state, automatic crash recovery, real provider idempotency, retry policy, reconciliation, outbox or inbox. The success/failure outcome is printed, not persisted as an order row. Unexpected SQL/transport exceptions are not handled as known business failures.
- Production design should persist progress, use stable operation IDs and transactional outbox/inbox, retry safe operations, resolve uncertain outcomes before refunding, and reconcile external records.
- UUID input is generated internally; real external inputs should use parameterized driver calls rather than interpolated SQL.
- The published script reproduces the supplied lesson code; the learner's actual file was not independently retrieved.

## When to use

Use orchestration for complex workflows that need explicit progress, compensation and visibility. Choreography distributes decisions among event consumers, which reduces centralized workflow coupling but can make dependencies and troubleshooting harder. Neither pattern guarantees exactly-once business effects on its own.
