# Evidence 004 — Dirty heap buffer and flushed WAL

Learner-provided local PostgreSQL transcript, December 4, 2026; exact timestamp unavailable.

```sql
SELECT bufferid, relblocknumber, isdirty, usagecount
FROM pg_buffercache
WHERE relfilenode = 49374 AND reldatabase = 49312 AND relforknumber = 0;
```

```text
 bufferid | relblocknumber | isdirty | usagecount
----------+----------------+---------+------------
     2080 |              0 | t       |          5
(1 row)
```

```sql
SELECT pg_current_wal_insert_lsn() AS insert_lsn,
       pg_current_wal_lsn() AS write_lsn,
       pg_current_wal_flush_lsn() AS flush_lsn;
```

```text
 insert_lsn | write_lsn | flush_lsn
------------+-----------+-----------
 0/302F988  | 0/302F988 | 0/302F988
(1 row)
```

## Interpretation

Following the successful UPDATE from balance 10000 to 9500, heap block 0 was observed in shared buffer 2080 with its dirty flag set. The usage count of 5 is a capped replacement-policy counter, not an exact access count. All three cluster-wide WAL positions matched at the time of the second query. This illustrates separation of WAL durability and data-page writeback. With default synchronous commit and fsync enabled, the required commit WAL must be flushed before success. The actual settings, pre-update baseline, exact commit record and physical relation bytes have not yet been verified. The two queries are separate observations, not an atomic snapshot.

## Simplified lifecycle

1. Locate/load heap page into shared buffers.
2. Create new MVCC tuple version, dirty page and generate WAL records.
3. At normal synchronous commit, flush necessary WAL through commit record.
4. Acknowledge client; modified data page may remain dirty.
5. Write data pages later, respecting WAL-before-data ordering; checkpoint ensures required writes are synced.

## Next experiment

Verify `SHOW synchronous_commit;` and `SHOW fsync;`, then run `CHECKPOINT;` in the local lab and repeat the buffer query. A clean buffer is expected in the absence of concurrent modifications, but eviction or other activity can alter the result. Crash recovery and raw physical bytes remain untested.
