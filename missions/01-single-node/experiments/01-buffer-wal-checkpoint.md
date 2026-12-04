# Lab 01 — UPDATE, dirty pages, WAL and checkpoint

**Status:** PENDING local execution and observation

## Goal

Observe one row's update through the PostgreSQL shared-buffer cache, WAL recording, durable commit, and subsequent checkpoint. Distinguish observed SQL state from operating-system and storage-layer persistence.

## Prerequisites

- PostgreSQL 17 container `mbr-pg-durable` running.
- Two `psql` sessions.
- A disposable database.
- Superuser privileges for extensions and inspection functions.

## Step 0 — Connect

In two terminals:

```powershell
docker exec -it mbr-pg-durable psql -U postgres -d postgres
```

Inside psql:

```sql
\pset pager off
SELECT version();
SHOW shared_buffers;
SHOW wal_buffers;
SHOW synchronous_commit;
SHOW data_directory;
```

Record the actual output in `evidence/01-environment.md`.

## Step 1 — Prepare disposable database (terminal A)

Execute this command only once. If the database already exists, skip it; **do not drop** an existing database without inspecting it.

```sql
CREATE DATABASE database_warfare;
\c database_warfare
CREATE EXTENSION IF NOT EXISTS pg_buffercache;
CREATE EXTENSION IF NOT EXISTS pageinspect;
CREATE EXTENSION IF NOT EXISTS pg_walinspect;
CREATE TABLE IF NOT EXISTS accounts (
  account_id bigint PRIMARY KEY,
  balance bigint NOT NULL
);
INSERT INTO accounts(account_id,balance)
VALUES (1001,10000)
ON CONFLICT(account_id) DO NOTHING;

SELECT * FROM accounts;
SELECT pg_relation_filepath('accounts') AS relative_file,
       pg_relation_size('accounts') AS bytes;
```

In terminal B, `\c database_warfare`.

## Step 2 — Observe the table's cached buffers

```sql
SELECT c.relname,
       b.relblocknumber,
       b.isdirty,
       b.usagecount,
       b.pinning_backends
FROM pg_buffercache AS b
JOIN pg_class AS c ON c.relfilenode = b.relfilenode
WHERE b.reldatabase = (SELECT oid FROM pg_database WHERE datname=current_database())
  AND c.oid = 'accounts'::regclass
ORDER BY b.relblocknumber;
```

**Note:** This is buffer metadata, not the raw contents of a WAL buffer. Pageinspect functions can show on-disk page representations; they do not necessarily show the most recent dirty shared-buffer bytes.

## Step 3 — Establish WAL baseline

```sql
SELECT pg_current_wal_insert_lsn() AS insert_lsn,
       pg_current_wal_lsn() AS write_lsn,
       pg_current_wal_flush_lsn() AS flush_lsn;
SELECT wal_records, wal_fpi, wal_bytes, wal_buffers_full, stats_reset
FROM pg_stat_wal;
```

Capture the baseline and later deltas. Other cluster activity may also generate WAL.

## Step 4 — Start UPDATE without committing (terminal A)

```sql
BEGIN;
UPDATE accounts SET balance = balance - 500 WHERE account_id = 1001;
SELECT account_id, balance FROM accounts WHERE account_id=1001;
-- Keep transaction open. Do NOT COMMIT yet.
```

In terminal B, query the original visible row, cached page flags and WAL LSNs. The UPDATE may produce WAL before COMMIT and dirty a cached relation page. Uncommitted changes are normally invisible to terminal B.

## Step 5 — COMMIT and inspect

Terminal A:

```sql
COMMIT;
```

Terminal B:

```sql
SELECT account_id,balance FROM accounts;
SELECT pg_current_wal_insert_lsn(), pg_current_wal_lsn(), pg_current_wal_flush_lsn();
```

With the default `synchronous_commit=on`, a successful local commit waits for the necessary WAL flush. This is not the same as flushing the updated table page.

## Step 6 — Explicit CHECKPOINT (disposable lab only)

```sql
CHECKPOINT;
```

Inspect cached page metadata again. A dirty page *may* already have been written by background activity; do not treat its state as deterministic. For a reliable investigation record timestamps and repeated observations.

## Step 7 — Inspect WAL records

```sql
SELECT *
FROM pg_get_wal_records_info(
  'REPLACE_WITH_BASELINE_LSN',
  pg_current_wal_insert_lsn()
)
LIMIT 25;
```

Use your actual baseline LSN, and verify function availability with `\df pg_get_wal_records_info`. At the OS/container level, `pg_waldump` may be used to inspect WAL segment records. Do not assume any WAL record corresponds to this one UPDATE without using its LSN context.

## Evidence checklist

- [ ] Environment output
- [ ] Table file path and initial balance
- [ ] Baseline WAL positions and counters
- [ ] Pre-commit observations in both terminals
- [ ] Dirty-buffer metadata
- [ ] Post-commit WAL positions and balance
- [ ] Checkpoint observations
- [ ] Interpretation of durability guarantees and limits
- [ ] Interview checkpoint completed

## Staff-level questions

1. Why can a transaction be durable when its modified heap page is still dirty in shared buffers?
2. Why are dirty buffers and WAL buffers different?
3. When can an LSN increase without a corresponding durable flush?
4. Why can cached-page observations change between two queries?
5. Does `CHECKPOINT` mean WAL can be deleted immediately?
6. Which guarantees change under `synchronous_commit=off`?

**No experimental results are claimed in this document yet.**
