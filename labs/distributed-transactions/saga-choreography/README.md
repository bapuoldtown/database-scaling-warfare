# Missions 9.3–9.5 — Event-driven Saga foundation, transactional outbox, inbox

**Measured 25 December 2026, Windows PowerShell, Python 3.12, PostgreSQL and three existing Kafka brokers.** One event-driven handoff (order → inventory) is complete. Full downstream choreography and compensation remain future work; the separate orchestration lab demonstrated compensation.

## Problem

A business write and a Kafka publication are separate system operations. A crash after database commit can lose the event if it was not recorded durably. A crash after Kafka acknowledgement but before marking a row published can cause duplicate publication. A consumer can also crash after its database commit but before its offset commit.

```text
Order database: [order + outbox event] -- single local transaction
        |
        | poll pending event, publish, wait for acknowledgement
        v
      Kafka: E001, E001 (same business event ID)
        |
        v
Inventory DB: [inbox unique event ID + stock update] -- single local transaction
        |
        v
      Commit Kafka offset after successful SQL
```

Outbox remembers outgoing work; inbox records processed IDs; the local transaction couples business effect and deduplication. Producer idempotence does not deduplicate the same application event across separate producer sessions.

## Prerequisites

Use [2PC lab](../two-phase-commit/README.md) Compose file and start bank-a/bank-b. Existing Kafka containers kafka-1/2/3 expose host ports 29092/39092/49092; internal listeners use 19092. Suggested topic creation (creation output was not supplied, but successful delivery was observed):

```powershell
docker exec kafka-1 /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka-1:19092 --create --if-not-exists --topic warfare.saga.events --partitions 3 --replication-factor 3 --config min.insync.replicas=2
```

## Atomically create order and event

From this directory:

```powershell
docker compose -f ..\two-phase-commit\compose.yaml exec -T bank-a psql -U postgres -d banking -v ON_ERROR_STOP=1 -c "CREATE TABLE IF NOT EXISTS choreo_orders (order_id TEXT PRIMARY KEY, status TEXT NOT NULL); CREATE TABLE IF NOT EXISTS choreo_outbox (event_id TEXT PRIMARY KEY, aggregate_id TEXT NOT NULL, event_type TEXT NOT NULL, payload JSONB NOT NULL, published BOOLEAN DEFAULT FALSE, created_at TIMESTAMPTZ DEFAULT NOW());"
$orderId = [guid]::NewGuid().ToString()
$eventId = [guid]::NewGuid().ToString()
docker compose -f ..\two-phase-commit\compose.yaml exec -T bank-a psql -U postgres -d banking -v ON_ERROR_STOP=1 -c "BEGIN; INSERT INTO choreo_orders VALUES ('$orderId','CREATED'); INSERT INTO choreo_outbox (event_id, aggregate_id, event_type, payload) VALUES ('$eventId','$orderId','OrderCreated',jsonb_build_object('order_id','$orderId','quantity',1,'amount',1000)); COMMIT;"
docker compose -f ..\two-phase-commit\compose.yaml exec -T bank-a psql -U postgres -d banking -c "SELECT * FROM choreo_orders; SELECT event_type, aggregate_id, published FROM choreo_outbox;"
```

Observed CREATE TABLE twice, BEGIN, INSERT 0 1 twice, COMMIT. Order 374492ec-ac7b-4d74-955c-27eab56bac72: CREATED; matching OrderCreated row: published=f.

## Simulate publish gap and retry

```powershell
uv run --python 3.12 --with confluent-kafka python event_lab.py relay --crash
uv run --python 3.12 --with confluent-kafka python event_lab.py relay
uv run --python 3.12 --with confluent-kafka python event_lab.py consume
```

Actual terminal excerpts:

```text
Kafka acknowledged: 17fc573e-3465-4fe1-b705-75580e6b2e1d
SIMULATED CRASH: Outbox remains pending

Kafka acknowledged: 17fc573e-3465-4fe1-b705-75580e6b2e1d
Outbox marked published

17fc573e-3465-4fe1-b705-75580e6b2e1d PROCESSED
17fc573e-3465-4fe1-b705-75580e6b2e1d DUPLICATE_IGNORED
Stock: 9
Inbox count: 1
```

The first producer also reported a transient coordinator-load warning while acquiring an idempotence PID, then reported acknowledgement. No additional retry intervention was needed. The simulated crash returns before updating the row; no process kill or broker failure was performed.

## Code walkthrough

- sql: execute SQL against either container, fail on SQL errors.
- relay: select one pending event, publish with stable event key/ID, wait for delivery callback, then mark published. Crash flag skips marking.
- consume: initialize stock and inbox; process two messages using a unique event ID and atomic CTE; commit offsets after successful SQL.
- Inbox conflict yields DUPLICATE_IGNORED; stock changes only once for this event. OUT_OF_STOCK is recorded as processed rejection in this limited example and does not yet emit a rejection event.

## Staff-level production considerations

Use stable operation and event IDs, durable outbox, idempotent consumers, per-aggregate ordering where appropriate, retries with backoff, and monitor oldest pending age, consumer lag, duplicates and failure rates. A single event ID deduplication does not prevent repeated business operations with different IDs: enforce business idempotency keys/invariants separately. Production relay needs safe claiming/concurrency control, retention, retry budgets and poison-event handling. This script uses a single relay, reads one record, and is a teaching prototype; reruns retain data and consumer group offsets. It does not implement an end-to-end Saga, external provider effects, real process-crash recovery, or a Kafka transaction spanning PostgreSQL.

Published code is the supplied lesson version, not independently retrieved from the learner's machine. Topic configuration and offsets were not separately captured. Observed duplicate delivery and guarded inventory effect are established by the learner's output.

Reference: [Confluent Python client](https://docs.confluent.io/kafka-clients/python/current/overview.html).
