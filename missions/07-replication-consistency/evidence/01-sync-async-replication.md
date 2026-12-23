# Mission 7.2 — PostgreSQL replication: acknowledgement and standby outage

Dedicated to Baba Khatu Shyam 🙏

## Problem
Can a primary acknowledge a write while its replica is unavailable? What changes when we require replicated durability?

## Lab
Existing local Docker containers: `pg-lab-primary`, `pg-lab-standby` (PostgreSQL 16 with pgvector). Grafana data source connected successfully and a live table panel was configured. All commands below are for disposable lab databases.

## Recorded evidence — December 23, 2026
Both instances accepted connections. Primary `pg_is_in_recovery() = f`; standby `pg_is_in_recovery() = t`.

```text
synchronous_commit = on
synchronous_standby_names = [empty]
fsync = on

application_name | state     | sync_state | sent_lsn  | write_lsn | flush_lsn | replay_lsn
walreceiver      | streaming | async      | 0/50229D8 | 0/50229D8 | 0/50229D8 | 0/50229D8
```

All reported WAL positions matched in this snapshot.

## Reproduction procedure
```powershell
docker exec pg-lab-primary psql -U postgres -c "CREATE TABLE IF NOT EXISTS replication_warfare (id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, payload TEXT);"
docker stop pg-lab-standby
docker exec pg-lab-primary psql -U postgres -c "INSERT INTO replication_warfare (payload) SELECT 'async-test-' || i FROM generate_series(1,1000) AS i;"
docker start pg-lab-standby
docker exec pg-lab-primary psql -U postgres -c "ALTER SYSTEM SET synchronous_standby_names = 'walreceiver';"
docker exec pg-lab-primary psql -U postgres -c "SELECT pg_reload_conf();"
docker exec pg-lab-primary psql -U postgres -c "SELECT application_name, state, sync_state FROM pg_stat_replication;"
```
Wait until streaming and sync. Stop standby again, then in window 1:
```powershell
docker stop pg-lab-standby
docker exec pg-lab-primary psql -U postgres -c "INSERT INTO replication_warfare (payload) VALUES ('sync-test');"
```
In window 2:
```powershell
docker exec pg-lab-primary psql -U postgres -c "SELECT pid, state, wait_event_type, wait_event FROM pg_stat_activity WHERE wait_event = 'SyncRep';"
docker start pg-lab-standby
```

## Reported observation
The learner reported that the synchronous INSERT acknowledgement was not arriving with the standby down. After starting the standby, the learner confirmed the acknowledgement: `INSERT 0 1`.

The actual asynchronous INSERT output, SyncRep query output and measured latency were not supplied; those remain expected behavior rather than recorded evidence. No permanent primary failure or actual data loss was simulated.

## Mental model
```text
Async: primary durable WAL -> ACK to client (standby not required)
Sync:  primary durable WAL + required standby durable WAL -> ACK to client
```
These statements assume fsync enabled and synchronous_commit=on. WAL transfer can overlap local persistence. Neither mode requires flushing the table data pages before ACK. Synchronous WAL flush does not imply replay or immediate visibility on a standby.

## Staff interview takeaway
An unavailable required synchronous standby can hold up commit acknowledgement. A delayed acknowledgement is not proof of rollback; the transaction can already be locally committed. Use idempotency and reconciliation for ambiguous outcomes, and design replication and failover policies according to RPO, RTO, latency and availability.

Optional restore to the observed starting asynchronous configuration after the lab:
```powershell
docker exec pg-lab-primary psql -U postgres -c "ALTER SYSTEM SET synchronous_standby_names = '';"
docker exec pg-lab-primary psql -U postgres -c "SELECT pg_reload_conf();"
```
