# Evidence 002 — Logical table to physical relation

Source: learner-provided local psql transcript, December 4, 2026; exact time not supplied.

```text
database_warfare=# INSERT INTO accounts VALUES (1001, 10000);
INSERT 0 1
database_warfare=# SELECT * FROM accounts;
 account_id | balance
------------+---------
       1001 |   10000
(1 row)

database_warfare=# SELECT
    pg_relation_filepath('accounts') AS file_path,
    pg_relation_filenode('accounts') AS filenode,
    pg_relation_size('accounts') AS size_bytes;
    file_path     | filenode | size_bytes
------------------+----------+------------
 base/49312/49374 |    49374 |       8192
(1 row)
```

## Interpretation

- The synthetic account exists and is visible to the querying session.
- The main relation fork occupies 8192 bytes, equivalent to one standard PostgreSQL page in this environment.
- The path indicates database OID 49312 and relation filenode 49374. Filenodes can change during relation rewrites.
- The two BIGINT column values occupy 16 bytes of payload, excluding tuple metadata, line pointers and page overhead. The heap size excludes the separate primary-key index and other forks.
- File size does not prove that the latest tuple bytes have been flushed to durable storage.

## Pending

The installation of pageinspect has not yet been confirmed. Shared buffer metadata, WAL positions, raw page inspection and checkpoint behavior remain to be observed.

## Interview checkpoint

Why does one small row result in an 8 KiB relation? PostgreSQL manages heap storage in fixed-size pages. Page-level caching and I/O amortize overhead across tuples, but random access and write amplification remain important tradeoffs.
